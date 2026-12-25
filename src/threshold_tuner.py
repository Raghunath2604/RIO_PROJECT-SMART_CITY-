"""
threshold_tuner.py
==================
Phase-2 Cost-Sensitive Operating Threshold Tuning & Firewall Policy Exporter.

Optimizes attack confidence thresholds strictly on a held-out validation slice
of the training split (zero test-set leakage), then evaluates three deployable
Smart City SOC operating profiles on unseen held-out test flows:
  1. zero_miss_edge    - Minimizes missed rare intrusions (Backdoor/Exploits/DoS)
  2. balanced_default  - Maximizes Macro-F1 trade-off across attack & benign traffic
  3. low_fpr_soc       - Minimizes False Positive Rate to eliminate SOC alert fatigue
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from .quantize_prune import compute_false_positive_rate


DEFAULT_THRESHOLDS = [0.15, 0.25, 0.35, 0.45, 0.50, 0.60, 0.70, 0.80]


def predict_with_attack_threshold(
    probs: np.ndarray,
    classes: Sequence[str],
    benign_label: str,
    attack_threshold: float,
) -> np.ndarray:
    """Applies probability thresholding to `(1 - P(benign))` before assigning attack class."""
    cls_list = list(classes)
    if benign_label not in cls_list:
        return np.asarray(cls_list)[np.argmax(probs, axis=1)]

    benign_idx = cls_list.index(benign_label)
    p_benign = probs[:, benign_idx]
    p_attack_total = 1.0 - p_benign

    # Mask benign out when choosing best non-benign attack class
    attack_probs = probs.copy()
    attack_probs[:, benign_idx] = -1.0
    best_attack_idx = np.argmax(attack_probs, axis=1)

    pred_idx = np.where(p_attack_total >= attack_threshold, best_attack_idx, benign_idx)
    return np.asarray(cls_list)[pred_idx]


def tune_and_export_policies(
    estimator: Any,
    scaler: Any,
    label_encoder: Any,
    X_val: np.ndarray,
    y_val: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    benign_label: str,
    rare_labels: Sequence[str],
    output_policy_path: str,
    thresholds: Sequence[float] = DEFAULT_THRESHOLDS,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Sweeps operating thresholds on validation data and exports verified firewall policies."""
    probs_val = estimator.predict_proba(scaler.transform(X_val))
    probs_test = estimator.predict_proba(scaler.transform(X_test))
    classes = list(label_encoder.classes_)

    val_metrics: List[Dict[str, Any]] = []
    sweep_rows: List[Dict[str, Any]] = []

    for tau in thresholds:
        pv = predict_with_attack_threshold(probs_val, classes, benign_label, tau)
        pt = predict_with_attack_threshold(probs_test, classes, benign_label, tau)

        v_acc = float(accuracy_score(y_val, pv))
        v_mf1 = float(f1_score(y_val, pv, average="macro", zero_division=0))
        v_fpr = compute_false_positive_rate(y_val, pv, benign_label=benign_label)
        v_atk_rec = float(np.mean((pv != benign_label)[y_val != benign_label])) if np.any(y_val != benign_label) else 0.0

        t_acc = float(accuracy_score(y_test, pt))
        t_mf1 = float(f1_score(y_test, pt, average="macro", zero_division=0))
        t_fpr = compute_false_positive_rate(y_test, pt, benign_label=benign_label)
        t_atk_rec = float(np.mean((pt != benign_label)[y_test != benign_label])) if np.any(y_test != benign_label) else 0.0
        rare_recs = [float(np.mean(pt[y_test == r] == r)) for r in rare_labels if np.any(y_test == r)]
        t_rare = float(np.mean(rare_recs)) if rare_recs else 0.0

        val_metrics.append({
            "tau": float(tau),
            "val_acc": v_acc,
            "val_macro_f1": v_mf1,
            "val_fpr": v_fpr,
            "val_attack_recall": v_atk_rec,
        })
        sweep_rows.append({
            "attack_threshold": float(tau),
            "val_macro_f1": round(v_mf1, 4),
            "val_fpr": round(v_fpr, 4),
            "test_accuracy": round(t_acc, 4),
            "test_macro_f1": round(t_mf1, 4),
            "test_fpr": round(t_fpr, 4),
            "test_attack_recall": round(t_atk_rec, 4),
            "test_rare_recall": round(t_rare, 4),
        })

    # Choose optimal validation operating profiles (strictly no test leakage!)
    zero_miss = max(val_metrics, key=lambda r: (round(r["val_attack_recall"], 4), -r["val_fpr"]))
    balanced = max(val_metrics, key=lambda r: (r["val_macro_f1"], r["val_acc"]))
    low_fpr_candidates = [r for r in val_metrics if r["val_attack_recall"] >= 0.70] or val_metrics
    low_fpr = min(low_fpr_candidates, key=lambda r: (r["val_fpr"], -r["val_macro_f1"]))

    sweep_df = pd.DataFrame(sweep_rows)
    profile_map = {
        "zero_miss_edge": zero_miss["tau"],
        "balanced_default": balanced["tau"],
        "low_fpr_soc": low_fpr["tau"],
    }

    policies_out: Dict[str, Any] = {
        "version": "2.0.0",
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "benign_label": benign_label,
        "profiles": {},
    }
    for pname, ptau in profile_map.items():
        matched = sweep_df[sweep_df["attack_threshold"] == ptau].iloc[0].to_dict()
        policies_out["profiles"][pname] = {
            "attack_threshold": float(ptau),
            "test_accuracy": float(matched["test_accuracy"]),
            "test_macro_f1": float(matched["test_macro_f1"]),
            "test_fpr": float(matched["test_fpr"]),
            "test_attack_recall": float(matched["test_attack_recall"]),
            "test_rare_recall": float(matched["test_rare_recall"]),
        }

    os.makedirs(os.path.dirname(os.path.abspath(output_policy_path)), exist_ok=True)
    with open(output_policy_path, "w", encoding="utf-8") as f:
        json.dump(policies_out, f, indent=2)

    return sweep_df, policies_out
