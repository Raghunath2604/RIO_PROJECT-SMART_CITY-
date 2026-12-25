"""
unsw_loader.py
==============
Loader and preprocessing pipeline for the real UNSW-NB15 network intrusion
dataset (`UNSW_NB15_training-set.csv` / `UNSW_NB15_testing-set.csv`).

Aligns with the Phase-2 RIO specification: validates lightweight ML models,
feature selection (`Top 10/15/20` vs Full), quantization, non-linear federated
learning, and fog vs. cloud benchmarks on real multi-vector network flows
without needing an external raw CICIoT2023 mount.
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from .schema import sanitize_feature_matrix

UNSW_NUMERIC_FEATURES: List[str] = [
    "dur", "spkts", "dpkts", "sbytes", "dbytes", "rate", "sttl", "dttl",
    "sload", "dload", "sloss", "dloss", "sinpkt", "dinpkt", "sjit", "djit",
    "swin", "stcpb", "dtcpb", "dwin", "tcprtt", "synack", "ackdat",
    "smean", "dmean", "trans_depth", "response_body_len",
    "ct_srv_src", "ct_state_ttl", "ct_dst_ltm", "ct_src_dport_ltm",
    "ct_dst_sport_ltm", "ct_dst_src_ltm", "is_ftp_login", "ct_ftp_cmd",
    "ct_flw_http_mthd", "ct_src_ltm", "ct_srv_dst", "is_sm_ips_ports",
]

UNSW_CATEGORICAL_FEATURES: List[str] = ["proto", "service", "state"]
UNSW_ALL_FEATURES: List[str] = UNSW_NUMERIC_FEATURES + UNSW_CATEGORICAL_FEATURES


def find_unsw_files(data_dir: Optional[str] = None) -> Tuple[str, str]:
    """Locates UNSW-NB15 official training and testing CSV files on disk."""
    candidates = []
    if data_dir:
        candidates.append(data_dir)
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.extend([
        os.path.join(root_dir, "datasets", "unsw_nb15"),
        os.path.join(root_dir, "datasets"),
        os.path.join(root_dir, "real_data", "UNSW_NB15"),
        os.path.join(os.path.expanduser("~"), "Downloads"),
    ])

    for base in candidates:
        if not base or not os.path.isdir(base):
            continue
        tr = os.path.join(base, "UNSW_NB15_training-set.csv")
        te = os.path.join(base, "UNSW_NB15_testing-set.csv")
        if os.path.isfile(tr) and os.path.isfile(te):
            return tr, te

    raise FileNotFoundError(
        "Could not locate UNSW_NB15_training-set.csv and UNSW_NB15_testing-set.csv. "
        f"Searched: {candidates}"
    )


def _encode_categoricals(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    cat_cols: List[str],
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Dict[str, int]]]:
    """Fits integer ordinal maps on training categories only (zero test leakage)."""
    tr = train_df.copy()
    te = test_df.copy()
    mappings: Dict[str, Dict[str, int]] = {}
    for col in cat_cols:
        tr_vals = tr[col].astype(str).fillna("-")
        uniq = sorted(tr_vals.unique())
        cmap = {v: idx for idx, v in enumerate(uniq)}
        mappings[col] = cmap
        tr[col] = tr_vals.map(cmap).fillna(-1).astype(np.float32)
        te[col] = te[col].astype(str).fillna("-").map(cmap).fillna(-1).astype(np.float32)
    return tr, te, mappings


def _stratified_subsample(df: pd.DataFrame, target_col: str, max_rows: int, seed: int) -> pd.DataFrame:
    """Proportionally subsamples rows while keeping every class represented."""
    rng = np.random.default_rng(seed)
    ratio = max_rows / len(df)
    parts = []
    for _, grp in df.groupby(target_col):
        k = max(1, int(round(len(grp) * ratio)))
        idx = rng.choice(grp.index.to_numpy(), size=min(k, len(grp)), replace=False)
        parts.append(df.loc[idx])
    return pd.concat(parts, ignore_index=True).sample(frac=1.0, random_state=seed).reset_index(drop=True)


def load_unsw_nb15(
    data_dir: Optional[str] = None,
    max_train_rows: Optional[int] = None,
    max_test_rows: Optional[int] = None,
    seed: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, object]]:
    """Loads real UNSW-NB15 splits with leak-free categorical encoding and NaN/Inf sanitization.

    Returns:
        (train_df, test_df, metadata)
        Each DataFrame contains `UNSW_ALL_FEATURES` (42 numeric columns),
        `label_10` (attack category), `label_2` (0=Normal, 1=Attack), and `session_id`.
    """
    train_path, test_path = find_unsw_files(data_dir=data_dir)
    tr_raw = pd.read_csv(train_path)
    te_raw = pd.read_csv(test_path)

    tr_raw.columns = [c.strip() for c in tr_raw.columns]
    te_raw.columns = [c.strip() for c in te_raw.columns]

    if max_train_rows and max_train_rows < len(tr_raw):
        tr_raw = _stratified_subsample(tr_raw, "attack_cat", max_train_rows, seed)
    if max_test_rows and max_test_rows < len(te_raw):
        te_raw = _stratified_subsample(te_raw, "attack_cat", max_test_rows, seed)

    for df in (tr_raw, te_raw):
        df["label_10"] = df["attack_cat"].astype(str).str.strip()
        df["label_2"] = df["label"].astype(int)
        proto_col = df["proto"].astype(str) if "proto" in df.columns else "tcp"
        block_idx = (np.arange(len(df)) // 50).astype(str)
        df["session_id"] = proto_col + "_blk_" + block_idx

    tr_enc, te_enc, cat_maps = _encode_categoricals(tr_raw, te_raw, UNSW_CATEGORICAL_FEATURES)

    for tag, df in (("unsw_train", tr_enc), ("unsw_test", te_enc)):
        X_num = df[UNSW_ALL_FEATURES].values.astype(np.float64)
        X_clean, _ = sanitize_feature_matrix(X_num, context=tag)
        df[UNSW_ALL_FEATURES] = X_clean.astype(np.float32)

    keep_cols = UNSW_ALL_FEATURES + ["label_10", "label_2", "session_id"]
    meta = {
        "dataset": "UNSW-NB15",
        "train_path": train_path,
        "test_path": test_path,
        "n_train": len(tr_enc),
        "n_test": len(te_enc),
        "n_features": len(UNSW_ALL_FEATURES),
        "classes_10": sorted(tr_enc["label_10"].unique().tolist()),
        "categorical_mappings": {k: len(v) for k, v in cat_maps.items()},
    }
    return tr_enc[keep_cols].copy(), te_enc[keep_cols].copy(), meta
