"""
api/index.py
============
Production Vercel Serverless Entrypoint for Fog-IDS.
Executes REAL trained weights (LightGBM, CompactMLP, LogReg for binary & 8class)
via zero-dependency pure-Python math (api/pure_ml_engine.py + models_lite/).

Hardened with strict input validation, security response headers,
upload size limits, filename sanitization, and thread-safe state updates.
"""

from __future__ import annotations
import csv
import io
import ipaddress
import json
import math
import os
import platform
import re
import sys
import threading
import time
import uuid
from collections import Counter, deque
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse

API_DIR = os.path.dirname(os.path.abspath(__file__))
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

from ops_runtime import (  # noqa: E402
    DriftMonitor,
    FleetState,
    format_prometheus_metrics,
    verify_optional_api_key,
)
from pure_ml_engine import PureMLEngine, THREAT_LEVELS  # noqa: E402

MODELS_LITE_DIR = os.path.join(API_DIR, "models_lite")
BUNDLE_PATH = os.path.join(MODELS_LITE_DIR, "pure_ml_bundle.json.gz")
PHASE2_PATH = os.path.join(MODELS_LITE_DIR, "phase2_summary.json")
SAMPLE_CSV_PATH = os.path.join(MODELS_LITE_DIR, "sample_test.csv")

MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MB upload limit
MAX_BATCH_FLOWS = 2000

app = FastAPI(
    title="Fog-IDS Production Edge API",
    description="Real-ML Lightweight Intrusion Detection API for Smart City Fog Nodes (Pure-Python Verified Weights)",
    version="2.1.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
)

# Safe CORS: wildcard origin never paired with credentials
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "X-Request-ID", "X-API-Key"],
    expose_headers=["X-Request-ID", "X-Process-Time-Ms"],
)

_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: Dict[str, deque] = {}
_METRICS_LOCK = threading.Lock()
_METRICS = {
    "requests_total": 0,
    "errors_4xx": 0,
    "errors_5xx": 0,
    "rate_limited_total": 0,
    "predictions_total": 0,
    "attacks_detected_total": 0,
    "blocked_by_firewall_total": 0,
    "total_latency_ms": 0.0,
}

_BLOCK_ACTIONS = {"IPTABLES_DROP", "PORT_ISOLATE", "WAF_BLOCK", "RATE_LIMIT_10"}
_VALID_FW_ACTIONS = _BLOCK_ACTIONS | {"ALERT_LOG", "ALLOW_FLOW"}
_DEFAULT_FW_RULES: List[Dict[str, Any]] = [
    {"id": "FW-1092", "ip": "198.51.100.44/32", "vector": "DDoS", "sev": "Critical", "action": "IPTABLES_DROP", "node": "Edge Policy", "time": "baseline"},
    {"id": "FW-1093", "ip": "203.0.113.89/32", "vector": "Mirai", "sev": "Critical", "action": "PORT_ISOLATE", "node": "Edge Policy", "time": "baseline"},
    {"id": "FW-1094", "ip": "192.0.2.112/32", "vector": "Brute Force", "sev": "High", "action": "RATE_LIMIT_10", "node": "Edge Policy", "time": "baseline"},
    {"id": "FW-1095", "ip": "198.51.100.18/32", "vector": "Web-Based", "sev": "High", "action": "WAF_BLOCK", "node": "Edge Policy", "time": "baseline"},
    {"id": "FW-1096", "ip": "203.0.113.14/32", "vector": "Recon", "sev": "Low", "action": "ALERT_LOG", "node": "Edge Policy", "time": "baseline"},
]
_FW_LOCK = threading.Lock()
_FW_RULES: List[Dict[str, Any]] = [dict(r) for r in _DEFAULT_FW_RULES]
_FW_SEQ = 2001
_DRIFT = DriftMonitor(window_size=200)
_FLEET = FleetState()
_SAMPLE_CACHE_LOCK = threading.Lock()
_SAMPLE_FLOWS_CACHE: List[Dict[str, Any]] = []


