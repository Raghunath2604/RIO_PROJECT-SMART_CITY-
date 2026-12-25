"""
tests/test_phase2.py
====================
Comprehensive Phase-2 automated verification suite covering:
  - Symmetric INT8 quantization & magnitude pruning (`QuantizedMLPClassifier`, `PyTorchQuantizedMLP`)
  - LightGBM iteration pruning & False Positive Rate (`PrunedLGBMWrapper`, `compute_false_positive_rate`)
  - Hybrid feature ranking & collinear pruning (`rank_features_hybrid`)
  - Cost-sensitive threshold policy monotonicity (`predict_with_attack_threshold`, `tune_and_export_policies`)
  - Non-IID fog partitioning & PyTorch `FedProx` aggregation
  - OS-constrained Fog vs. Cloud WAN hardware simulation invariants
  - Phase-2 FastAPI endpoints & CLI argument parsers
"""

import os
import warnings

import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api import app
from cli import build_parser
from src.feature_selection import compute_correlation_filter, rank_features_hybrid
from src.federated_phase2 import partition_non_iid_zones, run_fedprox_mlp
from src.hardware_sim import (
    _run_worker_in_process,
    docker_cgroup_command,
    run_isolated_simulation,
)
from src.infer import get_preset_attack_samples
from src.quantize_prune import (
    PrunedLGBMWrapper,
    PyTorchQuantizedMLP,
    QuantizedLinearClassifier,
    QuantizedMLPClassifier,
    compute_false_positive_rate,
)
from src.schema import FEATURES
from src.threshold_tuner import tune_and_export_policies

warnings.filterwarnings("ignore")
client = TestClient(app)


def test_quantized_mlp_parity_and_footprint():
    mlp_b = joblib.load(os.path.join("models", "CompactMLP_8class.joblib"))
    presets = get_preset_attack_samples()
    X = np.array([[p.get(f, 0.0) for f in FEATURES] for p in presets.values()], dtype=np.float64)
    Xs = mlp_b["scaler"].transform(X)

    p_fp32 = mlp_b["estimator"].predict(Xs)
    q_clean = QuantizedMLPClassifier(mlp_b["estimator"], prune_sparsity=0.0)
    q_pruned = QuantizedMLPClassifier(mlp_b["estimator"], prune_sparsity=0.30)

    assert q_clean.predict(Xs).shape == p_fp32.shape
    assert np.mean(q_clean.predict(Xs) == p_fp32) >= 0.80
    assert q_pruned.actual_sparsity >= 0.25
    assert q_clean.packed_payload_bytes() < 25_000
    assert q_pruned.packed_payload_bytes() < q_clean.packed_payload_bytes()


def test_pytorch_dynamic_qint8_quantization():
    mlp_b = joblib.load(os.path.join("models", "CompactMLP_8class.joblib"))
    presets = get_preset_attack_samples()
    X = np.array([[p.get(f, 0.0) for f in FEATURES] for p in presets.values()], dtype=np.float64)
    Xs = mlp_b["scaler"].transform(X)

    q_pt = PyTorchQuantizedMLP(mlp_b["estimator"])
    probs = q_pt.predict_proba(Xs)
    assert probs.shape == (len(presets), len(mlp_b["estimator"].classes_))
    assert np.allclose(probs.sum(axis=1), 1.0, atol=1e-4)
    assert np.mean(q_pt.predict(Xs) == mlp_b["estimator"].predict(Xs)) >= 0.80
    assert q_pt.state_dict_bytes() < 25_000


def test_pruned_lgbm_quantized_logreg_and_fpr():
    lgb_b = joblib.load(os.path.join("models", "LightGBM_8class.joblib"))
    lr_b = joblib.load(os.path.join("models", "LogReg_8class.joblib"))
    presets = get_preset_attack_samples()
    X = np.array([[p.get(f, 0.0) for f in FEATURES] for p in presets.values()], dtype=np.float64)

    pr_lg = PrunedLGBMWrapper(lgb_b["estimator"], num_iteration=40)
    assert pr_lg.predict(lgb_b["scaler"].transform(X)).shape == (len(presets),)
    assert pr_lg.packed_payload_bytes() > 0

    q_lr = QuantizedLinearClassifier(lr_b["estimator"])
    probs_lr = q_lr.predict_proba(lr_b["scaler"].transform(X))
    assert np.allclose(probs_lr.sum(axis=1), 1.0, atol=1e-4)

    y_true = np.array(["Benign", "Benign", "DDoS", "DoS"])
    y_pred = np.array(["Benign", "DDoS", "DDoS", "Benign"])
    assert compute_false_positive_rate(y_true, y_pred, benign_label="Benign") == pytest.approx(0.5)


def test_feature_ranking_and_collinear_filter():
    rng = np.random.default_rng(7)
    n = 120
    f1 = rng.normal(0.0, 1.0, n)
    df = pd.DataFrame({
        "f1": f1,
        "f1_dup": f1 * 3.0 + 1.0,  # Exact linear collinear duplicate (|r| == 1.0)
        "f2": rng.normal(0.0, 1.0, n),
        "f3": rng.uniform(0.0, 5.0, n),
    })
    df["target"] = np.where(df["f1"] + 0.3 * df["f2"] > 0.0, "Attack", "Normal")

    kept, dropped = compute_correlation_filter(df, threshold=0.90, feature_cols=["f1", "f1_dup", "f2", "f3"])
    assert "f1_dup" in dropped
    assert "f1" in kept

    rank_df, ordered = rank_features_hybrid(df, target_col="target", feature_cols=["f1", "f1_dup", "f2", "f3"])
    assert len(rank_df) == 4
    assert ordered[0] in kept
    assert rank_df["lgbm_importance_norm"].sum() == pytest.approx(1.0, abs=1e-4)


