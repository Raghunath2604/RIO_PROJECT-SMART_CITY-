"""
tests/test_production_hardening.py
==================================
Regression tests for production validation, security headers, CORS,
upload size caps, filename sanitization, path traversal protection,
and HTTPException propagation across BOTH api/index.py (Vercel) and api.py (local).
"""

import importlib.util
import os
import pytest
from fastapi.testclient import TestClient

from api import app as local_app
from src.schema import FEATURES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "vercel_api_index", os.path.join(ROOT, "api", "index.py")
)
_vercel_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_vercel_mod)
vercel_app = _vercel_mod.app

vercel_client = TestClient(vercel_app)
local_client = TestClient(local_app)

SEC_HEADERS = (
    "x-content-type-options",
    "x-frame-options",
    "referrer-policy",
    "permissions-policy",
)


def _csv_bytes(rows, cols=FEATURES):
    header = ",".join(cols) + "\n"
    body = "".join(",".join(str(v) for v in r) + "\n" for r in rows)
    return (header + body).encode("utf-8")


# ---------------------------------------------------------------------------
# Security Headers & CORS
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("client", [vercel_client, local_client])
def test_security_headers_and_safe_cors(client):
    res = client.get("/health", headers={"Origin": "https://example.com"})
    assert res.status_code == 200
    for h in SEC_HEADERS:
        assert h in res.headers, f"Missing header: {h}"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    # Wildcard CORS must never allow credentials
    assert res.headers.get("access-control-allow-credentials", "").lower() != "true"


def test_vercel_health_reports_version_and_models():
    res = vercel_client.get("/health")
    assert res.status_code == 200
    d = res.json()
    assert d["status"] == "HEALTHY"
    assert d["ml_models_loaded"] == 6
    assert d["version"] == "2.1.0"
    assert d["bundle_version"] == "2.0.0"


def test_vercel_xai_direction_matches_predicted_class():
    presets = vercel_client.get("/api/v1/presets").json()["presets"]
    ben = vercel_client.post(
        "/api/v1/predict",
        json={"features": presets["BenignTraffic"]["features"], "model_name": "LightGBM", "task": "8class", "include_explanation": True},
    ).json()
    assert ben["prediction"] == "Benign"
    pos_ben = [a for a in ben["feature_attributions"] if a["impact"] > 0]
    assert pos_ben and all(a["direction"] == "Benign Support" for a in pos_ben)

    atk = vercel_client.post(
        "/api/v1/predict",
        json={"features": presets["DDoS-SYN_Flood"]["features"], "model_name": "LightGBM", "task": "8class", "include_explanation": True},
    ).json()
    assert atk["prediction"] == "DDoS"
    pos_atk = [a for a in atk["feature_attributions"] if a["impact"] > 0]
    assert pos_atk and all(a["direction"] == "Attack Support" for a in pos_atk)


def test_vercel_sim_reports_mean_and_p50_speedup():
    r = vercel_client.post(
        "/api/v1/phase2/simulate-cloud-vs-fog",
        json={"profile_name": "Fog-Pi4-Sim-256MB", "model_mode": "CompactMLP-INT8"},
    )
    assert r.status_code == 200
    d = r.json()
    assert 35.0 <= d["speedup_vs_cloud"] <= 40.0
    assert 42.0 <= d["p50_speedup_vs_cloud"] <= 48.0
    assert d["energy_reduction_vs_cloud"] > 100.0


def test_local_favicons_served():
    assert local_client.get("/favicon.svg").status_code == 200
    assert local_client.get("/favicon.ico").status_code == 200


def test_local_binary_and_policy_parity():
    presets = local_client.get("/api/v1/presets").json()["presets"]
    rb = local_client.post(
        "/api/v1/predict",
        json={"features": presets["DDoS-SYN_Flood"]["features"], "model_name": "LightGBM", "task": "binary"},
    )
    assert rb.status_code == 200
    assert rb.json()["prediction"] == "Attack"
    assert "Attack" in rb.json()["probabilities"]

    rx = local_client.post(
        "/api/v1/predict",
        json={"features": presets["DDoS-SYN_Flood"]["features"], "model_name": "CompactMLP", "task": "8class", "include_explanation": True},
    )
    assert rx.status_code == 200
    attrs = rx.json()["feature_attributions"]
    assert attrs and "value" in attrs[0] and "impact" in attrs[0] and "raw_value" in attrs[0] and "impact_score" in attrs[0]

    rp = local_client.post(
        "/api/v1/phase2/predict-policy",
        json={"features": presets["BenignTraffic"]["features"], "policy_profile": "balanced_default", "model_name": "LightGBM", "task": "8class"},
    )
    assert rp.status_code == 200
    assert 0.0 <= rp.json()["attack_probability"] <= 1.0


