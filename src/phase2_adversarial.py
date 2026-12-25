"""
src/phase2_adversarial.py
=========================
Adversarial Evasion Robustness & Defense Evaluation for Fog-IDS.
Applies bounded network-feasible perturbations to continuous standardized
flow features (leaving binary protocol flags untouched) and evaluates
defense recovery via z-score clipping/smoothing.
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence

import numpy as np
from sklearn.metrics import accuracy_score, f1_score


def perturb_continuous_features(
    X_scaled: np.ndarray,
    continuous_idx: Sequence[int],
    epsilon: float,
    seed: int = 42,
    attack_mask: np.ndarray | None = None,
) -> np.ndarray:
    """
    Applies bounded L-infinity sign-perturbation / evasion jitter ONLY to
    continuous features (rates, sizes, jitter, TTL, IAT) so protocol flags
    remain physically valid network flows.
    """
    if epsilon <= 0.0:
        return X_scaled.copy()
    rng = np.random.default_rng(seed)
    X_adv = X_scaled.copy()
    signs = rng.choice([-1.0, 1.0], size=(X_scaled.shape[0], len(continuous_idx)))
    delta = signs * epsilon
    if attack_mask is not None:
        delta = delta * attack_mask.reshape(-1, 1).astype(np.float64)
    X_adv[:, list(continuous_idx)] = X_scaled[:, list(continuous_idx)] + delta
    return X_adv


def smooth_and_clip_defense(X_scaled: np.ndarray, z_cap: float = 3.5, quant_step: float = 0.25) -> np.ndarray:
    """
    Lightweight zero-cost edge defense: clips extreme out-of-distribution z-scores
    and applies coarse feature squeezing (Xu et al.) to neutralize small evasion noise.
    """
    Xc = np.clip(X_scaled, -z_cap, z_cap)
    return np.round(Xc / quant_step) * quant_step


def evaluate_adversarial_suite(
    models: Dict[str, Any],
    X_test_scaled: np.ndarray,
    y_test: np.ndarray,
    continuous_idx: Sequence[int],
    benign_idx: int = 0,
    epsilons: Sequence[float] = (0.0, 0.05, 0.10, 0.20, 0.50),
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Evaluates accuracy, Macro-F1, and attack evasion rate with & without defense."""
    attack_mask = (y_test != benign_idx)
    rows: List[Dict[str, Any]] = []

    for eps in epsilons:
        X_adv = perturb_continuous_features(
            X_test_scaled, continuous_idx, epsilon=eps, seed=seed, attack_mask=attack_mask
        )
        X_def = smooth_and_clip_defense(X_adv)
        for name, est in models.items():
            preds_raw = est.predict(X_adv)
            preds_def = est.predict(X_def)

            acc_raw = float(accuracy_score(y_test, preds_raw))
            f1_raw = float(f1_score(y_test, preds_raw, average="macro", zero_division=0))
            evasion_raw = float(np.mean(preds_raw[attack_mask] == benign_idx)) if np.any(attack_mask) else 0.0

            acc_def = float(accuracy_score(y_test, preds_def))
            f1_def = float(f1_score(y_test, preds_def, average="macro", zero_division=0))
            evasion_def = float(np.mean(preds_def[attack_mask] == benign_idx)) if np.any(attack_mask) else 0.0

            rows.append({
                "model": name,
                "epsilon": float(eps),
                "acc_undefended": round(acc_raw, 4),
                "macro_f1_undefended": round(f1_raw, 4),
                "attack_evasion_rate": round(evasion_raw, 4),
                "acc_defended": round(acc_def, 4),
                "macro_f1_defended": round(f1_def, 4),
                "evasion_after_defense": round(evasion_def, 4),
            })
    return rows