def test_threshold_policy_monotonicity_and_export(tmp_path):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder, StandardScaler

    rng = np.random.default_rng(11)
    X_tr = rng.normal(size=(160, 4))
    y_tr = np.where(X_tr[:, 0] > 0.2, "DoS", np.where(X_tr[:, 1] > 1.0, "Backdoor", "Normal"))
    X_te = rng.normal(size=(80, 4))
    y_te = np.where(X_te[:, 0] > 0.2, "DoS", np.where(X_te[:, 1] > 1.0, "Backdoor", "Normal"))

    sc = StandardScaler().fit(X_tr)
    le = LabelEncoder().fit(np.concatenate([y_tr, y_te]))
    clf = LogisticRegression().fit(sc.transform(X_tr), le.transform(y_tr))

    out_json = tmp_path / "policy.json"
    sweep_df, pol = tune_and_export_policies(
        clf, sc, le, X_tr, y_tr, X_te, y_te,
        benign_label="Normal", rare_labels=("Backdoor",),
        output_policy_path=str(out_json),
        thresholds=[0.20, 0.50, 0.85],
    )
    assert out_json.exists()
    assert set(pol["profiles"].keys()) == {"zero_miss_edge", "balanced_default", "low_fpr_soc"}
    # Higher attack threshold tau must yield lower or equal FPR vs low tau
    fpr_low_tau = float(sweep_df.loc[sweep_df["attack_threshold"] == 0.20, "test_fpr"].iloc[0])
    fpr_high_tau = float(sweep_df.loc[sweep_df["attack_threshold"] == 0.85, "test_fpr"].iloc[0])
    assert fpr_high_tau <= fpr_low_tau


def test_fedprox_and_non_iid_partition():
    rng = np.random.default_rng(99)
    n = 240
    feats = ["a", "b", "c", "d"]
    X = rng.normal(size=(n, 4))
    labels = np.array(["Normal", "DoS", "Backdoor", "Recon"])[rng.integers(0, 4, size=n)]
    df = pd.DataFrame(X, columns=feats)
    df["label_10"] = labels
    df["session_id"] = [f"s_{i // 15}" for i in range(n)]

    nodes = partition_non_iid_zones(df, label_col="label_10", n_nodes=4, alpha=0.4, seed=42)
    assert len(nodes) == 4
    assert sum(len(d) for d in nodes) == n

    res = run_fedprox_mlp(
        nodes, df.iloc[:60], feature_cols=feats, label_col="label_10",
        benign_label="Normal", rare_labels=("Backdoor",),
        rounds=2, local_epochs=1, mu=0.05, batch_size=32, seed=42
    )
    assert 0.0 <= res["accuracy"] <= 1.0
    assert res["model_kb"] > 0.0


def test_hardware_simulation_cloud_vs_fog_invariants():
    cloud = _run_worker_in_process("Cloud-Baseline-WAN", "LightGBM", n_flows=25, seed=42)
    fog_int8 = run_isolated_simulation("Fog-Pi4-Sim-256MB", "CompactMLP-INT8", n_flows=25, seed=42, isolate_subprocess=True)

    assert cloud["mean_latency_ms"] > fog_int8["mean_latency_ms"] * 3.0
    assert cloud["energy_mj_per_flow"] > fog_int8["energy_mj_per_flow"] * 5.0
    assert fog_int8["within_ram_budget"] is True
    assert "--cpus=" in docker_cgroup_command("Fog-Pi4-Sim-256MB", 200)


def test_phase2_api_endpoints():
    r_sum = client.get("/api/v1/phase2/summary")
    assert r_sum.status_code == 200
    assert r_sum.json()["success"] is True

    r_sim = client.post("/api/v1/phase2/simulate-cloud-vs-fog", json={
        "profile_name": "Fog-Pi4-Sim-256MB",
        "model_mode": "CompactMLP-INT8",
        "n_flows": 20,
    })
    assert r_sim.status_code == 200
    d_sim = r_sim.json()
    assert d_sim["speedup_vs_cloud"] > 1.0
    assert d_sim["energy_reduction_vs_cloud"] > 1.0

    r_bad = client.post("/api/v1/phase2/simulate-cloud-vs-fog", json={
        "profile_name": "InvalidProfile", "model_mode": "CompactMLP-INT8", "n_flows": 20
    })
    assert r_bad.status_code == 400

    presets = get_preset_attack_samples()
    r_pol = client.post("/api/v1/phase2/predict-policy", json={
        "features": presets["DDoS-SYN_Flood (Critical)"],
        "policy_profile": "balanced_default",
    })
    assert r_pol.status_code == 200
    assert r_pol.json()["prediction"] == "DDoS"


def test_phase2_cli_parsers():
    parser = build_parser()
    args_sim = parser.parse_args(["simulate-fog", "--profile", "Fog-Pi4-Sim-256MB", "--compare-cloud", "--flows", "50"])
    assert args_sim.command == "simulate-fog"
    assert args_sim.compare_cloud is True
    args_sum = parser.parse_args(["phase2-summary"])
    assert args_sum.command == "phase2-summary"
