"""
quantize_prune.py
=================
Phase-2 Model Compression Module:
  1. Symmetric INT8 Weight Quantization & Magnitude Weight Pruning for
     scikit-learn MLPClassifier & LogisticRegression (NumPy lightweight edge engine).
  2. Native PyTorch Dynamic INT8 Quantization (`torch.ao.quantization.quantize_dynamic`)
     mirroring exact trained MLP weights into `qint8` Linear layers.
  3. LightGBM Iteration/Tree Pruning & Shallow Random Forest Ablation helpers.
  4. Unified False Positive Rate (FPR) & byte-footprint calculation.
"""

from __future__ import annotations

import copy
import io
import pickle
import zlib
from typing import Any, List, Optional, Sequence, Tuple

import numpy as np


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exps = np.exp(np.clip(shifted, -50.0, 50.0))
    return exps / np.sum(exps, axis=1, keepdims=True)


def _sigmoid(logits: np.ndarray) -> np.ndarray:
    z = np.clip(logits, -50.0, 50.0)
    p1 = 1.0 / (1.0 + np.exp(-z))
    if p1.shape[1] == 1:
        return np.hstack([1.0 - p1, p1])
    return p1


def apply_magnitude_pruning(
    matrices: Sequence[np.ndarray],
    sparsity: float = 0.0,
) -> Tuple[List[np.ndarray], float]:
    """Zeroes out the lowest-magnitude weights globally across layers."""
    if sparsity <= 0.0:
        return [np.array(w, dtype=np.float32, copy=True) for w in matrices], 0.0
    if sparsity >= 1.0:
        raise ValueError("sparsity must be in [0.0, 1.0).")

    flat_abs = np.concatenate([np.abs(w).ravel() for w in matrices])
    thresh = float(np.quantile(flat_abs, sparsity))
    pruned: List[np.ndarray] = []
    zero_count = 0
    total_count = 0
    for w in matrices:
        w_p = np.where(np.abs(w) <= thresh, 0.0, w).astype(np.float32)
        zero_count += int(np.sum(w_p == 0.0))
        total_count += int(w_p.size)
        pruned.append(w_p)
    actual_sparsity = zero_count / max(1, total_count)
    return pruned, actual_sparsity


def _quantize_matrix_int8(w: np.ndarray) -> Tuple[np.ndarray, np.float32]:
    max_abs = float(np.max(np.abs(w)))
    if max_abs < 1e-12:
        return np.zeros_like(w, dtype=np.int8), np.float32(1.0)
    scale = np.float32(max_abs / 127.0)
    q = np.clip(np.round(w / scale), -127, 127).astype(np.int8)
    return q, scale


class QuantizedMLPClassifier:
    """Drop-in scikit-learn-compatible INT8 quantized (+ optionally pruned) MLP inference engine."""

    def __init__(
        self,
        mlp_estimator: Any,
        prune_sparsity: float = 0.0,
        activation: Optional[str] = None,
    ):
        self.activation = activation or getattr(mlp_estimator, "activation", "relu")
        self.out_activation = getattr(mlp_estimator, "out_activation_", "softmax")
        self.classes_ = np.asarray(mlp_estimator.classes_)

        pruned_weights, self.actual_sparsity = apply_magnitude_pruning(
            mlp_estimator.coefs_, sparsity=prune_sparsity
        )
        self.q_weights: List[np.ndarray] = []
        self.scales: List[np.float32] = []
        self.biases_f16: List[np.ndarray] = []

        for w, b in zip(pruned_weights, mlp_estimator.intercepts_):
            qw, sc = _quantize_matrix_int8(w)
            self.q_weights.append(qw)
            self.scales.append(sc)
            self.biases_f16.append(np.asarray(b, dtype=np.float16))

        # Precompute float32 dequantized mirrors for zero-allocation single-row inference
        self._w_eval = [qw.astype(np.float32) * sc for qw, sc in zip(self.q_weights, self.scales)]
        self._b_eval = [b.astype(np.float32) for b in self.biases_f16]

    def _activate(self, x: np.ndarray) -> np.ndarray:
        if self.activation == "relu":
            return np.maximum(x, 0.0)
        if self.activation == "tanh":
            return np.tanh(x)
        if self.activation == "logistic":
            return 1.0 / (1.0 + np.exp(-np.clip(x, -50.0, 50.0)))
        return x

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        h = np.asarray(X, dtype=np.float32)
        n_layers = len(self._w_eval)
        for idx, (w, b) in enumerate(zip(self._w_eval, self._b_eval)):
            h = h @ w + b
            if idx < n_layers - 1:
                h = self._activate(h)
        if self.out_activation == "logistic":
            return _sigmoid(h)
        return _softmax(h)

    def predict(self, X: np.ndarray) -> np.ndarray:
        probs = self.predict_proba(X)
        return self.classes_[np.argmax(probs, axis=1)]

    def packed_payload_bytes(self) -> int:
        """Exact zlib-compressed INT8 payload size in bytes (deployment footprint)."""
        payload = pickle.dumps(
            {
                "q_weights": self.q_weights,
                "scales": self.scales,
                "biases_f16": self.biases_f16,
                "classes": self.classes_,
                "activation": self.activation,
                "out_activation": self.out_activation,
            }
        )
        return len(zlib.compress(payload, level=9))


