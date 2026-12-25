"""
api/pure_ml_engine.py
=====================
Zero-dependency pure-Python inference runtime for Fog-IDS.
Executes REAL trained weights exported from LightGBM, CompactMLP, and LogReg
(with exact StandardScaler transforms, local sensitivity XAI, and FR5
asymmetric CPU hysteresis switching).

Only imports Python standard library modules so Vercel Serverless builds
are tiny, fast, and 100% immune to C++ wheel failures.
"""

from __future__ import annotations
import gzip
import json
import math
import time
from typing import Any, Dict, List, Optional, Tuple


BINARY_NAMES = {
    "0": "Benign",
    "1": "Attack",
    0: "Benign",
    1: "Attack",
}

THREAT_LEVELS: Dict[str, Tuple[str, str]] = {
    "DDoS": ("Critical", "red"),
    "Mirai": ("Critical", "red"),
    "DoS": ("High", "orange"),
    "Brute Force": ("High", "orange"),
    "Web-Based": ("High", "orange"),
    "Spoofing": ("Medium", "amber"),
    "Recon": ("Low", "yellow"),
    "Attack": ("High", "orange"),
    "Benign": ("Normal", "green"),
    "BenignTraffic": ("Normal", "green"),
}


def _finite(val: Any) -> float:
    try:
        x = float(val)
        if math.isfinite(x):
            return x
        return 0.0
    except Exception:
        return 0.0


def _sigmoid(z: float) -> float:
    if z >= 35.0:
        return 1.0
    if z <= -35.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def _softmax(logits: List[float]) -> List[float]:
    m = max(logits)
    exps = [math.exp(max(-40.0, v - m)) for v in logits]
    s = sum(exps) or 1.0
    return [e / s for e in exps]


def _eval_tree(node: Any, x: List[float]) -> float:
    while isinstance(node, list):
        feat_idx, thresh, default_left, left, right = node
        v = x[feat_idx]
        if not math.isfinite(v):
            node = left if default_left else right
        elif v <= thresh:
            node = left
        else:
            node = right
    return float(node)


class FR5HysteresisState:
    """Pure-Python FR5 Asymmetric Deadband Hysteresis Controller."""

    def __init__(self, low_th: float = 45.0, high_th: float = 75.0, hysteresis: float = 5.0, dwell_s: float = 1.0):
        self.low_th = low_th
        self.high_th = high_th
        self.hysteresis = hysteresis
        self.dwell_s = dwell_s
        self.current_tier = "FULL"
        self.last_switch_ts = 0.0

    def evaluate(self, cpu_pct: float, now_ts: Optional[float] = None, force_step: bool = False) -> Tuple[str, str, bool]:
        now = time.monotonic() if now_ts is None else now_ts
        elapsed = (self.dwell_s + 0.01) if force_step else (now - self.last_switch_ts)
        dwell_locked = False
        new_tier = self.current_tier

        if elapsed < self.dwell_s:
            dwell_locked = True
        else:
            if self.current_tier == "FULL":
                if cpu_pct >= self.high_th:
                    new_tier = "MINIMAL"
                elif cpu_pct >= self.low_th:
                    new_tier = "REDUCED"
            elif self.current_tier == "REDUCED":
                if cpu_pct >= self.high_th:
                    new_tier = "MINIMAL"
                elif cpu_pct <= (self.low_th - self.hysteresis):
                    new_tier = "FULL"
            elif self.current_tier == "MINIMAL":
                if cpu_pct <= (self.low_th - self.hysteresis):
                    new_tier = "FULL"
                elif cpu_pct <= (self.high_th - self.hysteresis):
                    new_tier = "REDUCED"

        if new_tier != self.current_tier:
            self.current_tier = new_tier
            self.last_switch_ts = now

        model_map = {"FULL": "LightGBM", "REDUCED": "CompactMLP", "MINIMAL": "LogReg"}
        return self.current_tier, model_map[self.current_tier], dwell_locked


