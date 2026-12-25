"""
infer.py
========
Real-time flow classification engine and streaming packet simulation generator.
Allows instant prediction across 12 model-task combinations with confidence,
threat level categorization, and latency timing.
"""

from __future__ import annotations
import os
import pickle
import time
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple

from .schema import FEATURES, FINE_TO_CATEGORY, sanitize_feature_matrix

CACHE_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results", "_cache", "benchmark_results_raw.pkl")


THREAT_LEVELS = {
    "Benign": ("Normal", "green"),
    "DDoS": ("Critical", "red"),
    "DoS": ("High", "orange"),
    "Mirai": ("Critical", "red"),
    "Spoofing": ("Medium", "yellow"),
    "Recon": ("Low", "blue"),
    "Web-Based": ("High", "orange"),
    "Brute Force": ("High", "orange"),
}


class FogInferenceEngine:
    def __init__(self, cache_file_path: str = CACHE_FILE):
        self.cache_file = cache_file_path
        self.models: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self.loaded = False
        self.load_models()

    def load_models(self):
        if os.path.exists(self.cache_file):
            with open(self.cache_file, "rb") as f:
                all_res = pickle.load(f)
            for r in all_res:
                key = (r["model"], r["task"])
                self.models[key] = {
                    "estimator": r["estimator"],
                    "scaler": r["scaler"],
                    "label_encoder": r["label_encoder"],
                    "classes": list(r["label_encoder"].classes_),
                    "macro_f1": r.get("macro_f1", 0.0),
                    "accuracy": r.get("accuracy", 0.0),
                }
            self.loaded = True
        else:
            self._load_from_registry()

    def _load_from_registry(self):
        try:
            from src.model_registry import ModelRegistry
            import joblib
            reg = ModelRegistry()
            models_dir = reg.models_dir
            if os.path.exists(models_dir):
                for fname in os.listdir(models_dir):
                    if fname.endswith(".joblib"):
                        base = fname[:-7]
                        parts = base.split("_")
                        if len(parts) >= 2:
                            m_name = parts[0]
                            t_name = "_".join(parts[1:])
                            try:
                                bundle = joblib.load(os.path.join(models_dir, fname))
                                key = (m_name, t_name)
                                self.models[key] = {
                                    "estimator": bundle["estimator"],
                                    "scaler": bundle["scaler"],
                                    "label_encoder": bundle["label_encoder"],
                                    "classes": list(bundle["label_encoder"].classes_),
                                    "macro_f1": bundle.get("macro_f1", 0.0),
                                    "accuracy": bundle.get("accuracy", 0.0),
                                }
                            except Exception:
                                pass
            if self.models:
                self.loaded = True
        except Exception:
            pass

    def predict_sample(
        self,
        features: np.ndarray | List[float] | Dict[str, float] | pd.Series,
        model_name: str = "LightGBM",
        task: str = "8class"
    ) -> Dict[str, Any]:
        """Classifies a single flow feature vector."""
        if not self.loaded:
            self.load_models()

        key = (model_name, task)
        if key not in self.models:
            raise ValueError(f"Model ({model_name}, {task}) not found. Available: {list(self.models.keys())}")

        m = self.models[key]
        estimator = m["estimator"]
        scaler = m["scaler"]
        le = m["label_encoder"]

        # Parse feature input
        if isinstance(features, dict):
            vec = np.array([features.get(f, 0.0) for f in FEATURES], dtype=np.float64).reshape(1, -1)
        elif isinstance(features, pd.Series):
            vec = np.array([features.get(f, 0.0) for f in FEATURES], dtype=np.float64).reshape(1, -1)
        else:
            vec = np.asarray(features, dtype=np.float64).reshape(1, -1)

        vec_clean, _ = sanitize_feature_matrix(vec, context=f"infer/{model_name}/{task}")
        vec_scaled = scaler.transform(vec_clean)

        t0 = time.perf_counter()
        pred_idx = estimator.predict(vec_scaled)[0]
        latency_us = (time.perf_counter() - t0) * 1e6

        pred_label = le.inverse_transform([pred_idx])[0]

        # Probabilities if supported
        prob_dict = {}
        confidence = 1.0
        if hasattr(estimator, "predict_proba"):
            try:
                probs = estimator.predict_proba(vec_scaled)[0]
                confidence = float(np.max(probs))
                classes = le.classes_
                prob_dict = {str(c): float(p) for c, p in zip(classes, probs)}
            except Exception:
                prob_dict = {str(pred_label): 1.0}
        else:
            prob_dict = {str(pred_label): 1.0}

        # Threat classification & clean binary label formatting (parity with Vercel pure_ml_engine)
        cat_label = pred_label
        if task == "34class":
            cat_label = FINE_TO_CATEGORY.get(pred_label, "Attack")
        elif task == "binary":
            bin_map = {"0": "Benign", "1": "Attack"}
            cat_label = "Benign" if str(pred_label) == "0" else "Attack"
            pred_label = cat_label
            prob_dict = {bin_map.get(k, k): v for k, v in prob_dict.items()}

        severity, color = THREAT_LEVELS.get(str(cat_label), ("High", "orange"))

        return {
            "prediction": str(pred_label),
            "category": str(cat_label),
            "confidence": confidence,
            "probabilities": prob_dict,
            "severity": severity,
            "severity_color": color,
            "latency_us": latency_us,
            "model": model_name,
            "task": task
        }


