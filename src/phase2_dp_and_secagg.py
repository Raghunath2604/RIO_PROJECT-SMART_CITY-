"""
src/phase2_dp_and_secagg.py
===========================
Differential Privacy (Gaussian Mechanism) & Pairwise-Masked Secure Aggregation
for Non-IID 4-Zone Smart City Federated Fog Intrusion Detection.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import numpy as np


def gaussian_noise_sigma(epsilon: float, delta: float = 1e-5, clip_norm: float = 1.0) -> float:
    """Computes standard Gaussian mechanism noise std sigma for (epsilon, delta)-DP."""
    if not math.isfinite(epsilon) or epsilon <= 0.0:
        return 0.0
    return float(clip_norm * math.sqrt(2.0 * math.log(1.25 / delta)) / epsilon)


def clip_l2_norm(vec: np.ndarray, max_norm: float = 1.0) -> np.ndarray:
    """Clips a flat parameter update vector to bounded L2 sensitivity."""
    norm = float(np.linalg.norm(vec))
    if norm > max_norm and norm > 0.0:
        return vec * (max_norm / norm)
    return vec.copy()


def pairwise_secure_aggregate(
    client_updates: List[np.ndarray],
    seed: int = 42,
) -> Tuple[np.ndarray, float]:
    """
    Simulates Bonawitz-style additive pairwise masking across K fog nodes.
    Each pair (i < j) adds +r_ij to node i and -r_ij to node j so every node's
    uploaded vector is masked, while the aggregator recovers the exact sum.

    Returns (reconstructed_mean, max_abs_reconstruction_error).
    """
    k = len(client_updates)
    if k == 0:
        raise ValueError("Need at least one client update.")
    shape = client_updates[0].shape
    rng = np.random.default_rng(seed)
    masked = [np.array(u, dtype=np.float64, copy=True) for u in client_updates]

    for i in range(k):
        for j in range(i + 1, k):
            r_ij = rng.normal(0.0, 5.0, size=shape)
            masked[i] += r_ij
            masked[j] -= r_ij

    true_mean = np.mean([np.asarray(u, dtype=np.float64) for u in client_updates], axis=0)
    secagg_mean = np.sum(masked, axis=0) / float(k)
    err = float(np.max(np.abs(secagg_mean - true_mean)))
    return secagg_mean, err


def run_dp_fedavg_sweep(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    zone_ids: np.ndarray,
    epsilons: Tuple[float, ...] = (float("inf"), 10.0, 5.0, 2.0, 1.0),
    delta: float = 1e-5,
    clip_norm: float = 1.0,
    rounds: int = 4,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """
    Runs true multi-round DP-FedAvg + pairwise Secure Aggregation on a Non-IID
    4-zone split using warm-started multinomial logistic gradient steps from
    the current global model (handles missing rare classes in skewed zones).
    """
    from sklearn.metrics import accuracy_score, f1_score

    unique_zones = sorted(np.unique(zone_ids).tolist())
    n_classes = int(len(np.unique(y_train)))
    n_feats = int(X_train.shape[1])
    n_zones = max(1, len(unique_zones))
    rows: List[Dict[str, Any]] = []

    def _softmax(logits: np.ndarray) -> np.ndarray:
        shifted = logits - np.max(logits, axis=1, keepdims=True)
        exps = np.exp(np.clip(shifted, -40.0, 40.0))
        return exps / np.sum(exps, axis=1, keepdims=True)

    # Pre-slice zones and one-hot targets once
    zone_data = []
    for z in unique_zones:
        mask = zone_ids == z
        Xz = np.asarray(X_train[mask], dtype=np.float64)
        yz = np.asarray(y_train[mask], dtype=np.int64)
        if len(yz) == 0:
            continue
        Yz = np.zeros((len(yz), n_classes), dtype=np.float64)
        Yz[np.arange(len(yz)), yz] = 1.0
        zone_data.append((Xz, Yz))

    local_steps = 12
    local_lr = 0.45
    l2_reg = 1e-3
    eff_rounds = max(rounds, 6)

    for eps in epsilons:
        rng = np.random.default_rng(seed)
        sigma = gaussian_noise_sigma(eps, delta=delta, clip_norm=clip_norm)
        global_w = np.zeros((n_classes, n_feats), dtype=np.float64)
        global_b = np.zeros(n_classes, dtype=np.float64)
        max_secagg_err = 0.0

        for _ in range(eff_rounds):
            client_deltas = []
            for Xz, Yz in zone_data:
                lw = global_w.copy()
                lb = global_b.copy()
                inv_n = 1.0 / float(len(Xz))
                for _step in range(local_steps):
                    probs = _softmax(Xz @ lw.T + lb)
                    diff = (probs - Yz) * inv_n
                    lw -= local_lr * (diff.T @ Xz + l2_reg * lw)
                    lb -= local_lr * diff.sum(axis=0)

                flat_delta = np.concatenate([(lw - global_w).ravel(), (lb - global_b).ravel()])
                flat_delta = clip_l2_norm(flat_delta, max_norm=clip_norm)
                if sigma > 0.0:
                    # Per-client Gaussian share so aggregate sum std equals sigma
                    per_client_sigma = sigma / math.sqrt(float(n_zones))
                    flat_delta = flat_delta + rng.normal(0.0, per_client_sigma, size=flat_delta.shape)
                client_deltas.append(flat_delta)

            if not client_deltas:
                break
            agg_delta, err = pairwise_secure_aggregate(client_deltas, seed=seed + len(rows))
            max_secagg_err = max(max_secagg_err, err)
            w_size = global_w.size
            global_w += agg_delta[:w_size].reshape(global_w.shape)
            global_b += agg_delta[w_size:]

        preds = np.argmax(X_test @ global_w.T + global_b, axis=1)
        acc = float(accuracy_score(y_test, preds))
        mf1 = float(f1_score(y_test, preds, average="macro", zero_division=0))
        eps_label = "Inf (No DP)" if not math.isfinite(eps) else f"{eps:.1f}"
        rows.append({
            "epsilon": eps_label,
            "delta": delta,
            "clip_norm": clip_norm,
            "noise_sigma": round(sigma, 4),
            "secagg_max_err": float(f"{max_secagg_err:.2e}"),
            "accuracy": round(acc, 4),
            "macro_f1": round(mf1, 4),
            "rounds": eff_rounds,
        })
    return rows
