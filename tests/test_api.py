"""
tests/test_api.py
=================
"""

from fastapi.testclient import TestClient
from api import app
from src.infer import get_preset_attack_samples

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "HEALTHY"
    assert "available_models_count" in data


def test_list_models():
    res = client.get("/api/v1/models")
    assert res.status_code == 200
    data = res.json()
    assert len(data["models"]) >= 12


def test_predict_single_flow():
    presets = get_preset_attack_samples()
    sample = presets["DDoS-SYN_Flood (Critical)"]
    
    payload = {
        "features": sample,
        "model_name": "LightGBM",
        "task": "8class",
        "include_explanation": True
    }
    res = client.post("/api/v1/predict", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["prediction"] == "DDoS"
    assert "confidence" in data
    assert "feature_attributions" in data


def test_calibrated_preset_predictions():
    """Verify all 6 calibrated threat/benign presets classify accurately on LightGBM."""
    presets = get_preset_attack_samples()
    expected = {
        "DDoS-SYN_Flood (Critical)": "DDoS",
        "Mirai-greip_flood (Critical)": "Mirai",
        "DictionaryBruteForce (Rare Minority)": "Brute Force",
        "SqlInjection / Web-Based (Rare Minority)": "Web-Based",
        "Recon-PortScan (Low/Medium)": "Recon",
        "BenignTraffic (Normal IoT Flow)": "Benign",
    }
    for name, exp_cat in expected.items():
        res = client.post("/api/v1/predict", json={"features": presets[name], "model_name": "LightGBM", "task": "8class"})
        assert res.status_code == 200
        assert res.json()["prediction"] == exp_cat


def test_predict_adaptive_flow():
    presets = get_preset_attack_samples()
    sample = presets["BenignTraffic (Normal IoT Flow)"]
    
    payload = {
        "features": sample,
        "task": "8class"
    }
    res = client.post("/api/v1/predict/adaptive", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "active_tier" in data


def test_predict_batch_flows():
    presets = get_preset_attack_samples()
    flows = [presets["DDoS-SYN_Flood (Critical)"], presets["BenignTraffic (Normal IoT Flow)"]]
    
    payload = {
        "flows": flows,
        "model_name": "CompactMLP",
        "task": "8class"
    }
    res = client.post("/api/v1/predict/batch", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["total_flows"] == 2


def test_analyze_csv_endpoint():
    import io
    import pandas as pd
    from src.schema import FEATURES
    
    # Create sample CSV in memory
    sample_data = {f: [10.0, 20.0] for f in FEATURES}
    df = pd.DataFrame(sample_data)
    csv_bytes = io.BytesIO()
    df.to_csv(csv_bytes, index=False)
    csv_bytes.seek(0)
    
    files = {"file": ("test_sample.csv", csv_bytes, "text/csv")}
    res = client.post("/api/v1/analyze/file?model_name=LightGBM&task=8class&max_rows=100", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["total_records_processed"] == 2
    assert "threat_distribution" in data
    assert "throughput_flows_per_sec" in data


def test_health_version_and_live_sockets():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["version"] == "2.1.0"

    sock_res = client.get("/api/v1/system/live-flows?limit=5")
    assert sock_res.status_code == 200
    sdata = sock_res.json()
    assert sdata["available"] is True
    assert sdata["estimated_features"] is True
    assert isinstance(sdata["flows"], list)


def test_firewall_rules_crud_and_enforcement():
    # Reject invalid CIDR
    bad = client.post("/api/v1/firewall/rules", json={"ip": "not-an-ip", "vector": "DDoS", "action": "IPTABLES_DROP"})
    assert bad.status_code == 400

    # Add a rule targeting a specific benign-traffic test IP and verify live enforcement
    add = client.post(
        "/api/v1/firewall/rules",
        json={"ip": "198.51.100.200/32", "vector": "DDoS", "sev": "High", "action": "IPTABLES_DROP"},
    )
    assert add.status_code == 200
    rule_id = add.json()["rule"]["id"]

    presets = get_preset_attack_samples()
    benign = presets["BenignTraffic (Normal IoT Flow)"]
    blocked = client.post(
        "/api/v1/predict",
        json={"features": benign, "model_name": "LightGBM", "task": "8class", "src_ip": "198.51.100.200"},
    )
    assert blocked.status_code == 200
    assert blocked.json()["firewall_action"] == "BLOCKED"
    assert blocked.json()["matched_rule_id"] == rule_id

    allowed = client.post(
        "/api/v1/predict",
        json={"features": benign, "model_name": "LightGBM", "task": "8class", "src_ip": "192.0.2.250"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["firewall_action"] == "ALLOW"

    rm = client.delete(f"/api/v1/firewall/rules/{rule_id}")
    assert rm.status_code == 200
    assert rm.json()["deleted"] == rule_id

    rst = client.post("/api/v1/firewall/rules/reset")
    assert rst.status_code == 200
    assert rst.json()["count"] == 5


def test_adaptive_fr5_deadband_hold_primed():
    presets = get_preset_attack_samples()
    sample = presets["BenignTraffic (Normal IoT Flow)"]
    r_high = client.post(
        "/api/v1/predict/adaptive",
        json={"features": sample, "task": "8class", "cpu_pct": 88.0, "force_step": True},
    )
    assert r_high.status_code == 200
    assert r_high.json()["active_tier"] == "MINIMAL"

    r_hold = client.post(
        "/api/v1/predict/adaptive",
        json={"features": sample, "task": "8class", "cpu_pct": 72.0, "force_step": True, "include_explanation": True},
    )
    assert r_hold.status_code == 200
    hdata = r_hold.json()
    assert hdata["active_tier"] == "MINIMAL"
    assert hdata["model_selected"] == "LogReg"
    assert isinstance(hdata.get("feature_attributions"), list)