def _load_sample_flows_cached() -> List[Dict[str, Any]]:
    with _SAMPLE_CACHE_LOCK:
        if _SAMPLE_FLOWS_CACHE:
            return _SAMPLE_FLOWS_CACHE
        if not os.path.exists(SAMPLE_CSV_PATH):
            return []
        with open(SAMPLE_CSV_PATH, "r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if idx >= 200:
                    break
                feat = {}
                for col in ENGINE.features:
                    try:
                        num = float(row.get(col, 0.0))
                        feat[col] = num if math.isfinite(num) else 0.0
                    except (TypeError, ValueError):
                        feat[col] = 0.0
                _SAMPLE_FLOWS_CACHE.append({
                    "index": idx + 1,
                    "ground_truth_8": str(row.get("label_8", "")),
                    "features": feat,
                })
        return _SAMPLE_FLOWS_CACHE


def _require_optional_key(request: Request) -> None:
    if not verify_optional_api_key(request.headers.get("x-api-key")):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header.")


def _match_firewall_rule(src_ip: Optional[str], category: str) -> Tuple[str, Optional[str]]:
    cat_l = str(category or "").strip().lower()
    ip_obj = None
    if src_ip:
        try:
            ip_obj = ipaddress.ip_address(str(src_ip).strip().split("/")[0])
        except ValueError:
            ip_obj = None
    with _FW_LOCK:
        for r in _FW_RULES:
            vec_l = str(r.get("vector", "")).lower()
            ip_match = False
            if ip_obj is not None and r.get("ip"):
                try:
                    ip_match = ip_obj in ipaddress.ip_network(str(r["ip"]), strict=False)
                except ValueError:
                    ip_match = False
            vec_match = bool(cat_l and cat_l not in ("benign", "benigntraffic") and (vec_l == cat_l or cat_l in vec_l))
            if ip_match or vec_match:
                act = str(r.get("action", "ALLOW_FLOW"))
                if act in _BLOCK_ACTIONS:
                    with _METRICS_LOCK:
                        _METRICS["blocked_by_firewall_total"] += 1
                    return "BLOCKED", r.get("id")
                if act == "ALERT_LOG":
                    return "MONITOR", r.get("id")
                return "ALLOW", r.get("id")
    return "ALLOW", None


def _validate_cidr(raw_ip: str) -> str:
    try:
        return str(ipaddress.ip_network(str(raw_ip).strip(), strict=False))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid IP or CIDR '{raw_ip}'.") from e
_SAFE_REQ_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def _rate_limit_rpm() -> int:
    try:
        return max(1, int(os.getenv("RATE_LIMIT_PER_MINUTE", "1200")))
    except ValueError:
        return 1200


def _check_rate_limit(client_ip: str) -> bool:
    rpm = _rate_limit_rpm()
    now = time.monotonic()
    cutoff = now - 60.0
    with _RATE_LOCK:
        dq = _RATE_BUCKETS.get(client_ip)
        if dq is None:
            if len(_RATE_BUCKETS) > 10000:
                _RATE_BUCKETS.clear()
            dq = deque()
            _RATE_BUCKETS[client_ip] = dq
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= rpm:
            return False
        dq.append(now)
        return True


def _record_prediction(category: str) -> None:
    with _METRICS_LOCK:
        _METRICS["predictions_total"] += 1
        if str(category) not in ("Benign", "BenignTraffic", "0"):
            _METRICS["attacks_detected_total"] += 1


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", uuid.uuid4().hex[:16])
    with _METRICS_LOCK:
        _METRICS["errors_5xx"] += 1
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error", "request_id": req_id},
        headers={"X-Request-ID": req_id},
    )


@app.middleware("http")
async def add_security_and_telemetry_headers(request: Request, call_next):
    raw_id = request.headers.get("x-request-id", "")
    req_id = raw_id if _SAFE_REQ_ID.match(raw_id) else uuid.uuid4().hex[:16]
    request.state.request_id = req_id
    t0 = time.perf_counter()

    client_ip = request.client.host if request.client else "unknown"
    if request.url.path.startswith("/api/") and not _check_rate_limit(client_ip):
        with _METRICS_LOCK:
            _METRICS["requests_total"] += 1
            _METRICS["errors_4xx"] += 1
            _METRICS["rate_limited_total"] += 1
        return JSONResponse(
            status_code=429,
            content={"success": False, "error": "Rate limit exceeded", "request_id": req_id},
            headers={
                "Retry-After": "60",
                "X-Request-ID": req_id,
                "X-Content-Type-Options": "nosniff",
            },
        )

    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    response.headers["X-Request-ID"] = req_id
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    with _METRICS_LOCK:
        _METRICS["requests_total"] += 1
        _METRICS["total_latency_ms"] += elapsed_ms
        if 400 <= response.status_code < 500:
            _METRICS["errors_4xx"] += 1
        elif response.status_code >= 500:
            _METRICS["errors_5xx"] += 1
    return response


ENGINE = PureMLEngine(BUNDLE_PATH)
_STATE_LOCK = threading.Lock()
_START_TIME = time.time()
_INSTANCE_ID = uuid.uuid4().hex[:8]
_VALID_TIERS = {"FULL", "REDUCED", "MINIMAL"}


def _read_process_rss_mb() -> Optional[float]:
    try:
        if os.path.exists("/proc/self/status"):
            with open("/proc/self/status", "r", encoding="utf-8", errors="ignore") as f:
                for ln in f:
                    if ln.startswith("VmRSS:"):
                        kb = float(ln.split()[1])
                        return round(kb / 1024.0, 2)
    except Exception:
        pass
    try:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round((rss / (1024.0 * 1024.0)) if sys.platform == "darwin" else (rss / 1024.0), 2)
    except Exception:
        return None

with open(PHASE2_PATH, "r", encoding="utf-8") as _pf:
    PHASE2_DATA: Dict[str, Any] = json.load(_pf)

SESSION_ALERTS: List[Dict[str, Any]] = [
    {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 120)),
        "event_type": "INTRUSION_ALERT",
        "source": "baseline_seed",
        "node_id": "edge-gw-01",
        "threat": {"label": "DDoS", "category": "DDoS", "severity": "Critical", "confidence": 0.9989},
        "performance": {"inference_latency_us": 1876.0, "model": "LightGBM"},
    },
    {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60)),
        "event_type": "INTRUSION_ALERT",
        "source": "baseline_seed",
        "node_id": "edge-gw-03",
        "threat": {"label": "Mirai", "category": "Mirai", "severity": "Critical", "confidence": 0.9892},
        "performance": {"inference_latency_us": 132.1, "model": "CompactMLP"},
    },
    {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 20)),
        "event_type": "INTRUSION_ALERT",
        "source": "baseline_seed",
        "node_id": "edge-gw-02",
        "threat": {"label": "Brute Force", "category": "Brute Force", "severity": "High", "confidence": 0.9971},
        "performance": {"inference_latency_us": 78.6, "model": "LogReg"},
    },
]


