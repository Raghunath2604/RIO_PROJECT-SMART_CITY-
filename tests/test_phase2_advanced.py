"""
tests/test_phase2_advanced.py
=============================
Automated verification for the advanced Phase-2 suite:
  - Differential Privacy (Gaussian mechanism) & pairwise-masked Secure Aggregation
  - Bounded L-inf adversarial evasion (binary flags preserved) & feature-squeezing defense
  - C99 TinyML INT8 header integrity, manifest SHA-256, and numerical parity check
  - Local FastAPI + Vercel serverless `/api/v1/phase2/summary` 11-table parity
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys

import joblib
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from api import app as local_app  # noqa: E402
from src.phase2_adversarial import (  # noqa: E402
    perturb_continuous_features,
    smooth_and_clip_defense,
)
from src.phase2_dp_and_secagg import (  # noqa: E402
    clip_l2_norm,
    gaussian_noise_sigma,
    pairwise_secure_aggregate,
)
from src.schema import FEATURES, sanitize_feature_matrix  # noqa: E402

EXPECTED_TABLES = (
    "feature_ablation",
    "ciciot_feature_ranking",
    "quantization_pruning",
    "federated_comparison",
    "threshold_policy",
    "hardware_simulation",
    "dp_federated_tradeoff",
    "adversarial_robustness",
    "hw_cost_features",
    "multiseed_stats",
    "soak_endurance",
)


def test_gaussian_noise_sigma_monotonic():
    s_inf = gaussian_noise_sigma(float("inf"))
    s_10 = gaussian_noise_sigma(10.0)
    s_5 = gaussian_noise_sigma(5.0)
    s_2 = gaussian_noise_sigma(2.0)
    s_1 = gaussian_noise_sigma(1.0)
    assert s_inf == 0.0
    assert 0.0 < s_10 < s_5 < s_2 < s_1


def test_clip_l2_norm_and_secagg_exact_cancellation():
    rng = np.random.default_rng(123)
    raw = rng.normal(0.0, 10.0, size=64)
    clipped = clip_l2_norm(raw, max_norm=1.0)
    assert np.linalg.norm(clipped) <= 1.0 + 1e-12

    updates = [rng.normal(0.0, 2.0, size=128) for _ in range(4)]
    recon, err = pairwise_secure_aggregate(updates, seed=99)
    true_mean = np.mean(updates, axis=0)
    assert np.allclose(recon, true_mean, atol=1e-10)
    assert err < 1e-10


def test_adversarial_preserves_binary_and_benign():
    X = np.zeros((10, 8), dtype=np.float64)
    X[:, 0:4] = 1.5
    X[:, 4:8] = 1.0  # mock binary flags
    attack_mask = np.array([True] * 5 + [False] * 5)
    X_adv = perturb_continuous_features(X, continuous_idx=[0, 1, 2, 3], epsilon=0.25, seed=7, attack_mask=attack_mask)

    # Binary flags untouched on all rows
    assert np.array_equal(X_adv[:, 4:8], X[:, 4:8])
    # Benign rows untouched on all columns
    assert np.array_equal(X_adv[5:, :], X[5:, :])
    # Attack continuous features shifted by exactly ±0.25
    assert np.allclose(np.abs(X_adv[:5, :4] - X[:5, :4]), 0.25)


def test_smooth_and_clip_defense_bounds():
    X = np.array([[-10.0, -0.13, 0.13, 9.9, 1.37]])
    Xd = smooth_and_clip_defense(X, z_cap=3.5, quant_step=0.25)
    assert np.all(np.abs(Xd) <= 3.5)
    assert np.allclose(Xd / 0.25, np.round(Xd / 0.25))


def _parse_c_array(text: str, name: str, dtype):
    m = re.search(rf"{re.escape(name)}\[\d+\]\s*=\s*\{{([^}}]+)\}};", text)
    assert m is not None, f"Missing array {name} in C99 header"
    nums = [float(tok.strip().rstrip("f")) for tok in m.group(1).replace("\n", " ").split(",") if tok.strip()]
    return np.array(nums, dtype=dtype)


def test_tinyml_c99_header_manifest_and_parity():
    hdr_path = os.path.join(ROOT, "models", "phase2", "ciciot_mlp_int8.h")
    mf_path = os.path.join(ROOT, "models", "phase2", "manifest.json")
    assert os.path.isfile(hdr_path)
    assert os.path.isfile(mf_path)

    with open(hdr_path, "rb") as bfp:
        raw_bytes = bfp.read()
    hdr_text = raw_bytes.decode("utf-8")
    with open(mf_path, "r", encoding="utf-8") as fp:
        mf = json.load(fp)

    art = mf["artifacts"]["ciciot_mlp_int8.h"]
    digest = hashlib.sha256(raw_bytes).hexdigest()
    assert len(raw_bytes) == art["size_bytes"]
    assert digest == art["sha256"]
    assert "fogids_predict_int8" in hdr_text

    # Reconstruct C99 forward pass from parsed arrays and compare against joblib QuantizedMLPClassifier
    mean = _parse_c_array(hdr_text, "FOGIDS_SCALER_MEAN", np.float32)
    scale = _parse_c_array(hdr_text, "FOGIDS_SCALER_SCALE", np.float32)
    dims = art["layer_dims"]
    n_layers = len(dims) - 1

    weights = []
    biases = []
    for li in range(n_layers):
        sc_m = re.search(rf"FOGIDS_W{li}_SCALE\s*=\s*([0-9eE+\-.]+)f;", hdr_text)
        assert sc_m is not None
        sc = np.float32(float(sc_m.group(1)))
        wq = _parse_c_array(hdr_text, f"FOGIDS_W{li}_Q", np.int8).reshape(dims[li], dims[li + 1])
        b = _parse_c_array(hdr_text, f"FOGIDS_B{li}", np.float32)
        weights.append(wq.astype(np.float32) * sc)
        biases.append(b)

    bundle = joblib.load(os.path.join(ROOT, "models", "phase2", "CICIoT_CompactMLP_8class_INT8_Pruned30.joblib"))
    q_est = bundle["estimator"] if isinstance(bundle, dict) else bundle
    df = pd.read_csv(os.path.join(ROOT, "datasets", "sample_test.csv")).head(25)
    X_raw, _ = sanitize_feature_matrix(df[FEATURES].values.astype(np.float64))
    X_f32 = X_raw.astype(np.float32)
    h = np.where(np.abs(scale) > 1e-12, (X_f32 - mean) / scale, X_f32 - mean).astype(np.float32)

    for li, (w, b) in enumerate(zip(weights, biases)):
        h = h @ w + b
        if li < n_layers - 1:
            h = np.maximum(h, 0.0)
    c_idx = np.argmax(h, axis=1)
    c_preds = np.asarray(q_est.classes_)[c_idx]
    h_in = np.where(np.abs(scale) > 1e-12, (X_f32 - mean) / scale, X_f32 - mean)
    py_preds = q_est.predict(h_in)
    assert np.mean(c_preds == py_preds) >= 0.99


def test_local_api_phase2_summary_has_all_11_tables():
    client = TestClient(local_app)
    res = client.get("/api/v1/phase2/summary")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    for k in EXPECTED_TABLES:
        assert k in body["tables"], f"Missing table {k}"
        assert len(body["tables"][k]) > 0, f"Empty table {k}"
    assert body["tinyml_export"] is not None
    assert body["tinyml_export"]["sha256"]


def test_vercel_phase2_bundle_has_all_11_tables():
    bundle_path = os.path.join(ROOT, "api", "models_lite", "phase2_summary.json")
    with open(bundle_path, "r", encoding="utf-8") as fp:
        body = json.load(fp)
    for k in EXPECTED_TABLES:
        assert k in body["tables"], f"Missing Vercel table {k}"
        assert len(body["tables"][k]) > 0, f"Empty Vercel table {k}"
    assert body.get("tinyml_export", {}).get("sha256")
