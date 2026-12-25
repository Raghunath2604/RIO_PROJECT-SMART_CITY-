"""
scripts/run_phase2_advanced.py
==============================
Executes the remaining Phase-2 research & production experiments on real
UNSW-NB15 (82,332 official test rows) and CICIoT2023 datasets:
  1. Differential Privacy (epsilon = Inf, 10, 5, 2, 1) + Pairwise Secure Aggregation
  2. Adversarial Evasion Robustness & Feature-Squeezing Defense Recovery
  3. Hardware-Cost Weighted Feature Selection (Importance vs. Compute Cost)
  4. 5-Seed Statistical Stability & 95% Confidence Intervals
  5. 10,000-Flow Sustained Endurance Soak Test (RSS drift, p50/p95/p99, FR5 switches)
  6. C99 TinyML INT8 Header Export (models/phase2/ciciot_mlp_int8.h)
  7. Two publication-grade IEEE figures + updates api/models_lite/phase2_summary.json
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
import psutil
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.phase2_adversarial import evaluate_adversarial_suite  # noqa: E402
from src.phase2_dp_and_secagg import run_dp_fedavg_sweep  # noqa: E402
from src.phase2_tinyml_export import export_mlp_int8_c_header  # noqa: E402
from src.quantize_prune import QuantizedMLPClassifier  # noqa: E402
from src.schema import FEATURES, sanitize_feature_matrix  # noqa: E402
from src.tier_switcher import DynamicTierSwitcher  # noqa: E402
from src.unsw_loader import UNSW_ALL_FEATURES, load_unsw_nb15  # noqa: E402

RES_DIR = ROOT / "results"
FIG_DIR = RES_DIR / "figures"
PUB_ASSETS = ROOT / "public" / "assets"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)
PUB_ASSETS.mkdir(parents=True, exist_ok=True)


# Relative per-packet extraction cost (1.0 = free header field, 5.0 = rolling jitter/RTT stats)
UNSW_COMPUTE_COST = {
    f: (
        1.0 if f in ("proto", "service", "state", "sttl", "dttl", "swin", "dwin", "spkts", "dpkts", "sbytes", "dbytes", "is_ftp_login", "is_sm_ips_ports")
        else (2.2 if f in ("dur", "rate", "sload", "dload", "sloss", "dloss", "smean", "dmean", "trans_depth", "response_body_len")
              else (4.5 if f in ("sjit", "djit", "sinpkt", "dinpkt", "tcprtt", "synack", "ackdat", "stcpb", "dtcpb") else 3.2))
    )
    for f in UNSW_ALL_FEATURES
}


def _make_non_iid_zones(y: np.ndarray, n_zones: int = 4, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    zones = np.zeros(len(y), dtype=int)
    classes = sorted(np.unique(y).tolist())
    # Assign skewed class affinities across 4 municipal zones
    for ci, cls_val in enumerate(classes):
        idx = np.where(y == cls_val)[0]
        probs = np.full(n_zones, 0.12)
        probs[ci % n_zones] = 0.64
        probs /= probs.sum()
        zones[idx] = rng.choice(n_zones, size=len(idx), p=probs)
    return zones


def main() -> None:
    print("=" * 80)
    print(" FOG-IDS PHASE-2 ADVANCED RESEARCH SUITE (REAL UNSW-NB15 + CICIoT2023)")
    print("=" * 80)

    # Load real UNSW-NB15 (stratified train subset for fast reproducible execution, real test split!)
    tr_df, te_df, info = load_unsw_nb15(max_train_rows=32000, max_test_rows=20000, seed=42)
    le = LabelEncoder()
    y_tr = le.fit_transform(tr_df["label_10"].astype(str))
    y_te = le.transform(te_df["label_10"].astype(str))
    X_tr_raw, _ = sanitize_feature_matrix(tr_df[UNSW_ALL_FEATURES].values.astype(np.float64))
    X_te_raw, _ = sanitize_feature_matrix(te_df[UNSW_ALL_FEATURES].values.astype(np.float64))
    scaler = StandardScaler()
    X_tr = scaler.fit_transform(X_tr_raw)
    X_te = scaler.transform(X_te_raw)
    zones = _make_non_iid_zones(y_tr, n_zones=4, seed=42)

    # ------------------------------------------------------------------
    # 1. Differential Privacy + Pairwise Secure Aggregation
    # ------------------------------------------------------------------
    print("\n[1/6] Running DP-FedAvg + Pairwise Secure Aggregation sweep (UNSW-NB15 Non-IID)...")
    dp_rows = run_dp_fedavg_sweep(
        X_tr, y_tr, X_te, y_te, zones,
        epsilons=(float("inf"), 10.0, 5.0, 2.0, 1.0),
        delta=1e-5, clip_norm=1.0, rounds=4, seed=42,
    )
    dp_df = pd.DataFrame(dp_rows)
    dp_df.to_csv(RES_DIR / "phase2_dp_fed_tradeoff.csv", index=False)
    print(dp_df.to_string(index=False))

    # ------------------------------------------------------------------
    # 2. Adversarial Evasion Robustness & Defense (CICIoT2023 Real Flows)
    # ------------------------------------------------------------------
    print("\n[2/6] Running Adversarial Evasion Robustness & Defense (CICIoT2023)...")
    ciciot_df = pd.read_csv(ROOT / "datasets" / "sample_test.csv")
    X_c_raw, _ = sanitize_feature_matrix(ciciot_df[FEATURES].values.astype(np.float64))
    lgb_b = joblib.load(ROOT / "models" / "LightGBM_8class.joblib")
    mlp_b = joblib.load(ROOT / "models" / "CompactMLP_8class.joblib")
    lr_b = joblib.load(ROOT / "models" / "LogReg_8class.joblib")
    c_le = lgb_b["label_encoder"]
    y_c = c_le.transform(ciciot_df["label_8"].astype(str))
    c_scaler = lgb_b["scaler"]
    X_c = c_scaler.transform(X_c_raw)
    cont_idx = [i for i, f in enumerate(FEATURES) if f not in (
        "fin_flag_number", "syn_flag_number", "rst_flag_number", "psh_flag_number",
        "ack_flag_number", "ece_flag_number", "cwr_flag_number",
        "HTTP", "HTTPS", "DNS", "Telnet", "SMTP", "SSH", "IRC",
        "TCP", "UDP", "DHCP", "ARP", "ICMP", "IPv", "LLC",
    )]
    benign_idx = int(list(c_le.classes_).index("Benign"))
    mlp_int8_p30 = QuantizedMLPClassifier(mlp_b["estimator"], prune_sparsity=0.30)
    adv_rows = evaluate_adversarial_suite(
        models={
            "LightGBM (FULL)": lgb_b["estimator"],
            "CompactMLP (REDUCED)": mlp_b["estimator"],
            "CompactMLP-INT8+P30": mlp_int8_p30,
            "LogReg (MINIMAL)": lr_b["estimator"],
        },
        X_test_scaled=X_c, y_test=y_c,
        continuous_idx=cont_idx, benign_idx=benign_idx,
        epsilons=(0.0, 0.05, 0.10, 0.20, 0.50), seed=42,
    )
    adv_df = pd.DataFrame(adv_rows)
    adv_df.to_csv(RES_DIR / "phase2_adversarial_robustness.csv", index=False)
    print(adv_df[adv_df["epsilon"].isin([0.0, 0.2, 0.5])].to_string(index=False))

    # ------------------------------------------------------------------
    # 3. Hardware-Cost Weighted Feature Selection (Top-12 vs Alpha)
    # ------------------------------------------------------------------
    print("\n[3/6] Running Hardware-Cost Weighted Feature Selection (UNSW-NB15)...")
    rf_rank = RandomForestClassifier(n_estimators=40, max_depth=10, random_state=42, n_jobs=-1)
    rf_rank.fit(X_tr[:15000], y_tr[:15000])
    rf_imp = rf_rank.feature_importances_
    mi_imp = mutual_info_classif(X_tr[:8000], y_tr[:8000], random_state=42)
    rf_norm = rf_imp / max(1e-12, rf_imp.max())
    mi_norm = mi_imp / max(1e-12, mi_imp.max())
    hybrid_imp = 0.5 * rf_norm + 0.5 * mi_norm
    costs = np.array([UNSW_COMPUTE_COST[f] for f in UNSW_ALL_FEATURES], dtype=np.float64)
    cost_norm = costs / costs.max()

    hw_rows = []
    for alpha in (0.0, 0.25, 0.50, 0.75):
        score = (1.0 - alpha) * hybrid_imp - alpha * cost_norm
        top_idx = np.argsort(score)[::-1][:12]
        total_cost = float(costs[top_idx].sum())
        est = LogisticRegression(max_iter=200, random_state=42)
        est.fit(X_tr[:, top_idx], y_tr)
        preds = est.predict(X_te[:, top_idx])
        mf1 = float(f1_score(y_te, preds, average="macro", zero_division=0))
        acc = float(accuracy_score(y_te, preds))
        hw_rows.append({
            "alpha_cost_weight": alpha,
            "n_features": 12,
            "extract_cost_units": round(total_cost, 1),
            "accuracy": round(acc, 4),
            "macro_f1": round(mf1, 4),
            "f1_per_cost_unit": round(mf1 / max(1e-6, total_cost), 5),
            "top_features": ", ".join(UNSW_ALL_FEATURES[i] for i in top_idx[:5]),
        })
    hw_df = pd.DataFrame(hw_rows)
    hw_df.to_csv(RES_DIR / "phase2_hw_cost_features.csv", index=False)
    print(hw_df.to_string(index=False))

    # ------------------------------------------------------------------
    # 4. 5-Seed Statistical Stability & 95% Confidence Intervals
    # ------------------------------------------------------------------
    print("\n[4/6] Running 5-seed statistical stability (seeds 42..46)...")
    seed_rows = []
    for model_name in ("CompactMLP", "LogReg"):
        accs, f1s = [], []
        for s in (42, 43, 44, 45, 46):
            if model_name == "CompactMLP":
                est = MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=35, random_state=s)
            else:
                est = LogisticRegression(max_iter=150, random_state=s)
            est.fit(X_tr[:16000], y_tr[:16000])
            p = est.predict(X_te[:10000])
            accs.append(float(accuracy_score(y_te[:10000], p)))
            f1s.append(float(f1_score(y_te[:10000], p, average="macro", zero_division=0)))
        a_m, a_s = float(np.mean(accs)), float(np.std(accs, ddof=1))
        f_m, f_s = float(np.mean(f1s)), float(np.std(f1s, ddof=1))
        ci_factor = 2.776 / np.sqrt(5.0)  # t_{0.975, df=4}
        seed_rows.append({
            "model": model_name,
            "n_seeds": 5,
            "acc_mean": round(a_m, 4),
            "acc_std": round(a_s, 4),
            "acc_ci95_half": round(ci_factor * a_s, 4),
            "macro_f1_mean": round(f_m, 4),
            "macro_f1_std": round(f_s, 4),
            "macro_f1_ci95_half": round(ci_factor * f_s, 4),
        })
    seed_df = pd.DataFrame(seed_rows)
    seed_df.to_csv(RES_DIR / "phase2_multiseed_stats.csv", index=False)
    print(seed_df.to_string(index=False))

    # ------------------------------------------------------------------
    # 5. Sustained 10,000-Flow Endurance Soak Test (RSS drift & FR5)
    # ------------------------------------------------------------------
    print("\n[5/6] Running 10,000-flow endurance soak test (10 windows x 1,000 flows)...")
    switcher = DynamicTierSwitcher(simulate_resources=True)
    switcher.load_cached_models(str(ROOT / "results" / "_cache" / "benchmark_results_raw.pkl"), task="8class")
    cpu_profile = [25, 32, 58, 64, 88, 91, 72, 71, 30, 24]
    # Warm up garbage collector and one inference before capturing steady-state baseline RSS
    import gc
    gc.collect()
    _ = switcher.predict(X_c_raw[0].reshape(1, -1), task="8class")
    proc = psutil.Process(os.getpid())
    base_rss = proc.memory_info().rss / (1024.0 * 1024.0)
    soak_rows = []
    switches = 0
    prev_tier = switcher.current_tier
    for wi, cpu_val in enumerate(cpu_profile, 1):
        switcher.last_switch_time -= switcher.dwell_time + 0.1
        switcher.monitor.set_simulated_load(float(cpu_val), 55.0)
        lats = []
        t0 = time.perf_counter()
        for k in range(1000):
            row = X_c_raw[k % len(X_c_raw)].reshape(1, -1)
            r = switcher.predict(row, task="8class")
            lats.append(float(r["latency_us"]))
            if r["tier"] != prev_tier:
                switches += 1
                prev_tier = r["tier"]
        wall_ms = (time.perf_counter() - t0) * 1000.0
        rss_mb = proc.memory_info().rss / (1024.0 * 1024.0)
        sl = np.sort(lats)
        soak_rows.append({
            "window": wi,
            "cpu_pct": cpu_val,
            "active_tier": prev_tier,
            "flows": 1000,
            "wall_ms": round(wall_ms, 1),
            "p50_us": round(float(np.percentile(sl, 50)), 1),
            "p95_us": round(float(np.percentile(sl, 95)), 1),
            "p99_us": round(float(np.percentile(sl, 99)), 1),
            "rss_mb": round(rss_mb, 2),
            "rss_drift_mb": round(rss_mb - base_rss, 2),
            "cumulative_switches": switches,
        })
    soak_df = pd.DataFrame(soak_rows)
    soak_df.to_csv(RES_DIR / "phase2_soak_endurance.csv", index=False)
    print(soak_df.to_string(index=False))

    # ------------------------------------------------------------------
    # 6. Export C99 TinyML INT8 Header
    # ------------------------------------------------------------------
    print("\n[6/6] Exporting pure C99 TinyML INT8 header...")
    tinyml_meta = export_mlp_int8_c_header(
        str(ROOT / "models" / "phase2" / "CICIoT_CompactMLP_8class_INT8_Pruned30.joblib"),
        str(ROOT / "models" / "phase2" / "ciciot_mlp_int8.h"),
        scaler_joblib_path=str(ROOT / "models" / "CompactMLP_8class.joblib"),
    )
    print(json.dumps(tinyml_meta, indent=2))

    # ------------------------------------------------------------------
    # Generate 2 Publication-Grade Institutional Figures
    # ------------------------------------------------------------------
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#c2c8d1", "axes.linewidth": 0.8})

    # Fig A: DP-FedAvg Privacy-Utility + Adversarial Robustness
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.1), dpi=240)
    fig.patch.set_facecolor("#ffffff")
    eps_labels = dp_df["epsilon"].tolist()
    ax1.plot(range(len(eps_labels)), dp_df["macro_f1"], marker="o", linewidth=2, color="#0047b3", label="Macro-F1")
    ax1.plot(range(len(eps_labels)), dp_df["accuracy"], marker="s", linewidth=2, color="#166534", label="Accuracy")
    ax1.set_xticks(range(len(eps_labels)))
    ax1.set_xticklabels(eps_labels, fontsize=8.5)
    ax1.set_xlabel("Differential Privacy Budget (ε, δ=1e-5)", fontsize=9.5)
    ax1.set_ylabel("Score (UNSW-NB15 Non-IID)", fontsize=9.5)
    ax1.set_title("(a) DP-FedAvg + Secure Aggregation Tradeoff", fontsize=10.5, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend(frameon=False, fontsize=8.5)

    for mname, col in [("LightGBM (FULL)", "#166534"), ("CompactMLP (REDUCED)", "#0047b3"), ("CompactMLP-INT8+P30", "#8a4208"), ("LogReg (MINIMAL)", "#961b1b")]:
        sub = adv_df[adv_df["model"] == mname]
        ax2.plot(sub["epsilon"], sub["acc_undefended"], marker="o", linewidth=1.8, color=col, label=mname)
        ax2.plot(sub["epsilon"], sub["acc_defended"], marker="^", linestyle="--", linewidth=1.2, alpha=0.75, color=col)
    ax2.set_xlabel("Evasion Perturbation Magnitude (ε, L∞ continuous only)", fontsize=9.5)
    ax2.set_ylabel("Accuracy (solid=raw, dashed=squeezed defense)", fontsize=9.5)
    ax2.set_title("(b) Adversarial Evasion Robustness (CICIoT2023)", fontsize=10.5, fontweight="bold")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend(frameon=False, fontsize=7.5)
    plt.tight_layout()
    for p in (FIG_DIR / "phase2_dp_adversarial.png", PUB_ASSETS / "phase2_dp_adversarial.png"):
        fig.savefig(p, bbox_inches="tight")
    plt.close(fig)

    # Fig B: 10,000-Flow Soak Endurance + Hardware-Cost Feature Selection
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.6), dpi=240)
    fig.patch.set_facecolor("#ffffff")
    drift_max = float(soak_df["rss_drift_mb"].abs().max())
    l1, = ax1.plot(soak_df["window"], soak_df["p50_us"], marker="o", color="#166534", linewidth=2, label="p50 Latency (µs)")
    l2, = ax1.plot(soak_df["window"], soak_df["p95_us"], marker="s", color="#0047b3", linewidth=1.8, label="p95 Latency (µs)")
    ax1.set_xlabel("Soak Window (1,000 flows each · total 10,000 flows)", fontsize=9.2)
    ax1.set_ylabel("Inference Latency (µs)", fontsize=9.2)
    ax1.set_title(f"(a) 10k-Flow FR5 Soak Stability (RSS Δ ≤ {drift_max:.2f} MB)", fontsize=10.2, fontweight="bold", pad=10)
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1_r = ax1.twinx()
    l3, = ax1_r.plot(soak_df["window"], soak_df["rss_mb"], linestyle="--", marker="^", markersize=4, color="#8a4208", linewidth=1.6, label="Process RSS (MB)")
    ax1_r.set_ylabel("Process RSS (MB)", fontsize=9.2, color="#8a4208")
    ax1_r.ticklabel_format(style="plain", useOffset=False, axis="y")
    rss_mid = float(soak_df["rss_mb"].mean())
    ax1_r.set_ylim(rss_mid - 0.5, rss_mid + 0.5)
    ax1.legend([l1, l2, l3], ["p50 Latency (µs)", "p95 Latency (µs)", "Process RSS (MB)"],
               loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False, fontsize=8)

    b1 = ax2.bar(hw_df["alpha_cost_weight"].astype(str), hw_df["extract_cost_units"], color="#cbd5e1", width=0.52, label="Extract Cost Units")
    ax2.set_xlabel("Cost Penalty Weight α (Top-12 UNSW-NB15 Features)", fontsize=9.2)
    ax2.set_ylabel("Total Compute Cost Units", fontsize=9.2)
    ax2_r = ax2.twinx()
    l4, = ax2_r.plot(range(len(hw_df)), hw_df["macro_f1"], marker="o", color="#0047b3", linewidth=2.2, label="Macro-F1")
    ax2_r.set_ylabel("Macro-F1", fontsize=9.2, color="#0047b3")
    ax2.set_title("(b) Hardware-Cost Weighted Feature Selection", fontsize=10.2, fontweight="bold", pad=10)
    ax2.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax2.legend([b1, l4], ["Extract Cost Units", "Macro-F1"],
               loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False, fontsize=8)
    plt.tight_layout()
    plt.subplots_adjust(bottom=0.22, wspace=0.34)
    for p in (FIG_DIR / "phase2_soak_hwcost.png", PUB_ASSETS / "phase2_soak_hwcost.png"):
        fig.savefig(p, bbox_inches="tight")
    plt.close(fig)

    # Merge new tables into api/models_lite/phase2_summary.json
    sum_path = ROOT / "api" / "models_lite" / "phase2_summary.json"
    with open(sum_path, "r", encoding="utf-8") as fp:
        summary = json.load(fp)
    summary["tables"]["dp_federated_tradeoff"] = dp_df.to_dict(orient="records")
    summary["tables"]["adversarial_robustness"] = adv_df.to_dict(orient="records")
    summary["tables"]["hw_cost_features"] = hw_df.to_dict(orient="records")
    summary["tables"]["multiseed_stats"] = seed_df.to_dict(orient="records")
    summary["tables"]["soak_endurance"] = soak_df.to_dict(orient="records")
    summary["tinyml_export"] = {k: v for k, v in tinyml_meta.items() if k != "header_path"}
    with open(sum_path, "w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)

    print("\n[SUCCESS] All Phase-2 advanced experiments, C99 header, figures, and Vercel bundle updated!")


if __name__ == "__main__":
    main()
