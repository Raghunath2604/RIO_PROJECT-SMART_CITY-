"""
tests/test_fleet_mlops.py
=========================
Tests for Smart City 4-node fleet orchestration, rolling MLOps drift guard,
Prometheus 0.0.4 metrics, live burst stress benchmark, and optional API key auth.
"""

import os
import sys

from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_fleet_status_tick_scenarios_and_reset():
    client.post("/api/v1/fleet/reset")
    st = client.get("/api/v1/fleet/status")
    assert st.status_code == 200
    data = st.json()
    assert data["totals"]["nodes_online"] == 4
    by_id = {n["node_id"]: n for n in data["nodes"]}
    # gw-mesh-04 starts primed from 88% -> 72% deadband hold (MINIMAL / LogReg)
    assert by_id["gw-mesh-04"]["active_tier"] == "MINIMAL"
    assert by_id["gw-mesh-04"]["model_selected"] == "LogReg"

    # Mixed urban tick processes 4 real CICIoT2023 flows
    t1 = client.post("/api/v1/fleet/tick", json={"scenario": "mixed"})
    assert t1.status_code == 200
    d1 = t1.json()
    assert d1["totals"]["flows_seen"] == 4
    assert len(d1["tick_events"]) == 4

    # DDoS surge shifts all nodes to MINIMAL
    t2 = client.post("/api/v1/fleet/tick", json={"scenario": "ddos_surge"})
    assert t2.status_code == 200
    assert all(n["active_tier"] == "MINIMAL" for n in t2.json()["nodes"])

    # Recovery hold (88% -> 72%) stays MINIMAL across all nodes
    t3 = client.post("/api/v1/fleet/tick", json={"scenario": "recovery_hold"})
    assert t3.status_code == 200
    assert all(n["active_tier"] == "MINIMAL" for n in t3.json()["nodes"])

    # Invalid scenario rejected
    bad = client.post("/api/v1/fleet/tick", json={"scenario": "bogus"})
    assert bad.status_code == 400

    # Reset restores clean counters
    rst = client.post("/api/v1/fleet/reset")
    assert rst.status_code == 200
    assert rst.json()["totals"]["flows_seen"] == 0


def test_drift_stress_and_prometheus_metrics():
    sr = client.post("/api/v1/benchmark/stress", json={"model_name": "CompactMLP", "flows": 20})
    assert sr.status_code == 200
    s = sr.json()
    assert s["flows_executed"] == 20
    assert s["throughput_flows_per_sec"] > 0
    assert 0.0 <= s["accuracy_pct"] <= 100.0
    assert s["p95_latency_us"] >= s["p50_latency_us"]

    dr = client.get("/api/v1/ops/drift")
    assert dr.status_code == 200
    d = dr.json()
    assert d["window_samples"] >= 20
    assert d["status"] in ("NOMINAL", "WATCH", "DRIFT_ALERT")
    assert d["p99_latency_us"] >= d["p50_latency_us"]

    pm = client.get("/api/v1/metrics/prometheus")
    assert pm.status_code == 200
    assert "text/plain" in pm.headers.get("content-type", "")
    body = pm.text
    assert "# TYPE fogids_predictions_total counter" in body
    assert "fogids_fr5_active_tier{tier=\"FULL\"}" in body
    assert "fogids_fleet_flows_total{node=\"gw-traffic-01\"" in body
    assert "fogids_drift_psi_score" in body


def test_optional_api_key_guard(monkeypatch):
    monkeypatch.setenv("FOGIDS_API_KEY", "prod-guard-secret-123")
    no_key = client.post(
        "/api/v1/firewall/rules",
        json={"ip": "198.51.100.222/32", "vector": "DDoS", "action": "IPTABLES_DROP"},
    )
    assert no_key.status_code == 401

    wrong_key = client.post(
        "/api/v1/firewall/rules",
        json={"ip": "198.51.100.222/32", "vector": "DDoS", "action": "IPTABLES_DROP"},
        headers={"X-API-Key": "wrong"},
    )
    assert wrong_key.status_code == 401

    ok = client.post(
        "/api/v1/firewall/rules",
        json={"ip": "198.51.100.222/32", "vector": "DDoS", "action": "IPTABLES_DROP"},
        headers={"X-API-Key": "prod-guard-secret-123"},
    )
    assert ok.status_code == 200
    rid = ok.json()["rule"]["id"]

    rm = client.delete(f"/api/v1/firewall/rules/{rid}", headers={"X-API-Key": "prod-guard-secret-123"})
    assert rm.status_code == 200


def test_vercel_serverless_ops_parity():
    api_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "api")
    if api_dir not in sys.path:
        sys.path.insert(0, api_dir)
    import index as vercel_index

    vc = TestClient(vercel_index.app)
    assert vc.get("/health").json()["version"] == "2.1.0"
    assert vc.get("/api/v1/fleet/status").status_code == 200
    assert vc.post("/api/v1/fleet/tick", json={"scenario": "mixed"}).json()["totals"]["flows_seen"] == 4
    assert vc.post("/api/v1/benchmark/stress", json={"model_name": "LogReg", "flows": 20}).status_code == 200
    assert vc.get("/api/v1/ops/drift").json()["window_samples"] >= 20
    pm = vc.get("/api/v1/metrics/prometheus")
    assert pm.status_code == 200
    assert "fogids_blocked_by_firewall_total" in pm.text