class PyTorchQuantizedMLP:
    """Native PyTorch `torch.ao.quantization.quantize_dynamic(..., qint8)` wrapper."""

    def __init__(self, mlp_estimator: Any):
        import torch
        import torch.nn as nn

        self._torch = torch
        self.classes_ = np.asarray(mlp_estimator.classes_)
        self.out_activation = getattr(mlp_estimator, "out_activation_", "softmax")
        layers: List[Any] = []
        n_layers = len(mlp_estimator.coefs_)
        for idx, (w, b) in enumerate(zip(mlp_estimator.coefs_, mlp_estimator.intercepts_)):
            lin = nn.Linear(w.shape[0], w.shape[1])
            with torch.no_grad():
                lin.weight.copy_(torch.from_numpy(w.T.astype(np.float32)))
                lin.bias.copy_(torch.from_numpy(b.astype(np.float32)))
            layers.append(lin)
            if idx < n_layers - 1:
                layers.append(nn.ReLU())

        fp32_net = nn.Sequential(*layers).eval()
        self.q_net = torch.ao.quantization.quantize_dynamic(
            fp32_net, {nn.Linear}, dtype=torch.qint8
        ).eval()

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        torch = self._torch
        x_t = torch.from_numpy(np.asarray(X, dtype=np.float32))
        with torch.inference_mode():
            logits = self.q_net(x_t).numpy()
        if self.out_activation == "logistic":
            return _sigmoid(logits)
        return _softmax(logits)

    def predict(self, X: np.ndarray) -> np.ndarray:
        probs = self.predict_proba(X)
        return self.classes_[np.argmax(probs, axis=1)]

    def state_dict_bytes(self) -> int:
        buf = io.BytesIO()
        self._torch.save(self.q_net.state_dict(), buf)
        return len(buf.getvalue())


class QuantizedLinearClassifier:
    """Symmetric INT8 quantized linear classifier wrapping LogisticRegression."""

    def __init__(self, lr_estimator: Any):
        self.classes_ = np.asarray(lr_estimator.classes_)
        w = np.asarray(lr_estimator.coef_, dtype=np.float32)
        b = np.asarray(lr_estimator.intercept_, dtype=np.float32)
        self.qw, self.scale = _quantize_matrix_int8(w)
        self.bias_f16 = b.astype(np.float16)
        self._w_eval = (self.qw.astype(np.float32) * self.scale).T
        self._b_eval = self.bias_f16.astype(np.float32)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        logits = np.asarray(X, dtype=np.float32) @ self._w_eval + self._b_eval
        if logits.shape[1] == 1:
            return _sigmoid(logits)
        return _softmax(logits)

    def predict(self, X: np.ndarray) -> np.ndarray:
        probs = self.predict_proba(X)
        return self.classes_[np.argmax(probs, axis=1)]

    def packed_payload_bytes(self) -> int:
        payload = pickle.dumps({"qw": self.qw, "scale": self.scale, "b": self.bias_f16, "c": self.classes_})
        return len(zlib.compress(payload, level=9))


class PrunedLGBMWrapper:
    """Evaluates LightGBM tree-iteration pruning (`num_iteration`) with real booster truncation."""

    def __init__(self, lgbm_estimator: Any, num_iteration: int):
        self.estimator = copy.deepcopy(lgbm_estimator)
        self.num_iteration = int(num_iteration)
        self.classes_ = np.asarray(getattr(lgbm_estimator, "classes_", []))
        try:
            booster_str = self.estimator.booster_.model_to_string(num_iteration=self.num_iteration)
            self._compressed_bytes = len(zlib.compress(booster_str.encode("utf-8"), level=9))
        except Exception:
            self._compressed_bytes = 0

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.estimator.predict(X, num_iteration=self.num_iteration)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.estimator.predict_proba(X, num_iteration=self.num_iteration)

    def packed_payload_bytes(self) -> int:
        if self._compressed_bytes > 0:
            return self._compressed_bytes
        buf = io.BytesIO()
        pickle.dump(self.estimator, buf)
        return len(zlib.compress(buf.getvalue(), level=9))


def compute_false_positive_rate(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    benign_label: Any = "Benign",
) -> float:
    """Computes binary intrusion False Positive Rate: FP / (FP + TN) vs benign traffic."""
    y_t = np.asarray(y_true)
    y_p = np.asarray(y_pred)
    is_benign_true = y_t == benign_label
    is_benign_pred = y_p == benign_label
    tn = int(np.sum(is_benign_true & is_benign_pred))
    fp = int(np.sum(is_benign_true & (~is_benign_pred)))
    denom = fp + tn
    return float(fp / denom) if denom > 0 else 0.0
