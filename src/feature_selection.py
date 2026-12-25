"""
feature_selection.py
====================
Feature selection and correlation ablation module (FR2 / RQ4).
Implements Pearson correlation-based redundant feature removal and
feature importance ranking to produce a reduced, ultra-lightweight feature subset.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from typing import List, Optional, Tuple
from .schema import FEATURES, sanitize_feature_matrix


def compute_correlation_filter(
    df: pd.DataFrame,
    threshold: float = 0.90,
    feature_cols: Optional[List[str]] = None,
) -> Tuple[List[str], List[str]]:
    """Identifies and drops highly collinear features above Pearson threshold.

    Returns:
        (kept_features, dropped_features)
    """
    cols = feature_cols or FEATURES
    X_num = df[cols].copy()
    corr_matrix = X_num.corr().abs()

    upper = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
    to_drop = [column for column in upper.columns if any(upper[column] > threshold)]
    kept = [f for f in cols if f not in to_drop]

    return kept, to_drop


def get_top_feature_importances(
    trained_model_dict: dict,
    top_k: int = 15,
    feature_cols: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Extracts top feature importances from tree-based or linear estimators."""
    cols = feature_cols or FEATURES
    estimator = trained_model_dict["estimator"]

    if hasattr(estimator, "feature_importances_"):
        importances = np.asarray(estimator.feature_importances_, dtype=np.float64)
    elif hasattr(estimator, "coef_"):
        importances = np.mean(np.abs(estimator.coef_), axis=0)
    else:
        return pd.DataFrame({"feature": cols, "importance": [1.0 / len(cols)] * len(cols)})

    norm = float(np.sum(importances)) or 1.0
    df_imp = (
        pd.DataFrame({"feature": cols, "importance": importances / norm})
        .sort_values("importance", ascending=False)
        .head(top_k)
        .reset_index(drop=True)
    )
    return df_imp


def rank_features_hybrid(
    train_df: pd.DataFrame,
    target_col: str,
    feature_cols: Optional[List[str]] = None,
    corr_threshold: float = 0.90,
    seed: int = 42,
) -> Tuple[pd.DataFrame, List[str]]:
    """Ranks features using training-only Pearson deduplication + LightGBM importance."""
    import lightgbm as lgb
    from sklearn.preprocessing import LabelEncoder

    cols = list(feature_cols or FEATURES)
    kept, dropped = compute_correlation_filter(train_df, threshold=corr_threshold, feature_cols=cols)

    X_tr = train_df[kept].values.astype(np.float32)
    X_tr, _ = sanitize_feature_matrix(X_tr, context="feature_selection/rank")
    y_tr = LabelEncoder().fit_transform(train_df[target_col].values)

    selector = lgb.LGBMClassifier(
        n_estimators=100,
        max_depth=7,
        num_leaves=31,
        learning_rate=0.1,
        class_weight="balanced",
        n_jobs=-1,
        verbosity=-1,
        random_state=seed,
    )
    selector.fit(X_tr, y_tr)
    raw_imp = np.asarray(selector.feature_importances_, dtype=np.float64)
    total_imp = float(np.sum(raw_imp)) or 1.0
    imp_map = {f: float(v / total_imp) for f, v in zip(kept, raw_imp)}

    rows = []
    for f in cols:
        rows.append({
            "feature": f,
            "pearson_kept": f in kept,
            "lgbm_importance_norm": imp_map.get(f, 0.0),
        })
    rank_df = (
        pd.DataFrame(rows)
        .sort_values(["pearson_kept", "lgbm_importance_norm"], ascending=[False, False])
        .reset_index(drop=True)
    )
    rank_df["rank"] = np.arange(1, len(rank_df) + 1)
    ordered_kept = [f for f in rank_df["feature"].tolist() if f in kept]
    return rank_df[["rank", "feature", "pearson_kept", "lgbm_importance_norm"]], ordered_kept