def get_preset_attack_samples() -> Dict[str, Dict[str, float]]:
    """Returns calibrated archetypal feature vectors aligned with CICIoT2023 scaling across all tiers."""
    return {
        "DDoS-SYN_Flood (Critical)": {
            "flow_duration": 0.0, "Header_Length": 2096550.336, "Protocol Type": 6.0, "Duration": 64.0,
            "Rate": 117003.989, "Srate": 138206.858, "Drate": 0.0, "fin_flag_number": 0.0,
            "syn_flag_number": 1.0, "rst_flag_number": 1.0, "psh_flag_number": 1.0, "ack_flag_number": 1.0,
            "ece_flag_number": 0.0, "cwr_flag_number": 0.0, "ack_count": 0.0, "syn_count": 0.0,
            "fin_count": 0.165, "urg_count": 0.0, "rst_count": 430.021, "HTTP": 0.0, "HTTPS": 0.0,
            "DNS": 0.0, "Telnet": 0.0, "SMTP": 1.0, "SSH": 0.0, "IRC": 1.0, "TCP": 1.0, "UDP": 0.0,
            "DHCP": 0.0, "ARP": 1.0, "ICMP": 0.0, "IPv": 1.0, "LLC": 1.0, "Tot sum": 0.0,
            "Min": 0.0, "Max": 0.0, "AVG": 427.766, "Std": 259.632, "Tot size": 0.0,
            "IAT": 138352578.555, "Number": 9.538, "Magnitue": 35.509, "Radius": 580.709,
            "Covariance": 0.0, "Variance": 0.911, "Weight": 205.151,
        },
        "Mirai-greip_flood (Critical)": {
            "flow_duration": 0.0, "Header_Length": 887620.004, "Protocol Type": 17.0, "Duration": 64.0,
            "Rate": 29306.239, "Srate": 31419.587, "Drate": 0.0, "fin_flag_number": 0.0,
            "syn_flag_number": 0.0, "rst_flag_number": 0.0, "psh_flag_number": 0.0, "ack_flag_number": 0.0,
            "ece_flag_number": 0.0, "cwr_flag_number": 0.0, "ack_count": 0.049, "syn_count": 0.333,
            "fin_count": 0.445, "urg_count": 197.8, "rst_count": 410.098, "HTTP": 0.0, "HTTPS": 0.0,
            "DNS": 0.0, "Telnet": 1.0, "SMTP": 0.0, "SSH": 0.0, "IRC": 1.0, "TCP": 0.0, "UDP": 1.0,
            "DHCP": 0.0, "ARP": 0.0, "ICMP": 0.0, "IPv": 1.0, "LLC": 1.0, "Tot sum": 5201.836,
            "Min": 317.085, "Max": 0.0, "AVG": 0.0, "Std": 162.854, "Tot size": 493.871,
            "IAT": 114376536.086, "Number": 10.085, "Magnitue": 47.954, "Radius": 61.882,
            "Covariance": 1140047.825, "Variance": 0.0, "Weight": 134.114,
        },
        "DictionaryBruteForce (Rare Minority)": {
            "flow_duration": 3296.269, "Header_Length": 0.0, "Protocol Type": 6.0, "Duration": 64.0,
            "Rate": 0.0, "Srate": 0.0, "Drate": 0.0, "fin_flag_number": 0.0,
            "syn_flag_number": 0.0, "rst_flag_number": 0.0, "psh_flag_number": 1.0, "ack_flag_number": 1.0,
            "ece_flag_number": 1.0, "cwr_flag_number": 0.0, "ack_count": 0.391, "syn_count": 0.986,
            "fin_count": 0.632, "urg_count": 379.794, "rst_count": 986.636, "HTTP": 0.0, "HTTPS": 0.0,
            "DNS": 0.0, "Telnet": 0.0, "SMTP": 1.0, "SSH": 1.0, "IRC": 0.0, "TCP": 1.0, "UDP": 0.0,
            "DHCP": 0.0, "ARP": 0.0, "ICMP": 0.0, "IPv": 1.0, "LLC": 1.0, "Tot sum": 8148.18,
            "Min": 295.652, "Max": 1706.578, "AVG": 406.587, "Std": 0.0, "Tot size": 0.0,
            "IAT": 40467251.802, "Number": 8.965, "Magnitue": 24.244, "Radius": 614.863,
            "Covariance": 465880.701, "Variance": 1.463, "Weight": 309.951,
        },
        "SqlInjection / Web-Based (Rare Minority)": {
            "flow_duration": 3334.459, "Header_Length": 515189.121, "Protocol Type": 6.0, "Duration": 64.0,
            "Rate": 0.0, "Srate": 0.0, "Drate": 0.0, "fin_flag_number": 1.0,
            "syn_flag_number": 0.0, "rst_flag_number": 0.0, "psh_flag_number": 0.0, "ack_flag_number": 0.0,
            "ece_flag_number": 1.0, "cwr_flag_number": 0.0, "ack_count": 0.444, "syn_count": 0.367,
            "fin_count": 0.0, "urg_count": 536.053, "rst_count": 0.0, "HTTP": 1.0, "HTTPS": 0.0,
            "DNS": 0.0, "Telnet": 0.0, "SMTP": 0.0, "SSH": 0.0, "IRC": 0.0, "TCP": 1.0, "UDP": 0.0,
            "DHCP": 0.0, "ARP": 0.0, "ICMP": 0.0, "IPv": 1.0, "LLC": 1.0, "Tot sum": 14986.825,
            "Min": 525.833, "Max": 2727.836, "AVG": 89.539, "Std": 0.0, "Tot size": 1976.116,
            "IAT": 228419795.078, "Number": 13.027, "Magnitue": 38.846, "Radius": 0.0,
            "Covariance": 0.0, "Variance": 0.756, "Weight": 216.269,
        },
        "Recon-PortScan (Low/Medium)": {
            "flow_duration": 3998.903, "Header_Length": 0.0, "Protocol Type": 6.0, "Duration": 64.0,
            "Rate": 0.0, "Srate": 0.0, "Drate": 0.0, "fin_flag_number": 0.0,
            "syn_flag_number": 1.0, "rst_flag_number": 1.0, "psh_flag_number": 1.0, "ack_flag_number": 0.0,
            "ece_flag_number": 0.0, "cwr_flag_number": 1.0, "ack_count": 0.0, "syn_count": 1.43,
            "fin_count": 1.897, "urg_count": 802.764, "rst_count": 2345.523, "HTTP": 0.0, "HTTPS": 0.0,
            "DNS": 1.0, "Telnet": 0.0, "SMTP": 0.0, "SSH": 0.0, "IRC": 1.0, "TCP": 1.0, "UDP": 0.0,
            "DHCP": 0.0, "ARP": 1.0, "ICMP": 1.0, "IPv": 1.0, "LLC": 1.0, "Tot sum": 1988.884,
            "Min": 0.0, "Max": 1321.363, "AVG": 615.514, "Std": 495.464, "Tot size": 436.51,
            "IAT": 0.0, "Number": 11.401, "Magnitue": 0.0, "Radius": 150.491,
            "Covariance": 1554601.268, "Variance": 1.036, "Weight": 11.677,
        },
        "BenignTraffic (Normal IoT Flow)": {
            "flow_duration": 40.23, "Header_Length": 1645311.547, "Protocol Type": 6.0, "Duration": 64.0,
            "Rate": 76864.365, "Srate": 113442.478, "Drate": 0.0, "fin_flag_number": 1.0,
            "syn_flag_number": 0.0, "rst_flag_number": 0.0, "psh_flag_number": 1.0, "ack_flag_number": 1.0,
            "ece_flag_number": 1.0, "cwr_flag_number": 1.0, "ack_count": 0.045, "syn_count": 0.892,
            "fin_count": 0.138, "urg_count": 218.512, "rst_count": 2439.104, "HTTP": 0.0, "HTTPS": 1.0,
            "DNS": 0.0, "Telnet": 1.0, "SMTP": 1.0, "SSH": 0.0, "IRC": 1.0, "TCP": 1.0, "UDP": 0.0,
            "DHCP": 0.0, "ARP": 0.0, "ICMP": 1.0, "IPv": 1.0, "LLC": 1.0, "Tot sum": 14913.34,
            "Min": 241.979, "Max": 4607.08, "AVG": 610.411, "Std": 828.576, "Tot size": 1826.245,
            "IAT": 16378407.872, "Number": 13.483, "Magnitue": 28.743, "Radius": 479.94,
            "Covariance": 118013.049, "Variance": 0.64, "Weight": 23.657,
        },
    }