# ---------------------------------------------------------------------------
# Vercel Serverless Entrypoint (api/index.py) Edge Cases
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("bad_features", ["not-a-dict", 123, None, True])
def test_vercel_rejects_bad_features_type(bad_features):
    res = vercel_client.post("/api/v1/predict", json={"features": bad_features})
    assert res.status_code == 400


@pytest.mark.parametrize("bad_cpu", ["oops", True, False, {}, []])
def test_vercel_rejects_bad_cpu_pct(bad_cpu):
    res = vercel_client.post(
        "/api/v1/predict/adaptive",
        json={"features": {"Rate": 100.0}, "cpu_pct": bad_cpu},
    )
    assert res.status_code == 400


@pytest.mark.parametrize("edge_cpu,expected_tier", [(-50, "FULL"), (150, "MINIMAL")])
def test_vercel_clamps_out_of_range_cpu_pct(edge_cpu, expected_tier):
    res = vercel_client.post(
        "/api/v1/predict/adaptive",
        json={"features": {"Rate": 100.0}, "cpu_pct": edge_cpu},
    )
    assert res.status_code == 200
    d = res.json()
    assert d["active_tier"] == expected_tier
    assert 0.0 <= d["system_cpu_observed_pct"] <= 100.0


def test_vercel_batch_validation():
    assert vercel_client.post("/api/v1/predict/batch", json={"flows": []}).status_code == 400
    assert vercel_client.post("/api/v1/predict/batch", json={"flows": ["bad"]}).status_code == 400
    assert vercel_client.post(
        "/api/v1/predict/batch", json={"flows": [{}] * 2001}
    ).status_code == 400


def test_vercel_csv_validation_and_sanitization():
    # Wrong columns -> 400
    bad_cols = _csv_bytes([[1, 2]], cols=["foo", "bar"])
    r = vercel_client.post("/api/v1/analyze/file", files={"file": ("bad.csv", bad_cols, "text/csv")})
    assert r.status_code == 400

    # Empty file -> 400
    r = vercel_client.post("/api/v1/analyze/file", files={"file": ("empty.csv", b"", "text/csv")})
    assert r.status_code == 400

    # Header-only CSV -> 400
    r = vercel_client.post("/api/v1/analyze/file", files={"file": ("hdr.csv", _csv_bytes([]), "text/csv")})
    assert r.status_code == 400

    # Oversized (> 5 MB) -> 413
    big = b"a" * (5 * 1024 * 1024 + 10)
    r = vercel_client.post("/api/v1/analyze/file", files={"file": ("big.csv", big, "text/csv")})
    assert r.status_code == 413

    # XSS / traversal filename sanitized
    ok_csv = _csv_bytes([[0.0] * len(FEATURES)])
    r = vercel_client.post(
        "/api/v1/analyze/file",
        files={"file": ("../../<img src=x onerror=alert(1)>.csv", ok_csv, "text/csv")},
    )
    assert r.status_code == 200
    fname = r.json()["filename"]
    assert "<" not in fname and ">" not in fname and "/" not in fname and ".." not in fname


def test_vercel_invalid_policy_and_sim_profile():
    r = vercel_client.post(
        "/api/v1/phase2/predict-policy",
        json={"features": {"Rate": 100.0}, "policy_profile": "does_not_exist"},
    )
    assert r.status_code == 400

    r = vercel_client.post(
        "/api/v1/phase2/simulate-cloud-vs-fog",
        json={"profile_name": "Fake-Node", "model_mode": "Nope"},
    )
    assert r.status_code == 400


def test_vercel_alerts_limit_bounds():
    assert vercel_client.get("/api/v1/alerts?limit=0").status_code == 422
    assert vercel_client.get("/api/v1/alerts?limit=201").status_code == 422
    assert vercel_client.get("/api/v1/alerts?limit=10").status_code == 200


# ---------------------------------------------------------------------------
# Local Full Backend (api.py) Edge Cases & HTTPException Propagation
# ---------------------------------------------------------------------------
def test_local_csv_errors_return_400_not_500():
    # Wrong columns -> 400 (previously swallowed into 500)
    r = local_client.post(
        "/api/v1/analyze/file",
        files={"file": ("bad.csv", _csv_bytes([[1, 2]], cols=["a", "b"]), "text/csv")},
    )
    assert r.status_code == 400

    # Empty CSV -> 400
    r = local_client.post("/api/v1/analyze/file", files={"file": ("empty.csv", b"", "text/csv")})
    assert r.status_code == 400

    # Header-only CSV -> 400
    r = local_client.post("/api/v1/analyze/file", files={"file": ("hdr.csv", _csv_bytes([]), "text/csv")})
    assert r.status_code == 400

    # Non-numeric cell -> 400
    bad_num = _csv_bytes([["not_a_num"] * len(FEATURES)])
    r = local_client.post("/api/v1/analyze/file", files={"file": ("str.csv", bad_num, "text/csv")})
    assert r.status_code == 400

    # Oversized -> 413
    big = b"a" * (5 * 1024 * 1024 + 10)
    r = local_client.post("/api/v1/analyze/file", files={"file": ("big.csv", big, "text/csv")})
    assert r.status_code == 413