def _sanitize_filename(name: str | None) -> str:
    base = os.path.basename((name or "upload.csv").replace("\\", "/"))
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    if not clean:
        return "upload.csv"
    return clean[:80]


def _validate_features(req: Dict[str, Any]) -> Any:
    if not isinstance(req, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object.")
    raw = req.get("features", req)
    if not isinstance(raw, (dict, list, tuple)):
        raise HTTPException(status_code=400, detail="'features' must be a JSON object mapping feature names to numbers, or a numeric list.")
    return raw


def _parse_cpu_pct(val: Any) -> float | None:
    if val is None:
        return None
    if isinstance(val, bool):
        raise HTTPException(status_code=400, detail="'cpu_pct' must be a finite number between 0 and 100.")
    try:
        num = float(val)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="'cpu_pct' must be a finite number between 0 and 100.") from None
    if not math.isfinite(num):
        raise HTTPException(status_code=400, detail="'cpu_pct' must be a finite number between 0 and 100.")
    return max(0.0, min(100.0, num))


def _append_alert(label: str, severity: str, confidence: float, latency_us: float, model_used: str, node_id: str = "vercel-edge-01"):
    entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "event_type": "INTRUSION_ALERT" if severity != "Normal" else "FLOW_VERIFIED",
        "source": "live_inference",
        "node_id": node_id,
        "threat": {"label": label, "category": label, "severity": severity, "confidence": round(confidence, 4)},
        "performance": {"inference_latency_us": round(latency_us, 2), "model": model_used},
    }
    with _STATE_LOCK:
        SESSION_ALERTS.insert(0, entry)
        if len(SESSION_ALERTS) > 100:
            del SESSION_ALERTS[100:]


@app.get("/health", tags=["System"])
def health_check():
    with _STATE_LOCK:
        tier = ENGINE.fr5.current_tier
        alert_cnt = len(SESSION_ALERTS)
    return {
        "status": "HEALTHY",
        "service": "Fog-IDS Edge Defense Microservice",
        "mode": "Real ML Edge Runtime (Verified Pure-Python Weights)",
        "version": app.version,
        "bundle_version": ENGINE.version,
        "instance_id": _INSTANCE_ID,
        "timestamp": time.time(),
        "ml_models_loaded": len(ENGINE.models),
        "available_models_count": len(ENGINE.catalog),
        "loaded_keys": sorted(ENGINE.models.keys()),
        "active_fr5_tier": tier,
        "session_alerts_count": alert_cnt,
    }


@app.get("/api/v1/models", tags=["Model Management"])
def list_models():
    return {
        "success": True,
        "models": ENGINE.catalog,
        "supported_features": ENGINE.features,
        "categories_8": ENGINE.categories_8,
        "supported_tasks": ["binary", "8class", "34class"],
        "total_models": len(ENGINE.catalog),
        "live_pure_python_models": sorted(ENGINE.models.keys()),
    }


@app.get("/api/v1/presets", tags=["Inference"])
def get_presets():
    """Returns exact CICIoT2023-calibrated 46-feature attack presets."""
    return {
        "success": True,
        "features_count": len(ENGINE.features),
        "presets": ENGINE.presets,
    }


@app.get("/api/v1/sample-csv", tags=["Batch Analytics"])
def get_sample_csv():
    """Serves the 200-flow real CICIoT2023 capture for one-click CSV Forensics demo."""
    if not os.path.exists(SAMPLE_CSV_PATH):
        raise HTTPException(status_code=404, detail="Sample CSV not bundled.")
    return FileResponse(SAMPLE_CSV_PATH, media_type="text/csv", filename="cic_iot2023_sample_200.csv")