class PureMLEngine:
    def __init__(self, bundle_path: str):
        with gzip.open(bundle_path, "rb") as f:
            data = json.loads(f.read().decode("utf-8"))
        self.version: str = data["version"]
        self.features: List[str] = data["features"]
        self.feat_index: Dict[str, int] = {f: i for i, f in enumerate(self.features)}
        self.categories_8: List[str] = data["categories_8"]
        self.catalog: List[Dict[str, Any]] = data["catalog"]
        self.presets: Dict[str, Dict[str, Any]] = data["presets"]
        self.models: Dict[str, Dict[str, Any]] = data["models"]
        self.fr5 = FR5HysteresisState()

    def normalize_features(self, raw_features: Any) -> Tuple[List[float], Dict[str, float]]:
        if isinstance(raw_features, (list, tuple)):
            vec = [_finite(raw_features[i]) if i < len(raw_features) else 0.0 for i in range(len(self.features))]
            fdict = {f: vec[i] for i, f in enumerate(self.features)}
            return vec, fdict
        if isinstance(raw_features, dict):
            # Build case/space/underscore-insensitive lookup once
            norm_in = {
                str(k).lower().replace(" ", "").replace("_", ""): _finite(v)
                for k, v in raw_features.items()
            }
            vec = []
            fdict = {}
            for f in self.features:
                if f in raw_features:
                    val = _finite(raw_features[f])
                else:
                    val = norm_in.get(f.lower().replace(" ", "").replace("_", ""), 0.0)
                vec.append(val)
                fdict[f] = val
            return vec, fdict
        return [0.0] * len(self.features), {f: 0.0 for f in self.features}

    def _scale(self, vec: List[float], model_entry: Dict[str, Any]) -> List[float]:
        mean = model_entry["scaler_mean"]
        scale = model_entry["scaler_scale"]
        out = []
        for x, m, s in zip(vec, mean, scale):
            out.append((x - m) / s if s and abs(s) > 1e-12 else (x - m))
        return out

    def _predict_probs_scaled(self, xs: List[float], m: Dict[str, Any]) -> List[float]:
        mtype = m["type"]
        if mtype == "logreg":
            coefs = m["coef"]
            ints = m["intercept"]
            if len(coefs) == 1:
                z = sum(w * v for w, v in zip(coefs[0], xs)) + ints[0]
                p1 = _sigmoid(z)
                return [1.0 - p1, p1]
            logits = [sum(w * v for w, v in zip(row, xs)) + b for row, b in zip(coefs, ints)]
            return _softmax(logits)

        if mtype == "mlp":
            h = xs
            coefs = m["coefs"]
            ints = m["intercepts"]
            n_layers = len(coefs)
            for li in range(n_layers):
                W = coefs[li]
                b = ints[li]
                out_dim = len(b)
                # W is shape (in_dim, out_dim)
                z = list(b)
                for i, hi in enumerate(h):
                    if hi == 0.0:
                        continue
                    row = W[i]
                    for j in range(out_dim):
                        z[j] += hi * row[j]
                if li < n_layers - 1:
                    h = [v if v > 0.0 else 0.0 for v in z]
                else:
                    if m["out_activation"] == "logistic":
                        p1 = _sigmoid(z[0])
                        return [1.0 - p1, p1]
                    return _softmax(z)

        if mtype == "lgbm":
            trees = m["trees"]
            n_cls = m["num_class"]
            if n_cls <= 1:
                score = sum(_eval_tree(t, xs) for t in trees)
                p1 = _sigmoid(score)
                return [1.0 - p1, p1]
            scores = [0.0] * n_cls
            for ti, t in enumerate(trees):
                scores[ti % n_cls] += _eval_tree(t, xs)
            return _softmax(scores)

        raise ValueError(f"Unsupported model type: {mtype}")

    def resolve_model_key(self, model_name: str, task: str) -> str:
        task_use = task if task in ("binary", "8class") else "8class"
        m_use = model_name if f"{model_name}:{task_use}" in self.models else "LightGBM"
        return f"{m_use}:{task_use}"

    def _compute_xai(self, vec_raw: List[float], xs: List[float], m: Dict[str, Any], target_idx: int, base_prob: float, pred_label: str = "") -> List[Dict[str, Any]]:
        # Only perturb the top-12 features with largest standardized deviation |xs[j]|
        is_benign = pred_label in ("Benign", "BenignTraffic")
        ranked = sorted(range(len(xs)), key=lambda j: abs(xs[j]), reverse=True)[:12]
        impacts = []
        for j in ranked:
            old = xs[j]
            xs[j] = 0.0
            p_drop = self._predict_probs_scaled(xs, m)[target_idx]
            xs[j] = old
            delta = base_prob - p_drop
            if is_benign:
                direction = "Benign Support" if delta >= 0 else "Attack Signal"
            else:
                direction = "Attack Support" if delta >= 0 else "Normalizer"
            impacts.append({
                "feature": self.features[j],
                "value": round(vec_raw[j], 4),
                "impact": round(delta, 4),
                "direction": direction,
            })
        impacts.sort(key=lambda d: abs(d["impact"]), reverse=True)
        return impacts[:5]

    def predict_dict(
        self,
        raw_features: Any,
        model_name: str = "LightGBM",
        task: str = "8class",
        include_explanation: bool = False,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        key = self.resolve_model_key(model_name, task)
        m = self.models[key]
        vec_raw, _ = self.normalize_features(raw_features)
        xs = self._scale(vec_raw, m)
        probs = self._predict_probs_scaled(xs, m)

        best_idx = max(range(len(probs)), key=lambda i: probs[i])
        classes = m["classes"]
        raw_label = classes[best_idx]
        disp_label = BINARY_NAMES.get(raw_label, raw_label) if m["task"] == "binary" else raw_label
        sev, _ = THREAT_LEVELS.get(disp_label, ("High", "orange"))
        conf = float(probs[best_idx])

        prob_map = {
            (BINARY_NAMES.get(c, c) if m["task"] == "binary" else c): round(float(p), 6)
            for c, p in zip(classes, probs)
        }

        attributions = None
        if include_explanation:
            attributions = self._compute_xai(vec_raw, xs, m, best_idx, conf, pred_label=disp_label)

        elapsed_us = (time.perf_counter() - t0) * 1e6
        # Provide note if caller requested RandomForest / 34class which stay local-only
        fallback_note = None
        if key != f"{model_name}:{task}":
            fallback_note = f"Served via verified {key} on pure-Python serverless runtime (full {model_name}:{task} runs locally)."

        return {
            "success": True,
            "raw_label": raw_label,
            "prediction": disp_label,
            "category": disp_label,
            "confidence": round(conf, 4),
            "threat_severity": sev,
            "probabilities": prob_map,
            "latency_us": round(elapsed_us, 2),
            "model_used": m["model"],
            "task": m["task"],
            "feature_attributions": attributions,
            "runtime_note": fallback_note,
        }

    def predict_batch(self, flows: List[Any], model_name: str = "LightGBM", task: str = "8class") -> Dict[str, Any]:
        t0 = time.perf_counter()
        key = self.resolve_model_key(model_name, task)
        m = self.models[key]
        classes = m["classes"]
        preds = []
        for idx, row in enumerate(flows):
            vec_raw, _ = self.normalize_features(row)
            xs = self._scale(vec_raw, m)
            probs = self._predict_probs_scaled(xs, m)
            best_idx = max(range(len(probs)), key=lambda i: probs[i])
            raw_label = classes[best_idx]
            disp_label = BINARY_NAMES.get(raw_label, raw_label) if m["task"] == "binary" else raw_label
            sev, _ = THREAT_LEVELS.get(disp_label, ("High", "orange"))
            preds.append({
                "flow_index": idx,
                "prediction": disp_label,
                "category": disp_label,
                "confidence": round(float(probs[best_idx]), 4),
                "severity": sev,
            })
        elapsed_s = time.perf_counter() - t0
        return {
            "success": True,
            "total_flows": len(flows),
            "total_time_ms": round(elapsed_s * 1000.0, 2),
            "per_flow_latency_us": round((elapsed_s / max(1, len(flows))) * 1e6, 2),
            "model_used": m["model"],
            "task": m["task"],
            "predictions": preds,
        }
