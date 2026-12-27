"""
api.py
======
Production FastAPI Microservice for Fog-IDS.
Provides high-performance REST APIs for edge nodes, IoT gateways, and SOC dashboards.
"""

from __future__ import annotations
import ipaddress
import os
import re
import math
import time
import uuid
import threading
import io
import socket
from collections import deque
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple, Union
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, UploadFile, File, Query, Request
from fastapi.middleware.cors import CORSMiddleware
import sys
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from src.schema import FEATURES, CATEGORIES_8, LABELS_34, FINE_TO_CATEGORY
from src.model_registry import ModelRegistry
from src.infer import FogInferenceEngine, THREAT_LEVELS
from src.tier_switcher import DynamicTierSwitcher
from src.explain import explain_prediction
from src.security_logger import SecurityEventLogger

_ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
_API_SUBDIR = os.path.join(_ROOT_DIR, "api")
if _API_SUBDIR not in sys.path:
    sys.path.insert(0, _API_SUBDIR)
from ops_runtime import (  # noqa: E402
    DriftMonitor,
    FleetState,
    format_prometheus_metrics,
    verify_optional_api_key,
)

app = FastAPI(
    title="Fog-IDS Production API",
    description="High-Throughput Lightweight Intrusion Detection API for Fog Nodes & Smart Cities",
    version="2.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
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

_START_TIME = time.time()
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
_DEFAULT_FW_RULES = [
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
        sp = os.path.join(_ROOT_DIR, "datasets", "sample_test.csv")
        if not os.path.exists(sp):
            return []
        df = pd.read_csv(sp, nrows=200)
        for idx, row in df.iterrows():
            _SAMPLE_FLOWS_CACHE.append({
                "index": int(idx) + 1,
                "ground_truth_8": str(row.get("label_8", "")),
                "features": {f: float(row[f]) if pd.notna(row.get(f)) else 0.0 for f in FEATURES},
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
        net = ipaddress.ip_network(str(raw_ip).strip(), strict=False)
        return str(net)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid IP or CIDR '{raw_ip}'.") from e
_VALID_MODELS = {"LightGBM", "CompactMLP", "LogReg", "RandomForest"}
_VALID_TASKS = {"binary", "8class", "34class"}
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


def _validate_model_task(model_name: str, task: str) -> None:
    if model_name not in _VALID_MODELS:
        raise HTTPException(status_code=400, detail=f"Unknown model_name '{model_name}'. Valid: {sorted(_VALID_MODELS)}")
    if task not in _VALID_TASKS:
        raise HTTPException(status_code=400, detail=f"Unknown task '{task}'. Valid: {sorted(_VALID_TASKS)}")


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


_TIER_LOCK = threading.Lock()
MAX_CSV_BYTES = 5 * 1024 * 1024


def _safe_filename(name: Optional[str]) -> str:
    base = os.path.basename((name or "upload.csv").replace("\\", "/"))
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return clean[:80] if clean else "upload.csv"

# Global Services
registry = ModelRegistry()
inference_engine = FogInferenceEngine()
tier_switcher = DynamicTierSwitcher(simulate_resources=False)
security_logger = SecurityEventLogger()

# Public directory path
PUBLIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
if os.path.exists(PUBLIC_DIR):
    app.mount("/static", StaticFiles(directory=PUBLIC_DIR), name="static")

@app.get("/", tags=["UI"])
def serve_ui():
    """Serves the main production Edge Defense Center UI."""
    index_path = os.path.join(PUBLIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {
        "status": "ONLINE",
        "service": "Fog-IDS Production API",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/style.css", include_in_schema=False)
def serve_css():
    css_path = os.path.join(PUBLIC_DIR, "style.css")
    if os.path.exists(css_path):
        return FileResponse(css_path, media_type="text/css")
    raise HTTPException(status_code=404, detail="CSS not found")

@app.get("/app.js", include_in_schema=False)
def serve_js():
    js_path = os.path.join(PUBLIC_DIR, "app.js")
    if os.path.exists(js_path):
        return FileResponse(js_path, media_type="application/javascript")
    raise HTTPException(status_code=404, detail="JS not found")

@app.get("/favicon.svg", include_in_schema=False)
def serve_favicon_svg():
    p = os.path.join(PUBLIC_DIR, "favicon.svg")
    if os.path.isfile(p):
        return FileResponse(p, media_type="image/svg+xml")
    raise HTTPException(status_code=404, detail="Favicon not found")

@app.get("/favicon.ico", include_in_schema=False)
def serve_favicon_ico():
    p = os.path.join(PUBLIC_DIR, "favicon.ico")
    if os.path.isfile(p):
        return FileResponse(p, media_type="image/x-icon")
    raise HTTPException(status_code=404, detail="Favicon not found")

@app.get("/assets/{file_path:path}", include_in_schema=False)
def serve_assets(file_path: str):
    if "\x00" in file_path:
        raise HTTPException(status_code=400, detail="Invalid asset path")
    candidates = [
        os.path.join(PUBLIC_DIR, "assets"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"),
    ]
    for base in candidates:
        base_real = os.path.realpath(base)
        target_real = os.path.realpath(os.path.join(base_real, file_path))
        if target_real.startswith(base_real + os.sep) and os.path.isfile(target_real):
            return FileResponse(target_real)
    raise HTTPException(status_code=404, detail="Asset not found")


# Preload default models
try:
    cache_path = os.path.join(os.path.dirname(__file__), "results", "_cache", "benchmark_results_raw.pkl")
    if os.path.exists(cache_path):
        tier_switcher.load_cached_models(cache_path, task="8class")
except Exception as e:
    print(f"[Warning] Could not preload tier switcher models: {e}")


# -----------------------------------------------------------------------------
# Pydantic Schemas
# -----------------------------------------------------------------------------
class FlowFeatures(BaseModel):
    features: Union[Dict[str, float], List[float]] = Field(
        ...,
        description="Dictionary mapping 46 CICIoT2023 feature names to their numeric values."
    )
    model_name: Optional[str] = Field("LightGBM", description="Model: LightGBM, CompactMLP, LogReg, RandomForest")
    task: Optional[str] = Field("8class", description="Task scope: binary, 8class, 34class")
    include_explanation: Optional[bool] = Field(False, description="Include local feature attributions")
    src_ip: Optional[str] = Field(None, description="Optional source IP to check against active software ACL rules")

    model_config = {
        "json_schema_extra": {
            "example": {
                "features": {
                    "flow_duration": 0.05, "Header_Length": 65535, "Protocol Type": 6, "Duration": 0.05,
                    "Rate": 980.0, "Srate": 980.0, "Drate": 0.01, "fin_flag_number": 0, "syn_flag_number": 1,
                    "rst_flag_number": 0, "psh_flag_number": 0, "ack_flag_number": 1, "ece_flag_number": 0,
                    "cwr_flag_number": 0, "ack_count": 12, "syn_count": 18, "fin_count": 0, "urg_count": 0,
                    "rst_count": 0, "HTTP": 0, "HTTPS": 0, "DNS": 0, "Telnet": 0, "SMTP": 0, "SSH": 0,
                    "IRC": 0, "TCP": 1, "UDP": 0, "DHCP": 0, "ARP": 0, "ICMP": 0, "IPv": 1, "LLC": 0,
                    "Tot sum": 1200, "Min": 60, "Max": 1500, "AVG": 800, "Std": 400, "Tot size": 90,
                    "IAT": 1.2, "Number": 18, "Magnitue": 35, "Radius": 10, "Covariance": 25,
                    "Variance": 0.8, "Weight": 1.5
                },
                "model_name": "LightGBM",
                "task": "8class",
                "include_explanation": True
            }
        }
    }


class BatchFlowFeatures(BaseModel):
    flows: List[Dict[str, float]]
    model_name: Optional[str] = "LightGBM"
    task: Optional[str] = "8class"


class AdaptiveFlowRequest(BaseModel):
    features: Union[Dict[str, float], List[float]]
    task: Optional[str] = "8class"
    cpu_pct: Optional[float] = Field(None, description="Optional simulated CPU percentage for live FR5 hysteresis testing")
    force_step: Optional[bool] = Field(True, description="Bypass dwell lock for deliberate API tier-step tests")
    prev_tier: Optional[str] = Field(None, description="Optional previous FR5 tier (FULL/REDUCED/MINIMAL) for deterministic stateless calls")
    include_explanation: Optional[bool] = Field(False, description="Include local feature attributions")
    src_ip: Optional[str] = Field(None, description="Optional source IP to check against active software ACL rules")


class FR5SweepRequest(BaseModel):
    cpu_sequence: List[float] = Field(default=[20, 60, 90, 72, 35], description="2 to 12 CPU load percentages")
    features: Optional[Union[Dict[str, float], List[float]]] = None
    task: Optional[str] = "8class"


class FirewallRuleRequest(BaseModel):
    ip: str = Field(..., description="IPv4/IPv6 address or CIDR block")
    vector: str = Field("DDoS", description="Threat category or attack vector label")
    sev: str = Field("High", description="Critical, High, Medium, Low, or Normal")
    action: str = Field("IPTABLES_DROP", description="IPTABLES_DROP, PORT_ISOLATE, WAF_BLOCK, RATE_LIMIT_10, ALERT_LOG, ALLOW_FLOW")
    node: str = Field("Console Rule", description="Rule origin label")


# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------
@app.get("/health", tags=["System"])
def health_check():
    """Returns microservice health, memory usage, and active models."""
    try:
        import psutil
        cpu_usage = psutil.cpu_percent()
        ram_usage = psutil.virtual_memory().percent
    except Exception:
        cpu_usage = 0.0
        ram_usage = 0.0
    return {
        "status": "HEALTHY",
        "service": "Fog-IDS Edge Defense Microservice",
        "version": app.version,
        "timestamp": time.time(),
        "cpu_usage_pct": cpu_usage,
        "ram_usage_pct": ram_usage,
        "available_models_count": len(registry.list_available_models())
    }


@app.get("/api/v1/models", tags=["Model Management"])
def list_models():
    """Lists all exported models, metrics, and artifact checksums."""
    return {
        "models": registry.list_available_models(),
        "supported_features": FEATURES,
        "categories_8": CATEGORIES_8,
        "labels_34": LABELS_34
    }


@app.get("/api/v1/presets", tags=["Inference"])
def get_calibrated_presets():
    """Returns exact CICIoT2023-calibrated 46-feature attack presets for UI parity."""
    from src.infer import get_preset_attack_samples
    raw = get_preset_attack_samples()
    key_map = [
        ("DDoS-SYN_Flood", "DDoS-SYN_Flood", "DDoS", "Critical", "Firewall Auto-Drop"),
        ("Mirai-greip_flood", "Mirai-greip_flood", "Mirai", "Critical", "Isolate Edge Port"),
        ("DictionaryBruteForce", "DictionaryBruteForce", "Brute Force", "High", "Ban Source IP"),
        ("SqlInjection", "SqlInjection", "Web-Based", "High", "WAF Rule Trigger"),
        ("Recon-PortScan", "Recon-PortScan", "Recon", "Medium", "Monitor & Log"),
        ("BenignTraffic", "BenignTraffic", "Benign", "Normal", "Forward Packet"),
    ]
    presets = {}
    for prefix, key, cat, sev, action in key_map:
        matched = next((v for k, v in raw.items() if prefix in k), None)
        if matched is not None:
            presets[key] = {
                "name": key,
                "category": cat,
                "severity": sev,
                "action": action,
                "features": {f: round(float(matched.get(f, 0.0)), 6) for f in FEATURES},
            }
    return {"success": True, "features_count": len(FEATURES), "presets": presets}


_NET_LOCK = threading.Lock()
_LAST_NET_SAMPLE = {"ts": 0.0, "pkts": 0, "bytes": 0}


@app.get("/api/v1/sample-csv", tags=["Batch Analytics"])
def get_sample_csv():
    """Serves the 200-flow real CICIoT2023 sample CSV for live Batch Forensics."""
    sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets", "sample_test.csv")
    if not os.path.exists(sample_path):
        raise HTTPException(status_code=404, detail="Sample CSV not found")
    return FileResponse(sample_path, media_type="text/csv", filename="cic_iot2023_sample_200.csv")


@app.get("/api/v1/sample-flows", tags=["Inference"])
def get_sample_flows(limit: int = Query(200, ge=1, le=200)):
    """Returns real CICIoT2023 46-feature capture rows with ground-truth labels for live stream replay."""
    sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets", "sample_test.csv")
    if not os.path.exists(sample_path):
        raise HTTPException(status_code=404, detail="Sample CSV not found")
    df = pd.read_csv(sample_path, nrows=limit)
    rows = []
    for idx, row in df.iterrows():
        rows.append({
            "index": int(idx) + 1,
            "session_id": str(row.get("session_id", f"flow-{idx + 1}")),
            "ground_truth_8": str(row.get("label_8", "")),
            "features": {f: float(row[f]) if pd.notna(row.get(f)) else 0.0 for f in FEATURES},
        })
    return {"success": True, "source": "datasets/sample_test.csv", "count": len(rows), "flows": rows}


@app.get("/api/v1/system/live", tags=["System"])
def get_live_system_telemetry():
    """Returns real host OS CPU, RAM, NIC packet/byte rates, and live inet sockets via psutil."""
    import psutil
    import socket

    now = time.monotonic()
    cpu_pct = round(float(psutil.cpu_percent(interval=None)), 1)
    vm = psutil.virtual_memory()
    io = psutil.net_io_counters()
    tot_pkts = int(io.packets_sent + io.packets_recv)
    tot_bytes = int(io.bytes_sent + io.bytes_recv)
    with _NET_LOCK:
        dt = now - _LAST_NET_SAMPLE["ts"]
        if _LAST_NET_SAMPLE["ts"] > 0 and dt > 0.05:
            pkts_per_s = round((tot_pkts - _LAST_NET_SAMPLE["pkts"]) / dt, 1)
            kb_per_s = round(((tot_bytes - _LAST_NET_SAMPLE["bytes"]) / 1024.0) / dt, 1)
        else:
            pkts_per_s = 0.0
            kb_per_s = 0.0
        _LAST_NET_SAMPLE.update({"ts": now, "pkts": tot_pkts, "bytes": tot_bytes})

    nics = []
    for name, c in psutil.net_io_counters(pernic=True).items():
        if c.packets_sent + c.packets_recv > 0:
            nics.append({
                "name": name,
                "packets_sent": int(c.packets_sent),
                "packets_recv": int(c.packets_recv),
                "mb_sent": round(c.bytes_sent / (1024.0 * 1024.0), 2),
                "mb_recv": round(c.bytes_recv / (1024.0 * 1024.0), 2),
            })

    total_conns = 0
    established = 0
    listening = 0
    sample_conns = []
    try:
        conns = psutil.net_connections(kind="inet")
        total_conns = len(conns)
        for c in conns:
            if c.status == "ESTABLISHED":
                established += 1
            elif c.status == "LISTEN":
                listening += 1
        for c in conns:
            if c.status == "ESTABLISHED" and c.raddr and len(sample_conns) < 8:
                proto = "TCP" if c.type == socket.SOCK_STREAM else "UDP"
                laddr = f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else "-"
                raddr = f"{c.raddr.ip}:{c.raddr.port}" if c.raddr else "-"
                sample_conns.append({"proto": proto, "local": laddr, "remote": raddr, "status": c.status})
    except Exception:
        pass

    return {
        "success": True,
        "mode": "real_host_telemetry",
        "cpu_pct": cpu_pct,
        "ram_pct": round(float(vm.percent), 1),
        "ram_used_gb": round((vm.total - vm.available) / (1024.0 ** 3), 2),
        "ram_total_gb": round(vm.total / (1024.0 ** 3), 2),
        "net_io": {
            "packets_sent": int(io.packets_sent),
            "packets_recv": int(io.packets_recv),
            "packets_per_sec": max(0.0, pkts_per_s),
            "kb_per_sec": max(0.0, kb_per_s),
            "active_nics": nics,
        },
        "connections": {
            "total": total_conns,
            "established": established,
            "listen": listening,
            "sample": sample_conns,
        },
        "raw_packet_sniffing": False,
        "raw_packet_note": "Install Npcap + scapy for wire-level L2 TCP-flag extraction; flow classification replays real CICIoT2023 records.",
    }


@app.get("/api/v1/system/live-flows", tags=["System"])
def get_live_socket_flows(limit: int = Query(12, ge=1, le=30)):
    """Inspects live OS TCP/UDP sockets via psutil (no Npcap needed), approximates 46-D features, and runs real ML + ACL checks."""
    import psutil

    now = time.monotonic()
    io = psutil.net_io_counters()
    tot_pkts = int(io.packets_sent + io.packets_recv)
    tot_bytes = int(io.bytes_sent + io.bytes_recv)
    with _NET_LOCK:
        dt = now - _LAST_NET_SAMPLE["ts"]
        if _LAST_NET_SAMPLE["ts"] > 0 and dt > 0.05:
            pkts_per_s = max(0.0, (tot_pkts - _LAST_NET_SAMPLE["pkts"]) / dt)
            bytes_per_s = max(0.0, (tot_bytes - _LAST_NET_SAMPLE["bytes"]) / dt)
        else:
            pkts_per_s = 0.0
            bytes_per_s = 0.0
        _LAST_NET_SAMPLE.update({"ts": now, "pkts": tot_pkts, "bytes": tot_bytes})

    avg_pkt_sz = round(bytes_per_s / pkts_per_s, 1) if pkts_per_s > 0.1 else 0.0
    flows_out = []
    try:
        conns = [c for c in psutil.net_connections(kind="inet") if c.raddr and c.status in ("ESTABLISHED", "SYN_SENT", "SYN_RECV", "TIME_WAIT")]
    except Exception:
        conns = []

    for c in conns[:limit]:
        proto_is_tcp = c.type == socket.SOCK_STREAM
        rport = int(c.raddr.port) if c.raddr else 0
        rip = str(c.raddr.ip) if c.raddr else ""
        lip = str(c.laddr.ip) if c.laddr else ""
        lport = int(c.laddr.port) if c.laddr else 0
        feat = {f: 0.0 for f in FEATURES}
        feat.update({
            "Protocol Type": 6.0 if proto_is_tcp else 17.0,
            "TCP": 1.0 if proto_is_tcp else 0.0,
            "UDP": 0.0 if proto_is_tcp else 1.0,
            "IPv": 1.0,
            "HTTP": 1.0 if rport in (80, 8080, 8000) or lport in (80, 8080, 8000) else 0.0,
            "HTTPS": 1.0 if rport == 443 or lport == 443 else 0.0,
            "DNS": 1.0 if rport == 53 or lport == 53 else 0.0,
            "SSH": 1.0 if rport == 22 or lport == 22 else 0.0,
            "Rate": round(pkts_per_s / max(1, len(conns)), 3),
            "Srate": round(pkts_per_s / max(1, len(conns)), 3),
            "Tot size": avg_pkt_sz,
            "AVG": avg_pkt_sz,
            "syn_flag_number": 1.0 if c.status in ("SYN_SENT", "SYN_RECV") else 0.0,
            "ack_flag_number": 1.0 if c.status == "ESTABLISHED" else 0.0,
        })
        pred = inference_engine.predict_sample(feat, model_name="LightGBM", task="8class")
        fw_act, matched_id = _match_firewall_rule(rip, pred["category"])
        flows_out.append({
            "proto": "TCP" if proto_is_tcp else "UDP",
            "local": f"{lip}:{lport}",
            "remote": f"{rip}:{rport}",
            "remote_ip": rip,
            "status": c.status,
            "source": "live_os_socket",
            "prediction": pred["category"],
            "confidence": round(float(pred["confidence"]), 4),
            "severity": pred["severity"],
            "latency_us": round(float(pred["latency_us"]), 1),
            "firewall_action": fw_act,
            "matched_rule_id": matched_id,
        })

    return {
        "success": True,
        "available": True,
        "mode": "live_os_socket_psutil",
        "estimated_features": True,
        "host_packets_per_sec": round(pkts_per_s, 1),
        "host_avg_pkt_bytes": avg_pkt_sz,
        "count": len(flows_out),
        "flows": flows_out,
        "caveat": "Built from live psutil OS socket metadata + NIC counter deltas (no Npcap). Wire-level TCP flags and IAT require Npcap + scapy.",
    }


@app.get("/api/v1/firewall/rules", tags=["Firewall"])
def list_firewall_rules():
    """Returns active software ACL rules enforced across inference endpoints."""
    with _FW_LOCK:
        rules = [dict(r) for r in _FW_RULES]
    return {"success": True, "mode": "edge_software_acl", "count": len(rules), "rules": rules}


@app.post("/api/v1/firewall/rules", tags=["Firewall"])
def add_firewall_rule(req: FirewallRuleRequest, request: Request):
    """Adds a validated software ACL rule enforced immediately on /predict and /predict/adaptive."""
    global _FW_SEQ
    _require_optional_key(request)
    cidr = _validate_cidr(req.ip)
    action = str(req.action).upper()
    if action not in _VALID_FW_ACTIONS:
        raise HTTPException(status_code=400, detail=f"Unknown action '{action}'. Valid: {sorted(_VALID_FW_ACTIONS)}")
    with _FW_LOCK:
        rule_id = f"FW-{_FW_SEQ}"
        _FW_SEQ += 1
        rule = {
            "id": rule_id,
            "ip": cidr,
            "vector": str(req.vector or "DDoS")[:48],
            "sev": str(req.sev or "High")[:16],
            "action": action,
            "node": str(req.node or "Console Rule")[:40],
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
    text = format_prometheus_metrics(
        metrics_snap=snap,
        active_tier=tier_switcher.current_tier,
        models_loaded=len(registry.list_available_models()),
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
        raise HTTPException(status_code=404, detail="sample_test.csv not available.")

    def _pred(feat: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        r = inference_engine.predict_sample(feat, model_name=model_name, task="8class")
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
    _validate_model_task(model_name, "8class")
    n_flows = max(5, min(100, int((req or {}).get("flows", 40))))
    samples = _load_sample_flows_cached()
    if not samples:
        raise HTTPException(status_code=404, detail="sample_test.csv not available.")

    lats: List[float] = []
    matched = 0
    t_wall0 = time.perf_counter()
    for i in range(n_flows):
        row = samples[i % len(samples)]
        r = inference_engine.predict_sample(row["features"], model_name=model_name, task="8class")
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
    avg_ms = snap["total_latency_ms"] / max(1, snap["requests_total"])
    return {
        "success": True,
        "service": "fog-ids-local",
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
        "active_fr5_tier": tier_switcher.current_tier,
        "models_loaded": len(registry.list_available_models()),
    }


@app.post("/api/v1/predict", tags=["Inference"])
def predict_single_flow(req: FlowFeatures):
    """Classifies a single incoming network flow vector."""
    try:
        _validate_model_task(req.model_name, req.task)
        feat_dict = req.features
        if isinstance(req.features, (list, tuple)):
            feat_dict = {f: float(req.features[i]) if i < len(req.features) else 0.0 for i, f in enumerate(FEATURES)}
        res = inference_engine.predict_sample(feat_dict, model_name=req.model_name, task=req.task)
        _record_prediction(res["category"])
        _DRIFT.record(res["category"], float(res["confidence"]), float(res["latency_us"]))
        fw_action, matched_rule_id = _match_firewall_rule(req.src_ip, res["category"])

        explanation = None
        if req.include_explanation:
            bundle = registry.load_model(req.model_name, req.task)
            vec = np.array([feat_dict.get(f, 0.0) for f in FEATURES], dtype=np.float64)
            explanation = explain_prediction(bundle["estimator"], bundle["scaler"], bundle["label_encoder"], vec, pred_label=res["category"])
            
        try:
            security_logger.log_threat_event(
                prediction=res["prediction"],
                category=res["category"],
                severity=res["severity"],
                confidence=float(res["confidence"]),
                latency_us=float(res["latency_us"]),
                model_used=req.model_name,
                node_id="edge-node-01",
                features_summary={k: float(feat_dict.get(k, 0.0)) for k in list(feat_dict.keys())[:10]}
            )
        except Exception:
            pass

        return {
            "success": True,
            "prediction": res["prediction"],
            "category": res["category"],
            "confidence": round(res["confidence"], 4),
            "threat_severity": res["severity"],
            "firewall_action": fw_action,
            "matched_rule_id": matched_rule_id,
            "probabilities": {k: round(v, 4) for k, v in res["probabilities"].items()},
            "latency_us": round(res["latency_us"], 2),
            "model_used": req.model_name,
            "task": req.task,
            "feature_attributions": explanation
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/api/v1/predict/adaptive", tags=["Inference"])
def predict_adaptive_flow(req: AdaptiveFlowRequest):
    """Classifies input using Dynamic Resource-Aware Tier Switcher (FR5)."""
    try:
        feat_dict = req.features
        if isinstance(req.features, (list, tuple)):
            feat_dict = {f: float(req.features[i]) if i < len(req.features) else 0.0 for i, f in enumerate(FEATURES)}
        vec = np.array([feat_dict.get(f, 0.0) for f in FEATURES], dtype=np.float64).reshape(1, -1)
        with _TIER_LOCK:
            if req.prev_tier is not None:
                pt = str(req.prev_tier).upper()
                if pt not in ("FULL", "REDUCED", "MINIMAL"):
                    raise HTTPException(status_code=400, detail=f"Invalid prev_tier '{pt}'. Valid: ['FULL', 'MINIMAL', 'REDUCED']")
                tier_switcher.current_tier = pt
            if req.cpu_pct is not None:
                if not math.isfinite(float(req.cpu_pct)):
                    raise HTTPException(status_code=400, detail="'cpu_pct' must be a finite number between 0 and 100.")
                prev_sim = tier_switcher.monitor.simulate
                prev_cpu = tier_switcher.monitor.simulated_cpu
                prev_ts = tier_switcher.last_switch_time
                tier_switcher.monitor.simulate = True
                tier_switcher.monitor.simulated_cpu = max(0.0, min(100.0, float(req.cpu_pct)))
                if req.force_step:
                    tier_switcher.last_switch_time = prev_ts - tier_switcher.dwell_time - 0.1
                try:
                    res = tier_switcher.predict(vec, task=req.task)
                finally:
                    tier_switcher.monitor.simulate = prev_sim
                    tier_switcher.monitor.simulated_cpu = prev_cpu
            else:
                res = tier_switcher.predict(vec, task=req.task)
        pred_label = str(res["prediction"][0])
        severity, _ = THREAT_LEVELS.get(pred_label, ("High", "orange"))
        _record_prediction(pred_label)
        fw_action, matched_rule_id = _match_firewall_rule(req.src_ip, pred_label)
        conf = 1.0
        probs_map = None
        if res.get("probabilities") is not None:
            row_p = np.asarray(res["probabilities"])[0]
            conf = float(np.max(row_p))
            try:
                b = registry.load_model(res["model_name"], req.task)
                probs_map = {str(c): round(float(p), 4) for c, p in zip(b["label_encoder"].classes_, row_p)}
            except Exception:
                probs_map = None
        _DRIFT.record(pred_label, conf, float(res["latency_us"]))

        explanation = None
        if req.include_explanation:
            try:
                b = registry.load_model(res["model_name"], req.task)
                explanation = explain_prediction(
                    b["estimator"], b["scaler"], b["label_encoder"], vec.reshape(-1), pred_label=pred_label
                )
            except Exception:
                explanation = None
        
        try:
            security_logger.log_threat_event(
                prediction=pred_label,
                category=pred_label,
                severity=severity,
                confidence=conf,
                latency_us=float(res["latency_us"]),
                model_used=f"{res['tier']}:{res['model_name']}",
                node_id="edge-node-01",
                features_summary={k: float(feat_dict.get(k, 0.0)) for k in list(feat_dict.keys())[:10]}
            )
        except Exception:
            pass

        return {
            "success": True,
            "prediction": pred_label,
            "category": pred_label,
            "confidence": round(conf, 4),
            "probabilities": probs_map,
            "active_tier": res["tier"],
            "model_selected": res["model_name"],
            "threat_severity": severity,
            "firewall_action": fw_action,
            "matched_rule_id": matched_rule_id,
            "latency_us": round(res["latency_us"], 2),
            "system_cpu_observed_pct": res["cpu_load_observed"],
            "system_ram_observed_pct": res["ram_load_observed"],
            "hysteresis_buffer_pct": tier_switcher.hysteresis,
            "dwell_seconds": tier_switcher.dwell_time,
            "feature_attributions": explanation,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/api/v1/fr5/sweep", tags=["Inference"])
def run_fr5_atomic_sweep(req: Optional[FR5SweepRequest] = None):
    """Runs an atomic FR5 hysteresis sweep with real local ML inference at each step."""
    body = req or FR5SweepRequest()
    if not (2 <= len(body.cpu_sequence) <= 12):
        raise HTTPException(status_code=400, detail="'cpu_sequence' must contain 2 to 12 values.")
    cpu_seq = [max(0.0, min(100.0, float(v))) for v in body.cpu_sequence]
    from src.infer import get_preset_attack_samples
    default_feat = next((v for k, v in get_preset_attack_samples().items() if "DDoS-SYN_Flood" in k), None) or {f: 0.0 for f in FEATURES}
    raw_feat = body.features if body.features is not None else default_feat
    if isinstance(raw_feat, (list, tuple)):
        feat_dict = {f: float(raw_feat[i]) if i < len(raw_feat) else 0.0 for i, f in enumerate(FEATURES)}
    else:
        feat_dict = dict(raw_feat)
    tier_map = {"FULL": "LightGBM", "REDUCED": "CompactMLP", "MINIMAL": "LogReg"}
    cur = "FULL"
    steps = []
    for idx, cpu_val in enumerate(cpu_seq):
        prev = cur
        if cur == "FULL":
            if cpu_val >= 75.0:
                cur = "MINIMAL"
            elif cpu_val >= 45.0:
                cur = "REDUCED"
        elif cur == "REDUCED":
            if cpu_val >= 75.0:
                cur = "MINIMAL"
            elif cpu_val <= 40.0:
                cur = "FULL"
        elif cur == "MINIMAL":
            if cpu_val <= 40.0:
                cur = "FULL"
            elif cpu_val <= 70.0:
                cur = "REDUCED"
        model_sel = tier_map[cur]
        res = inference_engine.predict_sample(feat_dict, model_name=model_sel, task=body.task or "8class")
        _record_prediction(res["category"])
        _DRIFT.record(res["category"], float(res["confidence"]), float(res["latency_us"]))
        if idx == 0:
            behavior = "Initial state"
        elif cur == prev:
            behavior = "HOLD — prevented flapping" if (68.0 <= cpu_val <= 74.9 and cur == "MINIMAL") or (40.1 <= cpu_val <= 44.9 and cur == "REDUCED") else "HOLD (5% deadband)"
        elif cpu_val > cpu_seq[idx - 1]:
            behavior = "Escalate up"
        else:
            behavior = "Recover down"
        steps.append({
            "step": idx + 1,
            "cpu_pct": cpu_val,
            "active_tier": cur,
            "model_selected": model_sel,
            "prediction": res["category"],
            "confidence": round(float(res["confidence"]), 4),
            "latency_us": round(float(res["latency_us"]), 2),
            "behavior": behavior,
        })
    return {
        "success": True,
        "hysteresis_buffer_pct": tier_switcher.hysteresis,
        "dwell_seconds": tier_switcher.dwell_time,
        "steps": steps,
    }


@app.post("/api/v1/predict/batch", tags=["Inference"])
def predict_batch_flows(req: BatchFlowFeatures):
    """High-throughput vectorized batch prediction for edge gateways."""
    try:
        _validate_model_task(req.model_name, req.task)
        if not req.flows:
            raise HTTPException(status_code=400, detail="Request must include non-empty 'flows' list.")
        if len(req.flows) > 5000:
            raise HTTPException(status_code=400, detail="Batch limit is 5000 flows per request.")
        t0 = time.perf_counter()
        bundle = registry.load_model(req.model_name, req.task)
        estimator = bundle["estimator"]
        scaler = bundle["scaler"]
        le = bundle["label_encoder"]

        X_raw = np.array([[f.get(feat, 0.0) for feat in FEATURES] for f in req.flows], dtype=np.float64)
        from src.schema import sanitize_feature_matrix
        X_clean, _ = sanitize_feature_matrix(X_raw)
        X_scaled = scaler.transform(X_clean)

        preds_idx = estimator.predict(X_scaled)
        preds_labels = le.inverse_transform(preds_idx)
        elapsed_s = time.perf_counter() - t0

        results = []
        for idx, lab in enumerate(preds_labels):
            cat = FINE_TO_CATEGORY.get(lab, lab) if req.task == "34class" else lab
            sev, _ = THREAT_LEVELS.get(str(cat), ("High", "orange"))
            results.append({
                "flow_index": idx,
                "prediction": str(lab),
                "category": str(cat),
                "severity": sev
            })

        return {
            "success": True,
            "total_flows": len(req.flows),
            "total_time_ms": round(elapsed_s * 1000, 2),
            "per_flow_latency_us": round((elapsed_s / max(1, len(req.flows))) * 1e6, 2),
            "model_used": req.model_name,
            "predictions": results
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/api/v1/analyze/file", tags=["Batch Analytics"])
async def analyze_csv_file(
    file: UploadFile = File(...),
    model_name: str = Query("LightGBM"),
    task: str = Query("8class"),
    max_rows: int = Query(50000, ge=1, le=200000)
):
    """Uploads a network flow CSV, analyzes all flows, and returns an executive security summary."""
    try:
        contents = await file.read(MAX_CSV_BYTES + 1)
        if len(contents) > MAX_CSV_BYTES:
            raise HTTPException(status_code=413, detail="CSV exceeds maximum upload size of 5 MB.")
        if not contents:
            raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
        try:
            df = pd.read_csv(io.BytesIO(contents), nrows=max_rows)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, ValueError) as e:
            raise HTTPException(status_code=400, detail=f"Malformed CSV file: {e}") from e
        if len(df) == 0:
            raise HTTPException(status_code=400, detail="Uploaded CSV contains 0 data rows.")
        
        # Ensure column matching
        colmap = {c: c for c in df.columns}
        for feat in FEATURES:
            for c in df.columns:
                if c.lower().replace(" ", "").replace("_", "") == feat.lower().replace(" ", "").replace("_", ""):
                    colmap[c] = feat
        df = df.rename(columns=colmap)
        
        missing = [f for f in FEATURES if f not in df.columns]
        if missing:
            raise HTTPException(status_code=400, detail=f"Uploaded CSV is missing required features: {missing[:5]}...")

        bundle = registry.load_model(model_name, task)
        estimator = bundle["estimator"]
        scaler = bundle["scaler"]
        le = bundle["label_encoder"]

        try:
            X_raw = df[FEATURES].values.astype(np.float64)
        except (TypeError, ValueError) as e:
            raise HTTPException(status_code=400, detail=f"CSV feature columns must be numeric: {e}") from e
        from src.schema import sanitize_feature_matrix
        X_clean, _ = sanitize_feature_matrix(X_raw)
        X_scaled = scaler.transform(X_clean)

        t0 = time.perf_counter()
        pred_indices = estimator.predict(X_scaled)
        pred_labels = le.inverse_transform(pred_indices)
        elapsed_s = time.perf_counter() - t0

        df["predicted_label"] = pred_labels
        summary_counts = df["predicted_label"].value_counts().to_dict()
        for lab, cnt in summary_counts.items():
            with _METRICS_LOCK:
                _METRICS["predictions_total"] += int(cnt)
                if str(lab) not in ("Benign", "BenignTraffic", "0"):
                    _METRICS["attacks_detected_total"] += int(cnt)
        per_us = (elapsed_s / max(1, len(df))) * 1e6
        for lab in list(pred_labels[:50]):
            _DRIFT.record(str(lab), 1.0, per_us)
        threat_breakdown = {}
        for lab, cnt in summary_counts.items():
            cat = FINE_TO_CATEGORY.get(lab, lab) if task == "34class" else lab
            sev, _ = THREAT_LEVELS.get(str(cat), ("High", "orange"))
            threat_breakdown[lab] = {
                "count": int(cnt),
                "share_pct": round(100.0 * cnt / len(df), 2),
                "severity": sev
            }

        return {
            "filename": _safe_filename(file.filename),
            "total_records_processed": len(df),
            "processing_time_s": round(elapsed_s, 3),
            "throughput_flows_per_sec": round(len(df) / max(0.001, elapsed_s), 1),
            "model_used": model_name,
            "task": task,
            "threat_distribution": threat_breakdown,
            "benign_percentage": threat_breakdown.get("BenignTraffic", threat_breakdown.get("Benign", {})).get("share_pct", 0.0),
            "attack_percentage": 100.0 - threat_breakdown.get("BenignTraffic", threat_breakdown.get("Benign", {})).get("share_pct", 0.0)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

@app.get("/api/v1/alerts", tags=["SIEM"])
def get_recent_alerts(limit: int = Query(50, ge=1, le=500)):
    """Returns recent structured SIEM alerts from logs/alerts.jsonl (newest first)."""
    records = security_logger.get_recent_alerts(limit=limit)
    total_cnt = len(records)
    try:
        if os.path.exists(security_logger.log_file):
            with open(security_logger.log_file, "r", encoding="utf-8", errors="ignore") as f:
                total_cnt = sum(1 for ln in f if ln.strip())
    except Exception:
        pass
    return {
        "success": True,
        "count": len(records),
        "total_count": total_cnt,
        "alerts": list(reversed(records)),
    }


# -----------------------------------------------------------------------------
# Phase-2 Endpoints (Hardware Simulation, Compression & Policies)
# -----------------------------------------------------------------------------
class Phase2SimRequest(BaseModel):
    profile_name: str = Field("Fog-Pi4-Sim-256MB", description="Hardware profile from HARDWARE_PROFILES")
    model_mode: str = Field("CompactMLP-INT8", description="LightGBM, CompactMLP, CompactMLP-INT8, LogReg-INT8, FR5-Adaptive")
    n_flows: int = Field(100, ge=10, le=1000)


class Phase2PolicyPredictRequest(BaseModel):
    features: Union[Dict[str, float], List[float]]
    policy_profile: str = Field("balanced_default", description="zero_miss_edge, balanced_default, or low_fpr_soc")
    model_name: str = Field("LightGBM")
    task: str = Field("8class")


def _load_phase2_policies() -> Dict[str, Any]:
    policy_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "phase2", "firewall_policy.json")
    if os.path.exists(policy_path):
        import json
        with open(policy_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "version": "2.0.0-default",
        "benign_label": "Benign",
        "profiles": {
            "zero_miss_edge": {"attack_threshold": 0.25},
            "balanced_default": {"attack_threshold": 0.50},
            "low_fpr_soc": {"attack_threshold": 0.75},
        },
    }


@app.get("/api/v1/phase2/summary", tags=["Phase-2"])
def get_phase2_summary():
    """Returns empirical Phase-2 results tables and exported compressed artifact manifest."""
    import json
    root = os.path.dirname(os.path.abspath(__file__))
    res_dir = os.path.join(root, "results")
    files = {
        "feature_ablation": "phase2_unsw_feature_ablation.csv",
        "ciciot_feature_ranking": "phase2_ciciot_feature_ranking.csv",
        "quantization_pruning": "phase2_quantization_pruning.csv",
        "federated_comparison": "phase2_federated_comparison.csv",
        "threshold_policy": "phase2_threshold_policy.csv",
        "hardware_simulation": "phase2_hardware_simulation.csv",
        "dp_federated_tradeoff": "phase2_dp_fed_tradeoff.csv",
        "adversarial_robustness": "phase2_adversarial_robustness.csv",
        "hw_cost_features": "phase2_hw_cost_features.csv",
        "multiseed_stats": "phase2_multiseed_stats.csv",
        "soak_endurance": "phase2_soak_endurance.csv",
    }
    tables = {}
    for key, fname in files.items():
        fpath = os.path.join(res_dir, fname)
        if os.path.exists(fpath):
            tables[key] = pd.read_csv(fpath).fillna("").to_dict(orient="records")
        else:
            tables[key] = []
    tinyml_export = None
    manifest_path = os.path.join(root, "models", "phase2", "manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as mf:
            art = json.load(mf).get("artifacts", {}).get("ciciot_mlp_int8.h")
            if art:
                tinyml_export = {
                    "file_bytes": art.get("size_bytes"),
                    "layer_dims": art.get("layer_dims"),
                    "sha256": art.get("sha256"),
                    "format": art.get("format"),
                }
    if tinyml_export is None:
        lite_sum = os.path.join(root, "api", "models_lite", "phase2_summary.json")
        if os.path.exists(lite_sum):
            with open(lite_sum, "r", encoding="utf-8") as lf:
                tinyml_export = json.load(lf).get("tinyml_export")
    return {
        "success": True,
        "policies": _load_phase2_policies(),
        "tables": tables,
        "tinyml_export": tinyml_export,
    }


@app.get("/api/v1/audit/snapshot", tags=["System"])
def get_audit_snapshot(alert_limit: int = Query(30, ge=1, le=100)):
    """Returns a single-instance consistent snapshot for the Threat & Policy Audit Report."""
    with _METRICS_LOCK:
        msnap = dict(_METRICS)
    with _FW_LOCK:
        rules_snap = [dict(r) for r in _FW_RULES]
    alerts_rec = security_logger.get_recent_alerts(limit=alert_limit)
    total_alerts = len(alerts_rec)
    try:
        if os.path.exists(security_logger.log_file):
            with open(security_logger.log_file, "r", encoding="utf-8", errors="ignore") as f:
                total_alerts = sum(1 for ln in f if ln.strip())
    except Exception:
        pass
    avg_ms = msnap["total_latency_ms"] / max(1, msnap["requests_total"])
    p2 = get_phase2_summary()
    return {
        "success": True,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "health": {
            "status": "HEALTHY",
            "mode": "Full Native Local Runtime (12 joblib models)",
            "version": app.version,
            "instance_id": "local-host",
            "available_models_count": len(registry.list_available_models()),
            "active_fr5_tier": tier_switcher.current_tier,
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
        "alerts": {"count": len(alerts_rec), "total_count": total_alerts, "alerts": list(reversed(alerts_rec))},
        "phase2": p2,
    }


@app.post("/api/v1/phase2/simulate-cloud-vs-fog", tags=["Phase-2"])
def simulate_cloud_vs_fog(req: Phase2SimRequest):
    """Runs live CPU/RAM-constrained fog hardware simulation paired against WAN Cloud baseline."""
    from src.hardware_sim import HARDWARE_PROFILES, run_isolated_simulation

    valid_models = {"LightGBM", "CompactMLP", "CompactMLP-INT8", "LogReg", "LogReg-INT8", "RandomForest", "FR5-Adaptive"}
    if req.profile_name not in HARDWARE_PROFILES:
        raise HTTPException(status_code=400, detail=f"Unknown profile '{req.profile_name}'. Valid: {list(HARDWARE_PROFILES.keys())}")
    if req.model_mode not in valid_models:
        raise HTTPException(status_code=400, detail=f"Unknown model_mode '{req.model_mode}'. Valid: {sorted(valid_models)}")

    fog_res = run_isolated_simulation(
        req.profile_name, req.model_mode, n_flows=req.n_flows, isolate_subprocess=False
    )
    cloud_res = run_isolated_simulation(
        "Cloud-Baseline-WAN", "LightGBM", n_flows=req.n_flows, isolate_subprocess=False
    )
    return {
        "success": True,
        "execution_mode": "live_hardware_simulation",
        "fog": fog_res,
        "cloud_baseline": cloud_res,
        "speedup_vs_cloud": round(cloud_res["mean_latency_ms"] / max(1e-6, fog_res["mean_latency_ms"]), 2),
        "p50_speedup_vs_cloud": round(cloud_res["latency_p50_ms"] / max(1e-6, fog_res["latency_p50_ms"]), 2),
        "energy_reduction_vs_cloud": round(cloud_res["energy_mj_per_flow"] / max(1e-6, fog_res["energy_mj_per_flow"]), 2),
    }


@app.post("/api/v1/phase2/predict-policy", tags=["Phase-2"])
def predict_with_soc_policy(req: Phase2PolicyPredictRequest):
    """Applies tuned Phase-2 SOC operating thresholds (Zero-Miss, Balanced, Low-FPR)."""
    from src.threshold_tuner import predict_with_attack_threshold

    pol = _load_phase2_policies()
    profiles = pol.get("profiles", {})
    if req.policy_profile not in profiles:
        raise HTTPException(status_code=400, detail=f"Unknown policy_profile '{req.policy_profile}'. Valid: {list(profiles.keys())}")

    feat_dict = req.features
    if isinstance(req.features, (list, tuple)):
        feat_dict = {f: float(req.features[i]) if i < len(req.features) else 0.0 for i, f in enumerate(FEATURES)}

    _validate_model_task(req.model_name, req.task)
    tau = float(profiles[req.policy_profile]["attack_threshold"])
    bundle = registry.load_model(req.model_name, req.task)
    vec = np.array([[feat_dict.get(f, 0.0) for f in FEATURES]], dtype=np.float64)
    from src.schema import sanitize_feature_matrix
    vec_clean, _ = sanitize_feature_matrix(vec, context="api/predict-policy")
    Xs = bundle["scaler"].transform(vec_clean)

    t0 = time.perf_counter()
    probs = bundle["estimator"].predict_proba(Xs)
    classes = [str(c) for c in bundle["label_encoder"].classes_]
    benign_lab = "Benign" if "Benign" in classes else str(bundle["label_encoder"].classes_[0])
    benign_idx = classes.index(benign_lab)
    attack_prob = float(1.0 - probs[0][benign_idx])
    pred = str(predict_with_attack_threshold(probs, classes, benign_label=benign_lab, attack_threshold=tau)[0])
    lat_us = (time.perf_counter() - t0) * 1e6

    return {
        "success": True,
        "policy_profile": req.policy_profile,
        "attack_threshold_tau": tau,
        "attack_probability": round(attack_prob, 4),
        "prediction": pred,
        "latency_us": round(lat_us, 2),
        "model_used": req.model_name,
    }