@app.get("/api/v1/sample-flows", tags=["Inference"])
def get_sample_flows(limit: int = Query(200, ge=1, le=200)):
    """Returns real CICIoT2023 46-feature capture rows with ground-truth labels for live stream replay."""
    if not os.path.exists(SAMPLE_CSV_PATH):
        raise HTTPException(status_code=404, detail="Sample CSV not bundled.")
    rows = []
    with open(SAMPLE_CSV_PATH, "r", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            if idx >= limit:
                break
            feat = {}
            for col in ENGINE.features:
                raw_v = row.get(col, 0.0)
                try:
                    num = float(raw_v)
                    feat[col] = num if math.isfinite(num) else 0.0
                except (TypeError, ValueError):
                    feat[col] = 0.0
            rows.append({
                "index": idx + 1,
                "session_id": str(row.get("session_id", f"flow-{idx + 1}")),
                "ground_truth_8": str(row.get("label_8", "")),
                "features": feat,
            })
    return {"success": True, "source": "api/models_lite/sample_test.csv", "count": len(rows), "flows": rows}


@app.get("/api/v1/system/live", tags=["System"])
def get_live_system_telemetry():
    """Live Vercel serverless runtime telemetry (real process/API/drift counters; never fabricates host NIC/socket access)."""
    with _STATE_LOCK:
        tier = ENGINE.fr5.current_tier
        alert_cnt = len(SESSION_ALERTS)
    with _METRICS_LOCK:
        snap = dict(_METRICS)
    avg_ms = snap["total_latency_ms"] / max(1, snap["requests_total"])
    drift = _DRIFT.snapshot()
    return {
        "success": True,
        "mode": "serverless_runtime",
        "instance_id": _INSTANCE_ID,
        "region": os.getenv("VERCEL_REGION") or "local-serverless",
        "python_version": platform.python_version(),
        "ml_models_loaded": len(ENGINE.models),
        "active_fr5_tier": tier,
        "session_alerts_count": alert_cnt,
        "uptime_s": round(time.time() - _START_TIME, 1),
        "process_rss_mb": _read_process_rss_mb(),
        "cpu_time_s": round(time.process_time(), 3),
        "requests_total": snap["requests_total"],
        "predictions_total": snap["predictions_total"],
        "attacks_detected_total": snap["attacks_detected_total"],
        "blocked_by_firewall_total": snap["blocked_by_firewall_total"],
        "avg_latency_ms": round(avg_ms, 2),
        "drift_status": drift["status"],
        "drift_psi": drift["psi_drift_score"],
        "p50_latency_us": drift["p50_latency_us"],
        "p95_latency_us": drift["p95_latency_us"],
        "cpu_pct": None,
        "ram_pct": None,
        "raw_packet_sniffing": False,
        "note": "Vercel serverless containers expose no host NIC/socket access. Runtime counters, RSS, CPU time, ML predictions, and drift metrics above are live. Run 'START_DEMO.bat' locally for psutil host NIC/sockets.",
    }


@app.get("/api/v1/system/live-flows", tags=["System"])
def get_live_socket_flows(limit: int = Query(12, ge=1, le=30)):
    """Honest serverless boundary for live OS sockets (run locally via START_DEMO.bat for psutil sockets)."""
    return {
        "success": True,
        "available": False,
        "mode": "serverless_runtime",
        "count": 0,
        "flows": [],
        "caveat": "Vercel serverless containers have no host NIC/socket access. Run START_DEMO.bat (localhost:8000) to inspect live OS sockets via psutil.",
    }


@app.get("/api/v1/firewall/rules", tags=["Firewall"])
def list_firewall_rules():
    """Returns active software ACL rules enforced on serverless inference endpoints."""
    with _FW_LOCK:
        rules = [dict(r) for r in _FW_RULES]
    return {"success": True, "mode": "edge_software_acl", "count": len(rules), "rules": rules}


@app.post("/api/v1/firewall/rules", tags=["Firewall"])
def add_firewall_rule(req: Dict[str, Any], request: Request):
    """Adds a validated software ACL rule enforced immediately on /predict and /predict/adaptive."""
    global _FW_SEQ
    _require_optional_key(request)
    if not isinstance(req, dict) or not req.get("ip"):
        raise HTTPException(status_code=400, detail="Request must include 'ip'.")
    cidr = _validate_cidr(str(req["ip"]))
    action = str(req.get("action", "IPTABLES_DROP")).upper()
    if action not in _VALID_FW_ACTIONS:
        raise HTTPException(status_code=400, detail=f"Unknown action '{action}'. Valid: {sorted(_VALID_FW_ACTIONS)}")
    with _FW_LOCK:
        rule_id = f"FW-{_FW_SEQ}"
        _FW_SEQ += 1
        rule = {
            "id": rule_id,
            "ip": cidr,
            "vector": str(req.get("vector", "DDoS"))[:48],
            "sev": str(req.get("sev", "High"))[:16],
            "action": action,
            "node": str(req.get("node", "Console Rule"))[:40],
            "time": time.strftime("%H:%M:%S", time.gmtime()),
        }
        _FW_RULES.insert(0, rule)
    return {"success": True, "rule": rule}


@app.delete("/api/v1/firewall/rules/{rule_id}", tags=["Firewall"])
def delete_firewall_rule(rule_id: str, request: Request):
    """Removes a software ACL rule by ID."""
    _require_optional_key(request)
    with _FW_LOCK:
        before = len(_FW_RULES)
        _FW_RULES[:] = [r for r in _FW_RULES if r.get("id") != rule_id]
        if len(_FW_RULES) == before:
            raise HTTPException(status_code=404, detail=f"Rule '{rule_id}' not found.")
    return {"success": True, "deleted": rule_id, "remaining": len(_FW_RULES)}


@app.post("/api/v1/firewall/rules/reset", tags=["Firewall"])
def reset_firewall_rules(request: Request):
    """Restores baseline software ACL policy templates."""
    _require_optional_key(request)
    with _FW_LOCK:
        _FW_RULES[:] = [dict(r) for r in _DEFAULT_FW_RULES]
    return {"success": True, "count": len(_FW_RULES), "rules": [dict(r) for r in _FW_RULES]}


@app.get("/api/v1/metrics/prometheus", tags=["Observability"], response_class=PlainTextResponse)
def get_prometheus_metrics():
    """Exports standard Prometheus 0.0.4 scrape metrics."""
    with _METRICS_LOCK:
        snap = dict(_METRICS)
    with _STATE_LOCK:
        tier = ENGINE.fr5.current_tier
    text = format_prometheus_metrics(
        metrics_snap=snap,
        active_tier=tier,
        models_loaded=len(ENGINE.models),
        uptime_s=time.time() - _START_TIME,
        drift_snap=_DRIFT.snapshot(),
        fleet_snap=_FLEET.snapshot(),
    )
    return PlainTextResponse(text, media_type="text/plain; version=0.0.4")


@app.get("/api/v1/ops/drift", tags=["Observability"])
def get_drift_status():
    """Returns rolling-window latency percentiles, confidence calibration, entropy, and PSI drift status."""
    return {"success": True, **_DRIFT.snapshot()}


@app.get("/api/v1/fleet/status", tags=["Fleet"])
def get_fleet_status():
    """Returns current 4-node Smart City fog gateway fleet state."""
    return _FLEET.snapshot()


@app.post("/api/v1/fleet/tick", tags=["Fleet"])
def tick_fleet(req: Optional[Dict[str, Any]] = None):
    """Dispatches 4 real CICIoT2023 flows across the 4-node fleet with independent FR5 + live ML + ACL."""
    scenario = str((req or {}).get("scenario", "mixed"))
    if scenario not in ("mixed", "ddos_surge", "recovery_hold", "nominal"):
        raise HTTPException(status_code=400, detail="Invalid scenario. Choose: mixed, ddos_surge, recovery_hold, nominal.")
    samples = _load_sample_flows_cached()
    if not samples:
        raise HTTPException(status_code=404, detail="Sample CSV not bundled.")

    def _pred(feat: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        r = ENGINE.predict_dict(feat, model_name=model_name, task="8class", include_explanation=False)
        _record_prediction(r["category"])
        return r

    return _FLEET.tick(
        sample_flows=samples,
        predict_fn=_pred,
        acl_fn=_match_firewall_rule,
        scenario=scenario,
        on_event=_DRIFT.record,
    )


@app.post("/api/v1/fleet/reset", tags=["Fleet"])
def reset_fleet(request: Request):
    """Resets fleet counters and re-primes FR5 node states."""
    _require_optional_key(request)
    _FLEET.reset()
    return _FLEET.snapshot()


@app.post("/api/v1/benchmark/stress", tags=["Observability"])
def run_stress_benchmark(req: Optional[Dict[str, Any]] = None):
    """Executes a real timed burst against stratified CICIoT2023 test flows."""
    model_name = str((req or {}).get("model_name", "CompactMLP"))
    n_flows = max(5, min(100, int((req or {}).get("flows", 40))))
    samples = _load_sample_flows_cached()
    if not samples:
        raise HTTPException(status_code=404, detail="Sample CSV not bundled.")

    lats: List[float] = []
    matched = 0
    t_wall0 = time.perf_counter()
    for i in range(n_flows):
        row = samples[i % len(samples)]
        r = ENGINE.predict_dict(row["features"], model_name=model_name, task="8class", include_explanation=False)
        lats.append(float(r["latency_us"]))
        _record_prediction(r["category"])
        _DRIFT.record(r["category"], float(r["confidence"]), float(r["latency_us"]))
        if str(r["category"]).lower() == str(row["ground_truth_8"]).lower():
            matched += 1
    wall_ms = (time.perf_counter() - t_wall0) * 1000.0
    sl = sorted(lats)
    p50 = sl[int((len(sl) - 1) * 0.50)]
    p95 = sl[int((len(sl) - 1) * 0.95)]
    return {
        "success": True,
        "model_used": model_name,
        "flows_executed": n_flows,
        "ground_truth_matched": matched,
        "accuracy_pct": round(100.0 * matched / n_flows, 2),
        "wall_time_ms": round(wall_ms, 2),
        "throughput_flows_per_sec": round(n_flows / max(0.001, wall_ms / 1000.0), 1),
        "mean_latency_us": round(sum(sl) / n_flows, 1),
        "p50_latency_us": round(p50, 1),
        "p95_latency_us": round(p95, 1),
    }


@app.get("/api/v1/metrics", tags=["System"])
def get_metrics():
    """Returns live thread-safe operational API metrics."""
    with _METRICS_LOCK:
        snap = dict(_METRICS)
    with _STATE_LOCK:
        tier = ENGINE.fr5.current_tier
    avg_ms = snap["total_latency_ms"] / max(1, snap["requests_total"])
    return {
        "success": True,
        "service": "fog-ids-vercel",
        "version": app.version,
        "uptime_s": round(time.time() - _START_TIME, 1),
        "rate_limit_rpm": _rate_limit_rpm(),
        "requests_total": snap["requests_total"],
        "errors_4xx": snap["errors_4xx"],
        "errors_5xx": snap["errors_5xx"],
        "rate_limited_total": snap["rate_limited_total"],
        "predictions_total": snap["predictions_total"],
        "attacks_detected_total": snap["attacks_detected_total"],
        "blocked_by_firewall_total": snap["blocked_by_firewall_total"],
        "avg_latency_ms": round(avg_ms, 2),
        "active_fr5_tier": tier,
        "models_loaded": len(ENGINE.models),
    }


@app.post("/api/v1/predict", tags=["Inference"])
def predict_single_flow(req: Dict[str, Any]):
    raw_feat = _validate_features(req)
    model_name = str(req.get("model_name", "LightGBM"))
    task = str(req.get("task", "8class"))
    include_xai = bool(req.get("include_explanation", False))

    res = ENGINE.predict_dict(raw_feat, model_name=model_name, task=task, include_explanation=include_xai)
    _record_prediction(res["category"])
    _DRIFT.record(res["category"], float(res["confidence"]), float(res["latency_us"]))
    fw_action, matched_rule_id = _match_firewall_rule(req.get("src_ip"), res["category"])
    res["firewall_action"] = fw_action
    res["matched_rule_id"] = matched_rule_id
    _append_alert(res["category"], res["threat_severity"], res["confidence"], res["latency_us"], res["model_used"])
    return res


@app.post("/api/v1/predict/adaptive", tags=["Inference"])
def predict_adaptive_flow(req: Dict[str, Any]):
    raw_feat = _validate_features(req)
    task = str(req.get("task", "8class"))
    include_xai = bool(req.get("include_explanation", False))
    cpu_parsed = _parse_cpu_pct(req.get("cpu_pct", None))
    force_step = bool(req.get("force_step", True))
    prev_tier_raw = req.get("prev_tier", None)
    prev_tier = str(prev_tier_raw).upper() if prev_tier_raw is not None else None
    if prev_tier is not None and prev_tier not in _VALID_TIERS:
        raise HTTPException(status_code=400, detail=f"Invalid prev_tier '{prev_tier}'. Valid: {sorted(_VALID_TIERS)}")

    if cpu_parsed is None:
        vec, _ = ENGINE.normalize_features(raw_feat)
        rate = vec[ENGINE.feat_index["Rate"]] if "Rate" in ENGINE.feat_index else 100.0
        if rate > 50000.0:
            cpu_obs = 82.0
        elif rate > 10000.0:
            cpu_obs = 58.0
        else:
            cpu_obs = 24.0
    else:
        cpu_obs = cpu_parsed

    with _STATE_LOCK:
        if prev_tier is not None:
            ENGINE.fr5.current_tier = prev_tier
        tier, model_selected, dwell_locked = ENGINE.fr5.evaluate(cpu_obs, force_step=force_step)

    res = ENGINE.predict_dict(raw_feat, model_name=model_selected, task=task, include_explanation=include_xai)
    _record_prediction(res["category"])
    _DRIFT.record(res["category"], float(res["confidence"]), float(res["latency_us"]))
    fw_action, matched_rule_id = _match_firewall_rule(req.get("src_ip"), res["category"])
    _append_alert(res["category"], res["threat_severity"], res["confidence"], res["latency_us"], f"{tier}:{model_selected}")

    return {
        "success": True,
        "prediction": res["prediction"],
        "category": res["category"],
        "confidence": res["confidence"],
        "probabilities": res["probabilities"],
        "active_tier": tier,
        "model_selected": model_selected,
        "threat_severity": res["threat_severity"],
        "firewall_action": fw_action,
        "matched_rule_id": matched_rule_id,
        "latency_us": res["latency_us"],
        "system_cpu_observed_pct": round(cpu_obs, 1),
        "hysteresis_buffer_pct": ENGINE.fr5.hysteresis,
        "dwell_seconds": ENGINE.fr5.dwell_s,
        "dwell_locked": dwell_locked,
        "feature_attributions": res["feature_attributions"],
    }


@app.post("/api/v1/fr5/sweep", tags=["Inference"])
def run_fr5_atomic_sweep(req: Optional[Dict[str, Any]] = None):
    """Runs an atomic FR5 hysteresis sweep on one instance with real ML inference per step."""
    from pure_ml_engine import FR5HysteresisState

    body = req or {}
    seq_raw = body.get("cpu_sequence", [20, 60, 90, 72, 35])
    if not isinstance(seq_raw, list) or not (2 <= len(seq_raw) <= 12):
        raise HTTPException(status_code=400, detail="'cpu_sequence' must be a list of 2 to 12 numbers.")
    cpu_seq = [_parse_cpu_pct(v) for v in seq_raw]
    raw_feat = body.get("features") or ENGINE.presets.get("DDoS-SYN_Flood", {}).get("features") or {"Rate": 1000.0}
    task = str(body.get("task", "8class"))

    ctrl = FR5HysteresisState()
    steps = []
    prev_tier = None
    for idx, cpu_val in enumerate(cpu_seq):
        tier, model_sel, _ = ctrl.evaluate(cpu_val, force_step=True)
        res = ENGINE.predict_dict(raw_feat, model_name=model_sel, task=task, include_explanation=False)
        _record_prediction(res["category"])
        _DRIFT.record(res["category"], float(res["confidence"]), float(res["latency_us"]))
        if idx == 0:
            behavior = "Initial state"
        elif tier == prev_tier:
            behavior = "HOLD — prevented flapping" if (68.0 <= cpu_val <= 74.9 and tier == "MINIMAL") or (40.1 <= cpu_val <= 44.9 and tier == "REDUCED") else "HOLD (5% deadband)"
        elif cpu_val > cpu_seq[idx - 1]:
            behavior = "Escalate up"
        else:
            behavior = "Recover down"
        prev_tier = tier
        steps.append({
            "step": idx + 1,
            "cpu_pct": cpu_val,
            "active_tier": tier,
            "model_selected": model_sel,
            "prediction": res["category"],
            "confidence": res["confidence"],
            "latency_us": res["latency_us"],
            "behavior": behavior,
        })
    return {
        "success": True,
        "instance_id": _INSTANCE_ID,
        "hysteresis_buffer_pct": ctrl.hysteresis,
        "dwell_seconds": ctrl.dwell_s,
        "steps": steps,
    }


@app.post("/api/v1/predict/batch", tags=["Inference"])
def predict_batch_flows(req: Dict[str, Any]):
    if not isinstance(req, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object.")
    flows = req.get("flows", req.get("rows", []))
    if not isinstance(flows, list) or not flows:
        raise HTTPException(status_code=400, detail="Request must include non-empty 'flows' list.")
    if len(flows) > MAX_BATCH_FLOWS:
        raise HTTPException(status_code=400, detail=f"Batch limit is {MAX_BATCH_FLOWS} flows per serverless request.")
    if not all(isinstance(row, (dict, list, tuple)) for row in flows):
        raise HTTPException(status_code=400, detail="Every item in 'flows' must be a dict or numeric list.")
    model_name = str(req.get("model_name", "CompactMLP"))
    task = str(req.get("task", "8class"))
    return ENGINE.predict_batch(flows, model_name=model_name, task=task)


@app.post("/api/v1/analyze/file", tags=["Batch Analytics"])
async def analyze_csv_file(
    file: UploadFile = File(...),
    model_name: str = Query("CompactMLP"),
    task: str = Query("8class"),
    max_rows: int = Query(1000, ge=1, le=5000),
):
    safe_name = _sanitize_filename(file.filename)
    raw_bytes = await file.read(MAX_CSV_BYTES + 1)
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV exceeds maximum upload size of 5 MB.")
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

    text = raw_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="Uploaded CSV has no header row.")

    norm_cols = {c.lower().replace(" ", "").replace("_", ""): c for c in reader.fieldnames if c}
    col_hits = [f for f in ENGINE.features if f.lower().replace(" ", "").replace("_", "") in norm_cols]
    if len(col_hits) < 10:
        raise HTTPException(
            status_code=400,
            detail=f"CSV must contain CICIoT2023 feature columns (matched only {len(col_hits)} of 46).",
        )

    rows = []
    for i, row in enumerate(reader):
        if i >= max_rows:
            break
        rows.append(row)
    if not rows:
        raise HTTPException(status_code=400, detail="Uploaded CSV contains 0 data rows.")

    t0 = time.perf_counter()
    batch_res = ENGINE.predict_batch(rows, model_name=model_name, task=task)
    elapsed_s = max(0.0005, time.perf_counter() - t0)

    counts = Counter(p["category"] for p in batch_res["predictions"])
    n_tot = len(batch_res["predictions"])
    for p in batch_res["predictions"]:
        _record_prediction(p["category"])
    sample_lat_us = float(batch_res.get("per_flow_latency_us", 0.0))
    for p in batch_res["predictions"][:50]:
        _DRIFT.record(p["category"], float(p.get("confidence", 0.0)), sample_lat_us)
    breakdown = {}
    for lab, cnt in counts.most_common():
        sev, _ = THREAT_LEVELS.get(lab, ("High", "orange"))
        breakdown[lab] = {
            "count": int(cnt),
            "share_pct": round(100.0 * cnt / n_tot, 2),
            "severity": sev,
        }
    benign_pct = breakdown.get("Benign", breakdown.get("BenignTraffic", {})).get("share_pct", 0.0)
    runtime_note = None
    resolved_key = ENGINE.resolve_model_key(model_name, task)
    if resolved_key != f"{model_name}:{task}":
        runtime_note = f"Served via verified {resolved_key} on pure-Python serverless runtime."
    return {
        "success": True,
        "filename": safe_name,
        "total_records_processed": n_tot,
        "processing_time_s": round(elapsed_s, 3),
        "throughput_flows_per_sec": round(n_tot / elapsed_s, 1),
        "model_used": batch_res["model_used"],
        "task": batch_res["task"],
        "runtime_note": runtime_note,
        "threat_distribution": breakdown,
        "benign_percentage": benign_pct,
        "attack_percentage": round(100.0 - benign_pct, 2),
    }


@app.get("/api/v1/alerts", tags=["SIEM"])
def get_recent_alerts(limit: int = Query(50, ge=1, le=200)):
    with _STATE_LOCK:
        total_cnt = len(SESSION_ALERTS)
        snap = list(SESSION_ALERTS[:limit])
    return {
        "success": True,
        "count": len(snap),
        "total_count": total_cnt,
        "alerts": snap,
    }


@app.get("/api/v1/phase2/summary", tags=["Phase-2"])
def get_phase2_summary():
    return PHASE2_DATA


@app.get("/api/v1/audit/snapshot", tags=["System"])
def get_audit_snapshot(alert_limit: int = Query(30, ge=1, le=100)):
    """Returns a single-instance consistent snapshot for the Threat & Policy Audit Report."""
    with _STATE_LOCK:
        tier = ENGINE.fr5.current_tier
        total_alerts = len(SESSION_ALERTS)
        alerts_snap = list(SESSION_ALERTS[:alert_limit])
    with _METRICS_LOCK:
        msnap = dict(_METRICS)
    with _FW_LOCK:
        rules_snap = [dict(r) for r in _FW_RULES]
    avg_ms = msnap["total_latency_ms"] / max(1, msnap["requests_total"])
    return {
        "success": True,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "health": {
            "status": "HEALTHY",
            "mode": "Real ML Edge Runtime (Verified Pure-Python Weights)",
            "version": app.version,
            "bundle_version": ENGINE.version,
            "instance_id": _INSTANCE_ID,
            "ml_models_loaded": len(ENGINE.models),
            "available_models_count": len(ENGINE.catalog),
            "active_fr5_tier": tier,
        },
        "metrics": {
            "uptime_s": round(time.time() - _START_TIME, 1),
            "requests_total": msnap["requests_total"],
            "errors_4xx": msnap["errors_4xx"],
            "errors_5xx": msnap["errors_5xx"],
            "predictions_total": msnap["predictions_total"],
            "attacks_detected_total": msnap["attacks_detected_total"],
            "blocked_by_firewall_total": msnap["blocked_by_firewall_total"],
            "avg_latency_ms": round(avg_ms, 2),
        },
        "drift": _DRIFT.snapshot(),
        "fleet": _FLEET.snapshot(),
        "rules": {"count": len(rules_snap), "rules": rules_snap},
        "alerts": {"count": len(alerts_snap), "total_count": total_alerts, "alerts": alerts_snap},
        "phase2": PHASE2_DATA,
    }


@app.post("/api/v1/phase2/predict-policy", tags=["Phase-2"])
def predict_with_soc_policy(req: Dict[str, Any]):
    raw_feat = _validate_features(req)
    policies = PHASE2_DATA.get("policies", {}).get("profiles", {})
    profile = str(req.get("policy_profile", "balanced_default"))
    if profile not in policies:
        raise HTTPException(status_code=400, detail=f"Unknown policy_profile '{profile}'. Valid: {list(policies.keys())}")
    tau = float(policies[profile]["attack_threshold"])
    res = ENGINE.predict_dict(
        raw_feat,
        model_name=str(req.get("model_name", "LightGBM")),
        task=str(req.get("task", "8class")),
        include_explanation=False,
    )
    probs = res["probabilities"]
    benign_prob = float(probs.get("Benign", 0.0))
    attack_prob = 1.0 - benign_prob
    if attack_prob >= tau:
        non_benign = {k: v for k, v in probs.items() if k != "Benign"}
        pred = max(non_benign, key=non_benign.get) if non_benign else res["prediction"]
    else:
        pred = "Benign"
    return {
        "success": True,
        "policy_profile": profile,
        "attack_threshold_tau": tau,
        "attack_probability": round(attack_prob, 4),
        "prediction": pred,
        "latency_us": res["latency_us"],
        "model_used": res["model_used"],
    }


@app.post("/api/v1/phase2/simulate-cloud-vs-fog", tags=["Phase-2"])
def simulate_cloud_vs_fog_measured(req: Dict[str, Any]):
    """Returns directly measured Phase-2 hardware-simulation benchmarks for the chosen profile."""
    if not isinstance(req, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object.")
    profile_name = str(req.get("profile_name", "Fog-Pi4-Sim-256MB"))
    model_mode = str(req.get("model_mode", "CompactMLP-INT8"))
    rows = PHASE2_DATA.get("tables", {}).get("hardware_simulation", [])
    fog = next((r for r in rows if r.get("profile") == profile_name and r.get("model_mode") == model_mode), None)
    cloud = next((r for r in rows if r.get("profile") == "Cloud-Baseline-WAN"), None)
    if fog is None:
        valid = sorted({(r.get("profile"), r.get("model_mode")) for r in rows})
        raise HTTPException(status_code=400, detail=f"Unknown combination ({profile_name}, {model_mode}). Valid examples: {valid[:6]}")
    fog_mean = float(fog.get("mean_latency_ms") or fog.get("latency_mean_ms") or fog.get("latency_p50_ms") or 1.0)
    cld_mean = float(cloud.get("mean_latency_ms") or cloud.get("latency_mean_ms") or cloud.get("latency_p50_ms") or 1.0) if cloud else fog_mean
    fog_p50 = float(fog.get("latency_p50_ms") or fog_mean)
    cld_p50 = float(cloud.get("latency_p50_ms") or cld_mean) if cloud else fog_p50
    fog_e = float(fog.get("energy_j_per_1k_flows") or 1.0)
    cld_e = float(cloud.get("energy_j_per_1k_flows") or 1.0) if cloud else fog_e
    # Also execute one real-time live inference call on the active serverless runtime
    live_model = "LogReg" if "LogReg" in model_mode else ("CompactMLP" if "MLP" in model_mode else "LightGBM")
    sample_feat = ENGINE.presets.get("DDoS-SYN_Flood", {}).get("features") or {"Rate": 1000.0}
    live_res = ENGINE.predict_dict(sample_feat, model_name=live_model, task="8class", include_explanation=False)
    return {
        "success": True,
        "execution_mode": "measured_phase2_benchmark",
        "fog": fog,
        "cloud_baseline": cloud,
        "speedup_vs_cloud": round(cld_mean / max(1e-6, fog_mean), 2),
        "p50_speedup_vs_cloud": round(cld_p50 / max(1e-6, fog_p50), 2),
        "energy_reduction_vs_cloud": round(cld_e / max(1e-6, fog_e), 2),
        "live_probe": {
            "model_used": live_res["model_used"],
            "prediction": live_res["category"],
            "latency_us": live_res["latency_us"],
            "instance_id": _INSTANCE_ID,
        },
    }


handler = app
application = app