def test_local_empty_batch_and_alerts_bounds():
    assert local_client.post("/api/v1/predict/batch", json={"flows": []}).status_code == 400
    assert local_client.get("/api/v1/alerts?limit=0").status_code == 422
    assert local_client.get("/api/v1/alerts?limit=999").status_code == 422


def test_local_adaptive_with_cpu_pct():
    seq = [(20.0, "FULL"), (60.0, "REDUCED"), (90.0, "MINIMAL"), (72.0, "MINIMAL"), (35.0, "FULL")]
    for cpu_val, exp_tier in seq:
        r = local_client.post(
            "/api/v1/predict/adaptive",
            json={"features": {"Rate": 100.0}, "cpu_pct": cpu_val},
        )
        assert r.status_code == 200
        assert r.json()["active_tier"] == exp_tier


def test_local_assets_blocks_path_traversal():
    r = local_client.get("/assets/../../api.py")
    assert r.status_code in (400, 404)
    r = local_client.get("/assets/%2e%2e/%2e%2e/api.py")
    assert r.status_code in (400, 404)
    r = local_client.get("/assets/architecture.png")
    assert r.status_code == 200


def test_real_sample_flows_and_system_live_endpoints():
    # Local real host telemetry via psutil
    rl = local_client.get("/api/v1/system/live")
    assert rl.status_code == 200
    dl = rl.json()
    assert dl["mode"] == "real_host_telemetry"
    assert isinstance(dl["cpu_pct"], (int, float))
    assert isinstance(dl["ram_pct"], (int, float))
    assert "net_io" in dl and "connections" in dl

    # Vercel honest serverless telemetry
    rv = vercel_client.get("/api/v1/system/live")
    assert rv.status_code == 200
    dv = rv.json()
    assert dv["mode"] == "serverless_runtime"
    assert dv["cpu_pct"] is None

    # Real CICIoT2023 sample flows on both runtimes
    for c in (local_client, vercel_client):
        rf = c.get("/api/v1/sample-flows?limit=5")
        assert rf.status_code == 200
        jf = rf.json()
        assert jf["count"] == 5
        assert len(jf["flows"][0]["features"]) == 46
        assert jf["flows"][0]["ground_truth_8"]


def test_sample_test_csv_is_real_ciciot2023_and_high_accuracy():
    """Guards against synthetic noise accidentally replacing real CICIoT2023 test flows."""
    import hashlib
    import pandas as pd

    p_local = os.path.join(ROOT, "datasets", "sample_test.csv")
    p_lite = os.path.join(ROOT, "api", "models_lite", "sample_test.csv")
    assert hashlib.sha256(open(p_local, "rb").read()).hexdigest() == hashlib.sha256(open(p_lite, "rb").read()).hexdigest()

    df = pd.read_csv(p_local)
    assert len(df) == 200
    assert df["label_8"].nunique() == 8
    # Real CICIoT2023 IAT is tens of millions, never ~5
    assert df["IAT"].mean() > 1e6
    assert df["Duration"].mean() > 30.0

    # Verify real LightGBM 8-class achieves >= 90% accuracy on the 200 real test rows
    res = vercel_client.post(
        "/api/v1/predict/batch",
        json={"flows": df[FEATURES].to_dict(orient="records"), "model_name": "LightGBM", "task": "8class"},
    )
    assert res.status_code == 200
    preds = [p["prediction"] for p in res.json()["predictions"]]
    acc = sum(p == t for p, t in zip(preds, df["label_8"].tolist())) / len(df)
    assert acc >= 0.90, f"Expected >=90% real CICIoT2023 accuracy, got {acc:.2%}"


@pytest.mark.parametrize("client,service", [(vercel_client, "fog-ids-vercel"), (local_client, "fog-ids-local")])
def test_request_id_latency_and_metrics(client, service):
    res = client.get("/health", headers={"X-Request-ID": "trace-abc-123"})
    assert res.status_code == 200
    assert res.headers.get("x-request-id") == "trace-abc-123"
    assert float(res.headers.get("x-process-time-ms", "-1")) >= 0.0

    # Unsafe caller Request-ID is replaced with a fresh safe ID
    res_bad = client.get("/health", headers={"X-Request-ID": "<script>alert(1)</script>"})
    assert "<" not in res_bad.headers.get("x-request-id", "")

    rm = client.get("/api/v1/metrics")
    assert rm.status_code == 200
    dm = rm.json()
    assert dm["service"] == service
    assert dm["requests_total"] >= 1
    assert dm["rate_limit_rpm"] >= 1


