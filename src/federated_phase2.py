"""
federated_phase2.py
===================
Phase-2 Non-Linear Federated Learning & Non-IID Municipal Zone Simulation.

Addresses the Phase-1 limitation where linear SGD FedAvg stalled at 0.5201
Macro-F1 by adding:
  1. Non-IID heterogeneous fog zone partitioning (mimicking specialized Smart City
     hubs: Traffic Control, Power Grid, Water SCADA, Airport Gateway).
  2. Non-Linear PyTorch FedProx-MLP (`mu > 0` proximal drift regularization +
     balanced inverse-frequency loss weighting).
  3. Privacy-Preserving Federated GBDT Ensemble (local node LightGBM boosters
     combined via sample-weighted calibrated probability fusion).
"""

from __future__ import annotations

import io
import time
import zlib
from typing import Any, Dict, List, Sequence, Tuple

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from torch.utils.data import DataLoader, TensorDataset

from .quantize_prune import compute_false_positive_rate
from .schema import sanitize_feature_matrix


class _FedMLPNet(nn.Module):
    def __init__(self, in_dim: int, num_classes: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def partition_iid_sessions(train_df: pd.DataFrame, n_nodes: int = 4, seed: int = 42) -> List[pd.DataFrame]:
    """Session-aware IID partition assigning whole traffic blocks across fog nodes."""
    sessions = train_df["session_id"].unique().copy()
    rng = np.random.default_rng(seed)
    rng.shuffle(sessions)
    node_of = {s: i % n_nodes for i, s in enumerate(sessions)}
    mapped = train_df["session_id"].map(node_of)
    return [train_df[mapped == i].reset_index(drop=True) for i in range(n_nodes)]


def partition_non_iid_zones(
    train_df: pd.DataFrame,
    label_col: str,
    n_nodes: int = 4,
    alpha: float = 0.35,
    seed: int = 42,
) -> List[pd.DataFrame]:
    """Dirichlet-skewed Non-IID partitioning simulating heterogeneous Smart City fog zones.

    Each fog zone observes heavy skew toward subset attack families while still
    retaining partial benign/ambient overlap (`alpha=0.35`).
    """
    rng = np.random.default_rng(seed)
    buckets: List[List[int]] = [[] for _ in range(n_nodes)]
    for _, grp in train_df.groupby(label_col):
        idxs = grp.index.to_numpy().copy()
        rng.shuffle(idxs)
        props = rng.dirichlet(np.full(n_nodes, alpha))
        cuts = (np.cumsum(props) * len(idxs)).astype(int)[:-1]
        splits = np.split(idxs, cuts)
        for nid, sp in enumerate(splits):
            if len(sp) > 0:
                buckets[nid].append(sp)

    node_dfs: List[pd.DataFrame] = []
    for nid in range(n_nodes):
        if buckets[nid]:
            idx_cat = np.concatenate(buckets[nid])
            rng.shuffle(idx_cat)
            node_dfs.append(train_df.loc[idx_cat].reset_index(drop=True))
        else:
            node_dfs.append(train_df.iloc[0:0].copy())
    return node_dfs


def _prepare_arrays(df: pd.DataFrame, feature_cols: Sequence[str], label_col: str) -> Tuple[np.ndarray, np.ndarray]:
    X = df[list(feature_cols)].values.astype(np.float32)
    X, _ = sanitize_feature_matrix(X, context=f"federated_phase2/{label_col}")
    return X, df[label_col].values


def _eval_preds(
    y_true_str: np.ndarray,
    y_pred_str: np.ndarray,
    benign_label: str,
    rare_labels: Sequence[str],
) -> Dict[str, float]:
    acc = float(accuracy_score(y_true_str, y_pred_str))
    mf1 = float(f1_score(y_true_str, y_pred_str, average="macro", zero_division=0))
    fpr = compute_false_positive_rate(y_true_str, y_pred_str, benign_label=benign_label)

    rare_recalls = []
    for lab in rare_labels:
        mask = y_true_str == lab
        if np.any(mask):
            rare_recalls.append(float(np.mean(y_pred_str[mask] == lab)))
    rare_rec = float(np.mean(rare_recalls)) if rare_recalls else 0.0
    return {"accuracy": round(acc, 4), "macro_f1": round(mf1, 4), "fpr": round(fpr, 4), "rare_recall": round(rare_rec, 4)}


def run_fedprox_mlp(
    node_dfs: List[pd.DataFrame],
    test_df: pd.DataFrame,
    feature_cols: Sequence[str],
    label_col: str,
    benign_label: str,
    rare_labels: Sequence[str],
    rounds: int = 8,
    local_epochs: int = 2,
    mu: float = 0.05,
    lr: float = 2e-3,
    batch_size: int = 256,
    seed: int = 42,
) -> Dict[str, Any]:
    """Runs Non-Linear PyTorch FedProx-MLP across distributed fog nodes."""
    torch.manual_seed(seed)
    np.random.seed(seed)

    usable = [d for d in node_dfs if len(d) >= 10]
    all_labels = np.concatenate([d[label_col].values for d in usable] + [test_df[label_col].values])
    le = LabelEncoder().fit(all_labels)
    num_classes = len(le.classes_)

    X_pool = np.vstack([_prepare_arrays(d, feature_cols, label_col)[0] for d in usable])
    scaler = StandardScaler().fit(X_pool)

    # Inverse-frequency balanced weights from decentralized aggregate histogram (privacy-safe counts only)
    y_all_enc = le.transform(np.concatenate([d[label_col].values for d in usable]))
    counts = np.bincount(y_all_enc, minlength=num_classes).astype(np.float32)
    cls_weights = np.where(counts > 0, len(y_all_enc) / (num_classes * np.maximum(counts, 1.0)), 1.0)
    cls_weights = np.clip(cls_weights, 0.25, 12.0)
    weight_tensor = torch.tensor(cls_weights, dtype=torch.float32)

    global_net = _FedMLPNet(len(feature_cols), num_classes)
    t0 = time.perf_counter()

    for _rnd in range(rounds):
        global_state = {k: v.detach().clone() for k, v in global_net.state_dict().items()}
        local_states = []
        local_weights = []

        for d in usable:
            Xtr, ytr_raw = _prepare_arrays(d, feature_cols, label_col)
            Xtr_s = scaler.transform(Xtr).astype(np.float32)
            ytr_e = le.transform(ytr_raw)

            local_net = _FedMLPNet(len(feature_cols), num_classes)
            local_net.load_state_dict(global_state)
            local_net.train()

            opt = torch.optim.Adam(local_net.parameters(), lr=lr, weight_decay=1e-4)
            crit = nn.CrossEntropyLoss(weight=weight_tensor)
            ds = TensorDataset(torch.from_numpy(Xtr_s), torch.from_numpy(ytr_e).long())
            loader = DataLoader(ds, batch_size=batch_size, shuffle=True)

            global_params = {name: p.detach() for name, p in global_net.named_parameters()}
            for _ep in range(local_epochs):
                for xb, yb in loader:
                    opt.zero_grad()
                    logits = local_net(xb)
                    ce_loss = crit(logits, yb)
                    prox_term = 0.0
                    if mu > 0.0:
                        for name, param in local_net.named_parameters():
                            prox_term = prox_term + torch.sum((param - global_params[name]) ** 2)
                        ce_loss = ce_loss + 0.5 * mu * prox_term
                    ce_loss.backward()
                    opt.step()

            local_states.append({k: v.detach().clone() for k, v in local_net.state_dict().items()})
            local_weights.append(float(len(d)))

        total_w = sum(local_weights)
        new_state = {}
        for key in global_state.keys():
            new_state[key] = sum((w / total_w) * st[key] for w, st in zip(local_weights, local_states))
        global_net.load_state_dict(new_state)

    elapsed_s = time.perf_counter() - t0
    Xte, yte_raw = _prepare_arrays(test_df, feature_cols, label_col)
    Xte_s = scaler.transform(Xte).astype(np.float32)
    global_net.eval()
    with torch.inference_mode():
        pred_idx = torch.argmax(global_net(torch.from_numpy(Xte_s)), dim=1).numpy()
    pred_str = le.inverse_transform(pred_idx)
    metrics = _eval_preds(yte_raw, pred_str, benign_label=benign_label, rare_labels=rare_labels)

    buf = io.BytesIO()
    torch.save(global_net.state_dict(), buf)
    model_kb = round(len(zlib.compress(buf.getvalue(), level=9)) / 1024, 2)

    return {
        "strategy": f"FedProx-MLP (mu={mu})",
        "rounds": rounds,
        "local_epochs": local_epochs,
        "train_time_s": round(elapsed_s, 2),
        "model_kb": model_kb,
        **metrics,
    }


def run_federated_gbdt_ensemble(
    node_dfs: List[pd.DataFrame],
    test_df: pd.DataFrame,
    feature_cols: Sequence[str],
    label_col: str,
    benign_label: str,
    rare_labels: Sequence[str],
    n_trees_per_node: int = 40,
    seed: int = 42,
) -> Dict[str, Any]:
    """Privacy-preserving Federated GBDT Ensemble: each fog node exports compact trees only."""
    usable = [d for d in node_dfs if d[label_col].nunique() >= 2 and len(d) >= 20]
    all_labels = np.concatenate([d[label_col].values for d in usable] + [test_df[label_col].values])
    le = LabelEncoder().fit(all_labels)
    num_classes = len(le.classes_)

    Xte, yte_raw = _prepare_arrays(test_df, feature_cols, label_col)
    scaler = StandardScaler().fit(np.vstack([_prepare_arrays(d, feature_cols, label_col)[0] for d in usable]))
    Xte_s = scaler.transform(Xte)

    t0 = time.perf_counter()
    weighted_probs = np.zeros((len(test_df), num_classes), dtype=np.float64)
    total_samples = 0
    total_payload_bytes = 0

    for nid, d in enumerate(usable):
        Xtr, ytr_raw = _prepare_arrays(d, feature_cols, label_col)
        Xtr_s = scaler.transform(Xtr)
        node_le = LabelEncoder().fit(ytr_raw)
        ytr_local = node_le.transform(ytr_raw)

        clf = lgb.LGBMClassifier(
            n_estimators=n_trees_per_node,
            max_depth=6,
            num_leaves=23,
            learning_rate=0.1,
            class_weight="balanced",
            n_jobs=4,
            verbosity=-1,
            random_state=seed + nid,
        )
        clf.fit(Xtr_s, ytr_local)

        probs_local = clf.predict_proba(Xte_s)
        probs_global = np.zeros((len(test_df), num_classes), dtype=np.float64)
        global_indices = le.transform(node_le.classes_)
        for local_col, g_idx in enumerate(global_indices):
            probs_global[:, g_idx] = probs_local[:, local_col]

        weight = len(d)
        weighted_probs += weight * probs_global
        total_samples += weight

        booster_s = clf.booster_.model_to_string().encode("utf-8")
        total_payload_bytes += len(zlib.compress(booster_s, level=9))

    elapsed_s = time.perf_counter() - t0
    weighted_probs /= max(1, total_samples)
    pred_str = le.inverse_transform(np.argmax(weighted_probs, axis=1))
    metrics = _eval_preds(yte_raw, pred_str, benign_label=benign_label, rare_labels=rare_labels)

    return {
        "strategy": f"Fed-GBDT Ensemble ({len(usable)}x{n_trees_per_node} trees)",
        "rounds": 1,
        "local_epochs": 1,
        "train_time_s": round(elapsed_s, 2),
        "model_kb": round(total_payload_bytes / 1024, 2),
        **metrics,
    }


def run_federated_suite(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    feature_cols: Sequence[str],
    label_col: str,
    benign_label: str,
    rare_labels: Sequence[str],
    n_nodes: int = 4,
    seed: int = 42,
) -> pd.DataFrame:
    """Runs complete Centralized vs Per-Node vs Linear FedAvg vs FedProx-MLP vs Fed-GBDT
    across both IID and Non-IID fog partition topologies."""
    rows: List[Dict[str, Any]] = []
    X_pool, y_pool = _prepare_arrays(train_df, feature_cols, label_col)
    Xte, yte_raw = _prepare_arrays(test_df, feature_cols, label_col)
    scaler_full = StandardScaler().fit(X_pool)
    le_full = LabelEncoder().fit(np.concatenate([y_pool, yte_raw]))

    # Centralized LightGBM upper bound
    t0 = time.perf_counter()
    c_lgb = lgb.LGBMClassifier(
        n_estimators=120, max_depth=8, num_leaves=31, learning_rate=0.1,
        class_weight="balanced", n_jobs=4, verbosity=-1, random_state=seed
    )
    c_lgb.fit(scaler_full.transform(X_pool), le_full.transform(y_pool))
    pred_c = le_full.inverse_transform(c_lgb.predict(scaler_full.transform(Xte)))
    rows.append({
        "partition_mode": "Centralized",
        "strategy": "Centralized LightGBM (Upper Bound)",
        "rounds": 1,
        "local_epochs": 1,
        "train_time_s": round(time.perf_counter() - t0, 2),
        "model_kb": round(len(zlib.compress(c_lgb.booster_.model_to_string().encode("utf-8"), 9)) / 1024, 2),
        **_eval_preds(yte_raw, pred_c, benign_label, rare_labels),
    })

    for mode_name, nodes in [
        ("IID-Sessions", partition_iid_sessions(train_df, n_nodes=n_nodes, seed=seed)),
        ("Non-IID-Zones", partition_non_iid_zones(train_df, label_col=label_col, n_nodes=n_nodes, alpha=0.35, seed=seed)),
    ]:
        # 1. Per-node isolated CompactMLP average
        accs, f1s, fprs, rares = [], [], [], []
        t0 = time.perf_counter()
        for d in nodes:
            if d[label_col].nunique() < 2 or len(d) < 30:
                continue
            Xn, yn = _prepare_arrays(d, feature_cols, label_col)
            sc = StandardScaler().fit(Xn)
            nle = LabelEncoder().fit(yn)
            mlp = MLPClassifier(hidden_layer_sizes=(64, 32), batch_size=512, max_iter=40, tol=1e-3, early_stopping=True, random_state=seed)
            mlp.fit(sc.transform(Xn), nle.transform(yn))
            pr = nle.inverse_transform(mlp.predict(sc.transform(Xte)))
            m = _eval_preds(yte_raw, pr, benign_label, rare_labels)
            accs.append(m["accuracy"])
            f1s.append(m["macro_f1"])
            fprs.append(m["fpr"])
            rares.append(m["rare_recall"])
        rows.append({
            "partition_mode": mode_name,
            "strategy": "Per-Node Isolated (CompactMLP)",
            "rounds": 1,
            "local_epochs": 60,
            "train_time_s": round(time.perf_counter() - t0, 2),
            "model_kb": 0.0,
            "accuracy": round(float(np.mean(accs)), 4),
            "macro_f1": round(float(np.mean(f1s)), 4),
            "fpr": round(float(np.mean(fprs)), 4),
            "rare_recall": round(float(np.mean(rares)), 4),
        })

        # 2. Linear FedAvg baseline (Phase-1 SGD)
        usable = [d for d in nodes if len(d) >= 10]
        sc_lin = StandardScaler().fit(np.vstack([_prepare_arrays(d, feature_cols, label_col)[0] for d in usable]))
        classes_all = np.arange(len(le_full.classes_))
        g_coef = np.zeros((len(classes_all), len(feature_cols)), dtype=np.float64)
        g_int = np.zeros(len(classes_all), dtype=np.float64)
        t0 = time.perf_counter()
        for _ in range(10):
            cs, is_, ws = [], [], []
            for d in usable:
                Xn, yn = _prepare_arrays(d, feature_cols, label_col)
                sgd = SGDClassifier(loss="log_loss", warm_start=True, learning_rate="optimal", random_state=seed)
                sgd.classes_ = classes_all
                sgd.coef_ = g_coef.copy()
                sgd.intercept_ = g_int.copy()
                sgd.t_ = 1.0
                yne = le_full.transform(yn)
                for _ep in range(3):
                    sgd.partial_fit(sc_lin.transform(Xn), yne, classes=classes_all)
                cs.append(sgd.coef_)
                is_.append(sgd.intercept_)
                ws.append(len(d))
            w_arr = np.asarray(ws, dtype=float)
            w_arr /= w_arr.sum()
            g_coef = np.average(np.stack(cs), axis=0, weights=w_arr)
            g_int = np.average(np.stack(is_), axis=0, weights=w_arr)
        fin = SGDClassifier(loss="log_loss")
        fin.classes_ = classes_all
        fin.coef_ = g_coef
        fin.intercept_ = g_int
        fin.t_ = 1.0
        pr_lin = le_full.inverse_transform(fin.predict(sc_lin.transform(Xte)))
        rows.append({
            "partition_mode": mode_name,
            "strategy": "Linear FedAvg (Phase-1 Baseline)",
            "rounds": 10,
            "local_epochs": 3,
            "train_time_s": round(time.perf_counter() - t0, 2),
            "model_kb": round((g_coef.nbytes + g_int.nbytes) / 1024, 2),
            **_eval_preds(yte_raw, pr_lin, benign_label, rare_labels),
        })

        # 3. Non-Linear PyTorch FedProx-MLP
        res_fp = run_fedprox_mlp(
            nodes, test_df, feature_cols, label_col, benign_label, rare_labels,
            rounds=5, local_epochs=2, mu=0.05, batch_size=512, seed=seed
        )
        rows.append({"partition_mode": mode_name, **res_fp})

        # 4. Federated GBDT Ensemble
        res_gb = run_federated_gbdt_ensemble(
            nodes, test_df, feature_cols, label_col, benign_label, rare_labels,
            n_trees_per_node=40, seed=seed
        )
        rows.append({"partition_mode": mode_name, **res_gb})

    return pd.DataFrame(rows)
