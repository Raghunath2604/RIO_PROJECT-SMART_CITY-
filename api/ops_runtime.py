"""
api/ops_runtime.py
==================
Zero-dependency production operations runtime shared by both local `api.py`
and Vercel serverless `api/index.py`.

Provides:
- DriftMonitor: rolling window confidence, p50/p95/p99 latency, Shannon entropy,
  and PSI-style distribution drift detection against the stratified CICIoT2023 baseline.
- FleetState: 4-node Smart City fog gateway fleet with independent FR5 hysteresis
  state machines driven by real CICIoT2023 flows and live ML inference.
- format_prometheus_metrics: Prometheus 0.0.4 text exposition formatter.
- verify_optional_api_key: constant-time optional X-API-Key gate (FOGIDS_API_KEY env).
"""

from __future__ import annotations

import hmac
import math
import os
import threading
import time
from collections import Counter, deque
from typing import Any, Callable, Dict, List, Optional, Tuple


# Stratified CICIoT2023 reference proportions (matches datasets/sample_test.csv)
REFERENCE_DIST: Dict[str, float] = {
    "DDoS": 0.30,
    "DoS": 0.15,
    "Mirai": 0.125,
    "Benign": 0.125,
    "Spoofing": 0.10,
    "Recon": 0.10,
    "Web-Based": 0.05,
    "Brute Force": 0.05,
}

TIER_MODEL_MAP = {
    "FULL": "LightGBM",
    "REDUCED": "CompactMLP",
    "MINIMAL": "LogReg",
}