def test_local_invalid_model_and_task_return_400():
    r1 = local_client.post("/api/v1/predict", json={"features": {"Rate": 100.0}, "model_name": "BadModel", "task": "8class"})
    assert r1.status_code == 400
    r2 = local_client.post("/api/v1/predict", json={"features": {"Rate": 100.0}, "model_name": "LightGBM", "task": "bad_task"})
    assert r2.status_code == 400
    r3 = local_client.post("/api/v1/predict/batch", json={"flows": [{"Rate": 100.0}], "model_name": "NoSuch", "task": "8class"})
    assert r3.status_code == 400
    r4 = local_client.post("/api/v1/phase2/predict-policy", json={"features": {"Rate": 100.0}, "model_name": "NoSuch"})
    assert r4.status_code == 400


def test_rate_limiter_enforces_429(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    _vercel_mod._RATE_BUCKETS.clear()
    try:
        assert vercel_client.get("/api/v1/metrics").status_code == 200
        assert vercel_client.get("/api/v1/metrics").status_code == 200
        r429 = vercel_client.get("/api/v1/metrics")
        assert r429.status_code == 429
        assert r429.headers.get("retry-after") == "60"
    finally:
        _vercel_mod._RATE_BUCKETS.clear()


def test_security_logger_thread_safety(tmp_path):
    import json
    import threading
    from src.security_logger import SecurityEventLogger

    log_file = str(tmp_path / "concurrent_alerts.jsonl")
    logger = SecurityEventLogger(log_file=log_file)

    def _write(i):
        logger.log_threat_event(
            prediction="DDoS", category="DDoS", severity="Low",
            confidence=0.99, latency_us=120.0, model_used="LogReg", node_id=f"n-{i}"
        )

    threads = [threading.Thread(target=_write, args=(i,)) for i in range(25)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Log entries preserve JSON validity
    lines = [ln for ln in open(log_file, encoding="utf-8").read().splitlines() if ln.strip()]
    assert len(lines) == 25
    assert all(isinstance(json.loads(ln), dict) for ln in lines)


@pytest.mark.parametrize("client", [vercel_client, local_client])
def test_cors_allows_delete_and_fr5_atomic_sweep(client):
    pre = client.options(
        "/api/v1/firewall/rules/FW-9999",
        headers={"Origin": "https://example.com", "Access-Control-Request-Method": "DELETE"},
    )
    assert pre.status_code == 200
    assert "DELETE" in pre.headers.get("access-control-allow-methods", "")

    sw = client.post("/api/v1/fr5/sweep", json={"cpu_sequence": [20, 60, 90, 72, 35], "task": "8class"})
    assert sw.status_code == 200
    tiers = [s["active_tier"] for s in sw.json()["steps"]]
    assert tiers == ["FULL", "REDUCED", "MINIMAL", "MINIMAL", "FULL"]
    assert "HOLD" in sw.json()["steps"][3]["behavior"]

    # Stateless prev_tier honors MINIMAL deadband hold at 72% CPU
    hold = client.post(
        "/api/v1/predict/adaptive",
        json={"features": {"Rate": 100.0}, "cpu_pct": 72, "prev_tier": "MINIMAL"},
    )
    assert hold.status_code == 200
    assert hold.json()["active_tier"] == "MINIMAL"

    al = client.get("/api/v1/alerts?limit=5")
    assert al.status_code == 200
    assert "total_count" in al.json()


def test_vercel_live_telemetry_and_sim_live_probe():
    rt = vercel_client.get("/api/v1/system/live")
    assert rt.status_code == 200
    d = rt.json()
    assert d["mode"] == "serverless_runtime"
    assert d["cpu_pct"] is None
    assert d["raw_packet_sniffing"] is False
    assert d["instance_id"] and isinstance(d["cpu_time_s"], (int, float))
    assert "requests_total" in d and "predictions_total" in d and "drift_status" in d

    rs = vercel_client.post(
        "/api/v1/phase2/simulate-cloud-vs-fog",
        json={"profile_name": "Fog-Pi4-Sim-256MB", "model_mode": "CompactMLP-INT8"},
    )
    assert rs.status_code == 200
    assert "live_probe" in rs.json()
    assert rs.json()["live_probe"]["latency_us"] > 0

    for c in (vercel_client, local_client):
        snap = c.get("/api/v1/audit/snapshot?alert_limit=10")
        assert snap.status_code == 200
        sd = snap.json()
        for k in ("health", "metrics", "drift", "fleet", "rules", "alerts", "phase2"):
            assert k in sd