def _percentile(sorted_vals: List[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * (p / 100.0)
    lo = int(math.floor(k))
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = k - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


class _NodeFR5:
    """Lightweight independent FR5 asymmetric hysteresis controller per fog node."""

    def __init__(self, low_th: float = 45.0, high_th: float = 75.0, hysteresis: float = 5.0):
        self.low_th = low_th
        self.high_th = high_th
        self.hysteresis = hysteresis
        self.current_tier = "FULL"

    def evaluate(self, cpu_pct: float) -> Tuple[str, str]:
        if self.current_tier == "FULL":
            if cpu_pct >= self.high_th:
                self.current_tier = "MINIMAL"
            elif cpu_pct >= self.low_th:
                self.current_tier = "REDUCED"
        elif self.current_tier == "REDUCED":
            if cpu_pct >= self.high_th:
                self.current_tier = "MINIMAL"
            elif cpu_pct <= (self.low_th - self.hysteresis):
                self.current_tier = "FULL"
        elif self.current_tier == "MINIMAL":
            if cpu_pct <= (self.low_th - self.hysteresis):
                self.current_tier = "FULL"
            elif cpu_pct <= (self.high_th - self.hysteresis):
                self.current_tier = "REDUCED"
        return self.current_tier, TIER_MODEL_MAP[self.current_tier]


class DriftMonitor:
    """Rolling-window MLOps latency, confidence, entropy, and drift tracker."""

    def __init__(self, window_size: int = 200):
        self._lock = threading.Lock()
        self._events: deque = deque(maxlen=window_size)

    def record(self, category: str, confidence: float, latency_us: float) -> None:
        cat = str(category or "Unknown")
        if cat == "BenignTraffic":
            cat = "Benign"
        conf = max(0.0, min(1.0, float(confidence))) if math.isfinite(float(confidence)) else 0.0
        lat = max(0.0, float(latency_us)) if math.isfinite(float(latency_us)) else 0.0
        with self._lock:
            self._events.append((cat, conf, lat, time.time()))

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            items = list(self._events)

        n = len(items)
        if n == 0:
            return {
                "window_samples": 0,
                "status": "WARMING_UP",
                "reason": "Run traffic or a fleet tick to collect live inference telemetry.",
                "mean_latency_us": 0.0,
                "p50_latency_us": 0.0,
                "p95_latency_us": 0.0,
                "p99_latency_us": 0.0,
                "mean_confidence": 0.0,
                "low_confidence_count": 0,
                "low_confidence_pct": 0.0,
                "shannon_entropy_bits": 0.0,
                "psi_drift_score": 0.0,
                "class_distribution": {},
            }

        cats = [x[0] for x in items]
        confs = [x[1] for x in items]
        lats = sorted(x[2] for x in items)

        low_conf = sum(1 for c in confs if c < 0.60)
        low_conf_pct = (100.0 * low_conf) / n

        counts = Counter(cats)
        dist = {k: round(v / n, 4) for k, v in counts.most_common()}

        entropy = 0.0
        for v in counts.values():
            p = v / n
            if p > 0:
                entropy -= p * math.log2(p)

        # PSI-inspired drift score across reference 8-class support (requires >= 16 samples to be meaningful)
        eps = 1e-3
        psi = 0.0
        all_keys = set(REFERENCE_DIST.keys()) | set(counts.keys())
        for k in all_keys:
            expected = REFERENCE_DIST.get(k, eps)
            actual = max(eps, counts.get(k, 0) / n)
            psi += (actual - expected) * math.log(actual / expected)

        if n < 16:
            status = "WARMING_UP"
            reason = f"Collecting baseline ({n}/16 samples required for drift verdict)."
        elif low_conf_pct >= 30.0 or psi >= 1.25:
            status = "DRIFT_ALERT"
            reason = (
                f"High distribution shift (PSI={psi:.2f}) or low-confidence rate "
                f"({low_conf_pct:.1f}% < 0.60); inspect traffic for unseen attacks."
            )
        elif low_conf_pct >= 15.0 or psi >= 0.45:
            status = "WATCH"
            reason = f"Moderate shift detected (PSI={psi:.2f}, low-conf={low_conf_pct:.1f}%)."
        else:
            status = "NOMINAL"
            reason = f"Model calibration healthy (PSI={psi:.2f}, low-conf={low_conf_pct:.1f}%)."

        return {
            "window_samples": n,
            "status": status,
            "reason": reason,
            "mean_latency_us": round(sum(lats) / n, 1),
            "p50_latency_us": round(_percentile(lats, 50), 1),
            "p95_latency_us": round(_percentile(lats, 95), 1),
            "p99_latency_us": round(_percentile(lats, 99), 1),
            "mean_confidence": round(sum(confs) / n, 4),
            "low_confidence_count": low_conf,
            "low_confidence_pct": round(low_conf_pct, 2),
            "shannon_entropy_bits": round(entropy, 3),
            "psi_drift_score": round(psi, 3),
            "class_distribution": dist,
        }


DEFAULT_FLEET_NODES: List[Dict[str, Any]] = [
    {
        "node_id": "gw-traffic-01",
        "name": "Traffic Camera Gateway",
        "zone": "Smart Mobility",
        "base_cpu_pct": 26.0,
        "sla_ms": 10.0,
        "src_ip": "198.51.100.44",
    },
    {
        "node_id": "gw-scada-02",
        "name": "Water & Power SCADA",
        "zone": "Critical Utility",
        "base_cpu_pct": 58.0,
        "sla_ms": 5.0,
        "src_ip": "198.51.100.18",
    },
    {
        "node_id": "gw-v2x-03",
        "name": "Transit V2X Hub",
        "zone": "Connected Fleet",
        "base_cpu_pct": 88.0,
        "sla_ms": 2.0,
        "src_ip": "203.0.113.89",
    },
    {
        "node_id": "gw-mesh-04",
        "name": "Streetlight Mesh Relay",
        "zone": "Municipal IoT",
        "base_cpu_pct": 72.0,
        "sla_ms": 3.0,
        "src_ip": "192.0.2.112",
    },
]


class FleetState:
    """Thread-safe 4-node Smart City fog gateway fleet simulator powered by real ML."""

    def __init__(self):
        self._lock = threading.Lock()
        self._cursor = 0
        self._ticks = 0
        self._nodes: List[Dict[str, Any]] = []
        self._fr5: Dict[str, _NodeFR5] = {}
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._cursor = 0
            self._ticks = 0
            self._nodes = []
            self._fr5 = {}
            for spec in DEFAULT_FLEET_NODES:
                nid = spec["node_id"]
                ctrl = _NodeFR5()
                # Prime recovery node from 88% so 72% realistically demonstrates MINIMAL deadband hold
                if spec["base_cpu_pct"] == 72.0:
                    ctrl.evaluate(88.0)
                tier, model = ctrl.evaluate(spec["base_cpu_pct"])
                self._fr5[nid] = ctrl
                self._nodes.append({
                    **spec,
                    "cpu_pct": spec["base_cpu_pct"],
                    "active_tier": tier,
                    "model_selected": model,
                    "flows_seen": 0,
                    "attacks_detected": 0,
                    "attacks_blocked": 0,
                    "sla_passes": 0,
                    "total_latency_us": 0.0,
                    "last_flow_label": "—",
                    "last_prediction": "—",
                    "last_ground_truth": "—",
                    "last_confidence": 0.0,
                    "last_latency_us": 0.0,
                    "last_firewall_action": "ALLOW",
                    "last_matched_rule": None,
                    "last_updated": None,
                })

    def tick(
        self,
        sample_flows: List[Dict[str, Any]],
        predict_fn: Callable[[Dict[str, Any], str], Dict[str, Any]],
        acl_fn: Callable[[Optional[str], str], Tuple[str, Optional[str]]],
        scenario: str = "mixed",
        on_event: Optional[Callable[[str, float, float], None]] = None,
    ) -> Dict[str, Any]:
        """Dispatches 1 real CICIoT2023 flow per fog node and returns updated fleet snapshot."""
        if not sample_flows:
            raise ValueError("No sample flows available for fleet tick.")

        cpu_overrides: Dict[str, float] = {}
        if scenario == "ddos_surge":
            cpu_overrides = {"gw-traffic-01": 86.0, "gw-scada-02": 91.0, "gw-v2x-03": 94.0, "gw-mesh-04": 82.0}
        elif scenario == "recovery_hold":
            cpu_overrides = {"gw-traffic-01": 72.0, "gw-scada-02": 71.0, "gw-v2x-03": 73.0, "gw-mesh-04": 72.0}
        elif scenario == "nominal":
            cpu_overrides = {"gw-traffic-01": 22.0, "gw-scada-02": 29.0, "gw-v2x-03": 34.0, "gw-mesh-04": 25.0}

        now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        tick_events: List[Dict[str, Any]] = []

        with self._lock:
            self._ticks += 1
            for node in self._nodes:
                nid = node["node_id"]
                flow = sample_flows[self._cursor % len(sample_flows)]
                self._cursor += 1
                cpu_val = cpu_overrides.get(nid, node["base_cpu_pct"])
                if scenario == "recovery_hold":
                    self._fr5[nid].evaluate(88.0)
                tier, model_name = self._fr5[nid].evaluate(cpu_val)

                pred_res = predict_fn(flow["features"], model_name)
                cat = str(pred_res.get("category") or pred_res.get("prediction") or "Unknown")
                conf = float(pred_res.get("confidence") or 0.0)
                lat_us = float(pred_res.get("latency_us") or 0.0)
                fw_act, rule_id = acl_fn(node.get("src_ip"), cat)

                node["cpu_pct"] = round(cpu_val, 1)
                node["active_tier"] = tier
                node["model_selected"] = model_name
                node["flows_seen"] += 1
                node["total_latency_us"] += lat_us
                if cat not in ("Benign", "BenignTraffic", "0"):
                    node["attacks_detected"] += 1
                if fw_act == "BLOCKED":
                    node["attacks_blocked"] += 1
                if (lat_us / 1000.0) <= float(node["sla_ms"]):
                    node["sla_passes"] += 1

                node["last_flow_label"] = f"CICIoT #{flow.get('index', self._cursor)}"
                node["last_prediction"] = cat
                node["last_ground_truth"] = str(flow.get("ground_truth_8") or "—")
                node["last_confidence"] = round(conf, 4)
                node["last_latency_us"] = round(lat_us, 1)
                node["last_firewall_action"] = fw_act
                node["last_matched_rule"] = rule_id
                node["last_updated"] = now_iso

                if on_event is not None:
                    on_event(cat, conf, lat_us)

                tick_events.append({
                    "node_id": nid,
                    "flow": node["last_flow_label"],
                    "tier": tier,
                    "model": model_name,
                    "prediction": cat,
                    "ground_truth": node["last_ground_truth"],
                    "confidence": node["last_confidence"],
                    "latency_us": node["last_latency_us"],
                    "firewall_action": fw_act,
                    "matched_rule_id": rule_id,
                })

        snap = self.snapshot()
        snap["scenario"] = scenario
        snap["tick_events"] = tick_events
        return snap

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            nodes_out = []
            tot_flows = 0
            tot_atk = 0
            tot_blk = 0
            tot_sla = 0
            for n in self._nodes:
                seen = n["flows_seen"]
                tot_flows += seen
                tot_atk += n["attacks_detected"]
                tot_blk += n["attacks_blocked"]
                tot_sla += n["sla_passes"]
                nodes_out.append({
                    **{k: v for k, v in n.items() if k != "total_latency_us"},
                    "avg_latency_us": round(n["total_latency_us"] / seen, 1) if seen else 0.0,
                    "sla_compliance_pct": round(100.0 * n["sla_passes"] / seen, 1) if seen else 100.0,
                })
            return {
                "success": True,
                "ticks": self._ticks,
                "totals": {
                    "nodes_online": len(nodes_out),
                    "flows_seen": tot_flows,
                    "attacks_detected": tot_atk,
                    "attacks_blocked": tot_blk,
                    "sla_compliance_pct": round(100.0 * tot_sla / tot_flows, 1) if tot_flows else 100.0,
                },
                "nodes": nodes_out,
            }


def verify_optional_api_key(provided_key: Optional[str]) -> bool:
    """Returns True when FOGIDS_API_KEY is unset (open demo mode) or matches via constant-time compare."""
    expected = os.getenv("FOGIDS_API_KEY", "").strip()
    if not expected:
        return True
    if not provided_key:
        return False
    return hmac.compare_digest(provided_key.strip(), expected)


def format_prometheus_metrics(
    metrics_snap: Dict[str, Any],
    active_tier: str,
    models_loaded: int,
    uptime_s: float,
    drift_snap: Dict[str, Any],
    fleet_snap: Dict[str, Any],
) -> str:
    """Renders standard Prometheus 0.0.4 exposition text."""
    reqs = int(metrics_snap.get("requests_total", 0))
    avg_ms = float(metrics_snap.get("total_latency_ms", 0.0)) / max(1, reqs)
    lines = [
        "# HELP fogids_uptime_seconds Process uptime in seconds.",
        "# TYPE fogids_uptime_seconds gauge",
        f"fogids_uptime_seconds {uptime_s:.2f}",
        "# HELP fogids_models_loaded Number of verified ML models currently loaded.",
        "# TYPE fogids_models_loaded gauge",
        f"fogids_models_loaded {int(models_loaded)}",
        "# HELP fogids_requests_total Total HTTP requests processed.",
        "# TYPE fogids_requests_total counter",
        f"fogids_requests_total {reqs}",
        "# HELP fogids_errors_4xx_total Total HTTP 4xx client errors.",
        "# TYPE fogids_errors_4xx_total counter",
        f"fogids_errors_4xx_total {int(metrics_snap.get('errors_4xx', 0))}",
        "# HELP fogids_errors_5xx_total Total HTTP 5xx server errors.",
        "# TYPE fogids_errors_5xx_total counter",
        f"fogids_errors_5xx_total {int(metrics_snap.get('errors_5xx', 0))}",
        "# HELP fogids_rate_limited_total Total HTTP 429 rate-limited requests.",
        "# TYPE fogids_rate_limited_total counter",
        f"fogids_rate_limited_total {int(metrics_snap.get('rate_limited_total', 0))}",
        "# HELP fogids_predictions_total Total ML intrusion predictions served.",
        "# TYPE fogids_predictions_total counter",
        f"fogids_predictions_total {int(metrics_snap.get('predictions_total', 0))}",
        "# HELP fogids_attacks_detected_total Total non-benign detections.",
        "# TYPE fogids_attacks_detected_total counter",
        f"fogids_attacks_detected_total {int(metrics_snap.get('attacks_detected_total', 0))}",
        "# HELP fogids_blocked_by_firewall_total Total flows blocked by active ACL rules.",
        "# TYPE fogids_blocked_by_firewall_total counter",
        f"fogids_blocked_by_firewall_total {int(metrics_snap.get('blocked_by_firewall_total', 0))}",
        "# HELP fogids_avg_request_latency_ms Mean HTTP request latency in ms.",
        "# TYPE fogids_avg_request_latency_ms gauge",
        f"fogids_avg_request_latency_ms {avg_ms:.3f}",
        "# HELP fogids_drift_psi_score Rolling PSI-style class distribution drift score.",
        "# TYPE fogids_drift_psi_score gauge",
        f"fogids_drift_psi_score {float(drift_snap.get('psi_drift_score', 0.0)):.4f}",
        "# HELP fogids_drift_low_conf_pct Percentage of predictions below 0.60 confidence.",
        "# TYPE fogids_drift_low_conf_pct gauge",
        f"fogids_drift_low_conf_pct {float(drift_snap.get('low_confidence_pct', 0.0)):.2f}",
        "# HELP fogids_fr5_active_tier Active FR5 hysteresis tier (1 for active).",
        "# TYPE fogids_fr5_active_tier gauge",
    ]
    for tier in ("FULL", "REDUCED", "MINIMAL"):
        lines.append(f'fogids_fr5_active_tier{{tier="{tier}"}} {1 if active_tier == tier else 0}')

    lines.append("# HELP fogids_fleet_flows_total Total real flows classified per fog gateway node.")
    lines.append("# TYPE fogids_fleet_flows_total counter")
    for node in fleet_snap.get("nodes", []):
        nid = str(node.get("node_id", "unknown"))
        zone = str(node.get("zone", "default"))
        lines.append(f'fogids_fleet_flows_total{{node="{nid}",zone="{zone}"}} {int(node.get("flows_seen", 0))}')
    return "\n".join(lines) + "\n"
