# Fog-IDS Phase-2 Empirical Research & Simulation Report

## Executive Summary (Directly Measured Benchmarks)
- **Fog vs. Cloud Speedup (`Fog-Pi4-Sim-256MB / CompactMLP-INT8` vs `Cloud-Baseline-WAN`):** **37.5x lower latency** (4.96 ms vs 186.13 ms mean RTT+inference) and **119.7x lower energy** (28.76 J vs 3443.37 J per 1,000 flows) while fitting within the 256 MB RAM cap (`153.5 MB` RSS).
- **Cross-Dataset Real Evaluation (`UNSW-NB15` Official Split):** Validated across `82,332` real unseen network flows covering DoS, Backdoor, Exploits, Fuzzers, Generic, Reconnaissance, Shellcode, Worms, Analysis, and Normal traffic.
- **Signed Phase-2 Compressed Artifacts (`models/phase2/`):** Exported quantized INT8 and Top-15 pruned artifacts verified with SHA-256 checksums.

## 1. OS-Isolated Fog Hardware Simulation vs. Cloud WAN Baseline
| profile            | model_mode      | active_model_used   |   accuracy |    fpr |   latency_p50_ms |   latency_p95_ms |   rss_peak_mb | within_ram_budget   |   energy_j_per_1k_flows |
|:-------------------|:----------------|:--------------------|-----------:|-------:|-----------------:|-----------------:|--------------:|:--------------------|------------------------:|
| Cloud-Baseline-WAN | LightGBM        | LightGBM            |     0.9867 | 0.1818 |         183.944  |         233.013  |        157.54 | True                |                 3443.37 |
| Fog-Native-Host    | LightGBM        | LightGBM            |     0.9867 | 0.1818 |          22.372  |          51.9927 |        157.41 | True                |                  543.69 |
| Fog-Pi4-Sim-256MB  | LightGBM        | LightGBM            |     0.9867 | 0.1818 |          21.7784 |          38.8123 |        153.15 | True                |                  146.29 |
| Fog-Pi4-Sim-256MB  | CompactMLP      | CompactMLP          |     1      | 0      |           7.48   |          14.7185 |        153.51 | True                |                   59.06 |
| Fog-Pi4-Sim-256MB  | CompactMLP-INT8 | CompactMLP-INT8     |     1      | 0      |           4.0763 |           8.5498 |        153.48 | True                |                   28.76 |
| Fog-Pi4-Sim-256MB  | RandomForest    | RandomForest        |     0.5133 | 1      |         307.57   |         438.63   |        212.55 | True                |                 1884.14 |
| Fog-Pi4-Sim-256MB  | FR5-Adaptive    | MINIMAL (LogReg)    |     1      | 0      |          13.5627 |          23.9135 |        158.4  | True                |                  105.82 |
| Fog-DDoS-Exhausted | CompactMLP-INT8 | CompactMLP-INT8     |     1      | 0      |           6.3901 |          13.3848 |        154.05 | False               |                   44.09 |
| Fog-DDoS-Exhausted | LogReg-INT8     | LogReg-INT8         |     1      | 0      |           4.1376 |           6.7483 |        155.18 | False               |                   28.97 |
| Fog-DDoS-Exhausted | FR5-Adaptive    | MINIMAL (LogReg)    |     1      | 0      |          11.3743 |          20.0417 |        158.1  | False               |                   79.87 |

![Cloud vs Fog](figures/phase2_cloud_vs_fog.png)

## 2. Feature-Selection Ablation (Full-42 -> Top-20 / Top-15 / Top-10 on UNSW-NB15)
| feature_set   |   n_features | model                     |   accuracy |   macro_f1 |    fpr |   size_kb |   streaming_us |
|:--------------|-------------:|:--------------------------|-----------:|-----------:|-------:|----------:|---------------:|
| Full-42       |           42 | LightGBM                  |     0.7016 |     0.4994 | 0.3526 |   1509.96 |        1682.91 |
| Full-42       |           42 | CompactMLP (64,32)        |     0.7183 |     0.3544 | 0.3069 |     63.06 |         943.24 |
| Full-42       |           42 | CompactMLP-Tuned (128,64) |     0.7079 |     0.3564 | 0.3451 |    164.4  |         934.94 |
| Full-42       |           42 | ShallowRF (40x8)          |     0.6498 |     0.4095 | 0.4238 |    579.23 |       14557.8  |
| Full-42       |           42 | LogReg                    |     0.6754 |     0.3263 | 0.3796 |      5.21 |         243.63 |
| Top-20        |           20 | LightGBM                  |     0.6929 |     0.4932 | 0.3622 |   1500.02 |        1215.81 |
| Top-20        |           20 | CompactMLP (64,32)        |     0.698  |     0.3329 | 0.3381 |     47.08 |        1035.11 |
| Top-20        |           20 | CompactMLP-Tuned (128,64) |     0.7188 |     0.3372 | 0.2812 |    132.78 |        1012.13 |
| Top-20        |           20 | ShallowRF (40x8)          |     0.6467 |     0.3957 | 0.4319 |    692.83 |       13537.1  |
| Top-20        |           20 | LogReg                    |     0.6045 |     0.2814 | 0.4342 |      3.1  |         263.17 |
| Top-15        |           15 | LightGBM                  |     0.6899 |     0.4818 | 0.3711 |   1493.48 |        3072.77 |
| Top-15        |           15 | CompactMLP (64,32)        |     0.6342 |     0.3001 | 0.3753 |     43.01 |         901.15 |
| Top-15        |           15 | CompactMLP-Tuned (128,64) |     0.6555 |     0.3322 | 0.349  |    126.07 |         922.72 |
| Top-15        |           15 | ShallowRF (40x8)          |     0.6248 |     0.3906 | 0.4764 |    725.41 |       14251.2  |
| Top-15        |           15 | LogReg                    |     0.5892 |     0.2686 | 0.4043 |      2.59 |         322.89 |
| Top-10        |           10 | LightGBM                  |     0.6597 |     0.4569 | 0.4116 |   1479.13 |        1653.18 |
| Top-10        |           10 | CompactMLP (64,32)        |     0.6331 |     0.2863 | 0.3222 |     39.87 |        1025.04 |
| Top-10        |           10 | CompactMLP-Tuned (128,64) |     0.5973 |     0.2696 | 0.4253 |    119.05 |         920.72 |
| Top-10        |           10 | ShallowRF (40x8)          |     0.5986 |     0.3744 | 0.493  |    760.22 |       14607.7  |
| Top-10        |           10 | LogReg                    |     0.5332 |     0.2018 | 0.3385 |      2.08 |         367.65 |

![Feature Ablation](figures/phase2_feature_ablation.png)

## 3. Model Quantization (INT8 / PyTorch qint8) & Pruning Benchmarks
| track                              | model                                  | compression_mode                       |   accuracy |   macro_f1 |    fpr |   size_kb |   streaming_us |
|:-----------------------------------|:---------------------------------------|:---------------------------------------|-----------:|-----------:|-------:|----------:|---------------:|
| UNSW-NB15 (Real 82,332 Test Flows) | CompactMLP-Tuned FP32                  | FP32 Baseline                          |     0.7079 |     0.3564 | 0.3451 |    164.4  |         770.66 |
| UNSW-NB15 (Real 82,332 Test Flows) | CompactMLP-Tuned INT8                  | INT8 Packed Weights                    |     0.707  |     0.3561 | 0.3478 |     12.47 |         199.43 |
| UNSW-NB15 (Real 82,332 Test Flows) | CompactMLP-Tuned INT8 + 30% Pruned     | 30% Prune + INT8                       |     0.6982 |     0.3533 | 0.3737 |     11.1  |         177.85 |
| UNSW-NB15 (Real 82,332 Test Flows) | CompactMLP-Tuned INT8 + 50% Pruned     | 50% Prune + INT8                       |     0.6806 |     0.3104 | 0.378  |      9.28 |         165.16 |
| UNSW-NB15 (Real 82,332 Test Flows) | PyTorch qint8 Dynamic MLP              | PyTorch qint8                          |     0.4402 |     0.1651 | 0.4376 |     19.19 |        5779.26 |
| UNSW-NB15 (Real 82,332 Test Flows) | LightGBM (100 trees)                   | Trees=100                              |     0.7016 |     0.4994 | 0.3526 |   1509.96 |        3608.71 |
| UNSW-NB15 (Real 82,332 Test Flows) | LightGBM (50 trees)                    | Trees=50                               |     0.6858 |     0.4927 | 0.3816 |    716.1  |        3061.46 |
| UNSW-NB15 (Real 82,332 Test Flows) | LightGBM (25 trees)                    | Trees=25                               |     0.6717 |     0.4613 | 0.4027 |    358.72 |        2945.34 |
| UNSW-NB15 (Real 82,332 Test Flows) | LogReg INT8                            | INT8 Linear                            |     0.6703 |     0.3252 | 0.3899 |      0.64 |          91.79 |
| CICIoT2023 Real Phase-1 Weights    | CICIoT CompactMLP-8cls FP32            | Phase-1 Artifact (FP32 parity=100.00%) |     1      |     1      | 0      |    125.45 |         931.45 |
| CICIoT2023 Real Phase-1 Weights    | CICIoT CompactMLP-8cls INT8            | INT8 Packed (FP32 parity=100.00%)      |     1      |     1      | 0      |      4.42 |         153.97 |
| CICIoT2023 Real Phase-1 Weights    | CICIoT CompactMLP-8cls INT8+30%Prune   | 30% Prune + INT8 (FP32 parity=100.00%) |     1      |     1      | 0      |      4.22 |         180.75 |
| CICIoT2023 Real Phase-1 Weights    | CICIoT CompactMLP-8cls PyTorch qint8   | PyTorch qint8 (FP32 parity=100.00%)    |     1      |     1      | 0      |     10.06 |       20103.7  |
| CICIoT2023 Real Phase-1 Weights    | CICIoT LogReg-8cls INT8                | INT8 Linear (FP32 parity=100.00%)      |     1      |     1      | 0      |      0.56 |          99.26 |
| CICIoT2023 Real Phase-1 Weights    | CICIoT LightGBM-8cls Pruned (50 trees) | 50/150 Trees (FP32 parity=99.33%)      |     0.99   |     0.8511 | 0.0811 |    552.84 |       24714.9  |

![Quantization Pareto](figures/phase2_quantization_pareto.png)

## 4. Non-Linear Federated Learning (IID Sessions vs. Non-IID Smart City Zones)
| partition_mode   | strategy                           |   accuracy |   macro_f1 |    fpr |   rare_recall |   model_kb |   train_time_s |
|:-----------------|:-----------------------------------|-----------:|-----------:|-------:|--------------:|-----------:|---------------:|
| Centralized      | Centralized LightGBM (Upper Bound) |     0.7091 |     0.4914 | 0.3369 |        0.4978 |    1706.44 |          49.37 |
| IID-Sessions     | Per-Node Isolated (CompactMLP)     |     0.6679 |     0.3147 | 0.3566 |        0.3301 |       0    |          18.17 |
| IID-Sessions     | Linear FedAvg (Phase-1 Baseline)   |     0.6666 |     0.3269 | 0.3587 |        0.3809 |       3.36 |           2.77 |
| IID-Sessions     | FedProx-MLP (mu=0.05)              |     0.5257 |     0.3085 | 0.5103 |        0.4232 |      19.92 |           6.31 |
| IID-Sessions     | Fed-GBDT Ensemble (4x40 trees)     |     0.6976 |     0.4493 | 0.3828 |        0.534  |    1580.9  |           7.82 |
| Non-IID-Zones    | Per-Node Isolated (CompactMLP)     |     0.6198 |     0.2665 | 0.2649 |        0.3685 |       0    |           5.15 |
| Non-IID-Zones    | Linear FedAvg (Phase-1 Baseline)   |     0.6993 |     0.2265 | 0.1336 |        0.194  |       3.36 |           2.72 |
| Non-IID-Zones    | FedProx-MLP (mu=0.05)              |     0.5256 |     0.2595 | 0.5192 |        0.2825 |      19.91 |           4.56 |
| Non-IID-Zones    | Fed-GBDT Ensemble (4x40 trees)     |     0.7024 |     0.4378 | 0.3793 |        0.472  |    1467.23 |           8.64 |

## 5. Cost-Sensitive Threshold Tuning & SOC Operating Profiles
|   attack_threshold |   val_macro_f1 |   val_fpr |   test_accuracy |   test_macro_f1 |   test_fpr |   test_attack_recall |   test_rare_recall |
|-------------------:|---------------:|----------:|----------------:|----------------:|-----------:|---------------------:|-------------------:|
|               0.15 |         0.7378 |    0.1914 |          0.6748 |          0.4914 |     0.4204 |               0.9997 |             0.5058 |
|               0.25 |         0.7415 |    0.1713 |          0.6785 |          0.4925 |     0.4109 |               0.9986 |             0.5058 |
|               0.35 |         0.746  |    0.1433 |          0.6838 |          0.494  |     0.3973 |               0.9969 |             0.5057 |
|               0.45 |         0.7489 |    0.1242 |          0.6927 |          0.4966 |     0.3754 |               0.9947 |             0.5053 |
|               0.5  |         0.7512 |    0.1107 |          0.6979 |          0.498  |     0.3623 |               0.9932 |             0.5051 |
|               0.6  |         0.756  |    0.0802 |          0.7123 |          0.5018 |     0.3251 |               0.9883 |             0.5049 |
|               0.7  |         0.7608 |    0.0481 |          0.7324 |          0.5067 |     0.271  |               0.9795 |             0.504  |
|               0.8  |         0.7577 |    0.0245 |          0.7569 |          0.5118 |     0.2018 |               0.9654 |             0.5031 |

### Exported Policies (`models/phase2/firewall_policy.json`)
```json
{
  "zero_miss_edge": {
    "attack_threshold": 0.35,
    "test_accuracy": 0.6838,
    "test_macro_f1": 0.494,
    "test_fpr": 0.3973,
    "test_attack_recall": 0.9969,
    "test_rare_recall": 0.5057
  },
  "balanced_default": {
    "attack_threshold": 0.7,
    "test_accuracy": 0.7324,
    "test_macro_f1": 0.5067,
    "test_fpr": 0.271,
    "test_attack_recall": 0.9795,
    "test_rare_recall": 0.504
  },
  "low_fpr_soc": {
    "attack_threshold": 0.8,
    "test_accuracy": 0.7569,
    "test_macro_f1": 0.5118,
    "test_fpr": 0.2018,
    "test_attack_recall": 0.9654,
    "test_rare_recall": 0.5031
  }
}
```

![Federated and Threshold](figures/phase2_federated_threshold.png)

## 6. Differential Privacy (Gaussian Mechanism) & Pairwise Secure Aggregation
Evaluated across 6 communication rounds on the Non-IID 4-zone `UNSW-NB15` split (`clip_norm = 1.0`, `delta = 1e-5`). Pairwise additive masking (Bonawitz-style) recovers the exact aggregate mean to machine precision (`secagg_max_err <= 2.00e-15`).

| epsilon | delta | clip_norm | noise_sigma | secagg_max_err | accuracy | macro_f1 | rounds |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Inf (No DP) | 1.00e-05 | 1.0 | 0.0000 | 1.60e-15 | 0.5698 | 0.2476 | 6 |
| 10.0 | 1.00e-05 | 1.0 | 0.4845 | 2.00e-15 | 0.5616 | 0.2217 | 6 |
| 5.0 | 1.00e-05 | 1.0 | 0.9690 | 1.83e-15 | 0.4882 | 0.1926 | 6 |
| 2.0 | 1.00e-05 | 1.0 | 2.4224 | 1.86e-15 | 0.1838 | 0.0936 | 6 |
| 1.0 | 1.00e-05 | 1.0 | 4.8448 | 1.78e-15 | 0.1442 | 0.0811 | 6 |

Key finding: `epsilon = 10.0` retains `98.6%` of the non-private baseline accuracy (`0.5616` vs `0.5698`), while strong privacy budgets (`epsilon <= 2.0`) cause Gaussian noise (`sigma >= 2.42`) to dominate clipped 420-parameter updates.

## 7. Adversarial Evasion Robustness & Feature-Squeezing Defense (CICIoT2023)
Bounded L-infinity jitter applied **only** to continuous standardized flow features on attack rows (binary TCP/protocol flags preserved verbatim so flows remain physically valid). Defense applies z-score clipping (`|z| <= 3.5`) and `0.25`-step feature squeezing.

| model | epsilon | acc_undefended | macro_f1_undefended | attack_evasion_rate | acc_defended | macro_f1_defended | evasion_after_defense |
|:---|---:|---:|---:|---:|---:|---:|---:|
| LightGBM (FULL) | 0.00 | 0.9600 | 0.9409 | 0.0057 | 0.5400 | 0.3828 | 0.0057 |
| CompactMLP (REDUCED) | 0.00 | 0.7200 | 0.6691 | 0.0000 | 0.7150 | 0.6511 | 0.0000 |
| CompactMLP-INT8+P30 | 0.00 | 0.7200 | 0.6841 | 0.0000 | 0.6800 | 0.6470 | 0.0000 |
| LogReg (MINIMAL) | 0.00 | 0.6600 | 0.5686 | 0.0057 | 0.5850 | 0.4877 | 0.0000 |
| LightGBM (FULL) | 0.10 | 0.4350 | 0.3974 | 0.0000 | 0.5200 | 0.3693 | 0.0000 |
| CompactMLP (REDUCED) | 0.10 | 0.7200 | 0.6667 | 0.0114 | 0.6900 | 0.6201 | 0.0171 |
| CompactMLP-INT8+P30 | 0.10 | 0.6900 | 0.6555 | 0.0114 | 0.6950 | 0.6361 | 0.0114 |
| LogReg (MINIMAL) | 0.10 | 0.6400 | 0.5873 | 0.0171 | 0.5500 | 0.4845 | 0.0114 |
| LightGBM (FULL) | 0.20 | 0.3850 | 0.3741 | 0.0057 | 0.3150 | 0.3019 | 0.0057 |
| CompactMLP (REDUCED) | 0.20 | 0.7000 | 0.6303 | 0.0229 | 0.6500 | 0.5876 | 0.0171 |
| CompactMLP-INT8+P30 | 0.20 | 0.6850 | 0.6371 | 0.0171 | 0.6400 | 0.5840 | 0.0171 |
| LogReg (MINIMAL) | 0.20 | 0.5900 | 0.5286 | 0.0286 | 0.5250 | 0.4131 | 0.0457 |
| LightGBM (FULL) | 0.50 | 0.2850 | 0.3208 | 0.0000 | 0.1900 | 0.2160 | 0.0000 |
| CompactMLP (REDUCED) | 0.50 | 0.5900 | 0.5431 | 0.0514 | 0.5800 | 0.5181 | 0.0457 |
| CompactMLP-INT8+P30 | 0.50 | 0.5700 | 0.5207 | 0.0400 | 0.5400 | 0.4692 | 0.0400 |
| LogReg (MINIMAL) | 0.50 | 0.4300 | 0.3720 | 0.0514 | 0.3700 | 0.2581 | 0.0571 |

Key finding: Axis-aligned LightGBM splits suffer sharp multi-class confusion under `epsilon = 0.20` jitter (`0.9600 -> 0.3850`), though evasion-to-Benign stays `<= 0.57%` (attacks shift into other attack classes). `CompactMLP` and `CompactMLP-INT8+P30` remain dramatically smoother (`0.7200 -> 0.7000` / `0.6850` at `epsilon = 0.20`). Naive `0.25`-step feature squeezing degrades clean LightGBM accuracy (`0.9600 -> 0.5400`) and is therefore **not** recommended ahead of tree tiers; it should be enabled only on neural tiers if evasion defense outweighs a `0.5%` clean accuracy drop.

![DP-FedAvg and Adversarial Robustness](figures/phase2_dp_adversarial.png)

## 8. Hardware-Cost Weighted Feature Selection (Top-12 UNSW-NB15)
| alpha_cost_weight | n_features | extract_cost_units | accuracy | macro_f1 | f1_per_cost_unit | top_features |
|---:|---:|---:|---:|---:|---:|:---|
| 0.00 | 12 | 27.6 | 0.6020 | 0.3065 | 0.01111 | sbytes, sttl, smean, ct_dst_sport_ltm, ct_srv_src |
| 0.25 | 12 | 25.4 | 0.6200 | 0.3000 | 0.01181 | sbytes, sttl, smean, sload, ct_dst_sport_ltm |
| 0.50 | 12 | 16.6 | 0.6187 | 0.2835 | 0.01708 | sbytes, sttl, dttl, smean, dbytes |
| 0.75 | 12 | 12.0 | 0.6271 | 0.2484 | 0.02070 | sbytes, sttl, dttl, dbytes, service |

Raising the extraction cost penalty to `alpha = 0.50` eliminates expensive rolling RTT/jitter statistics, reducing per-packet extraction cost by **`39.9%`** (`27.6 -> 16.6` units) and boosting Macro-F1 per cost unit by **`53.7%`**. At `alpha = 0.75`, only zero-overhead L3/L4 header fields remain (`12.0` units, `+86.3%` F1/cost efficiency).

## 9. 5-Seed Statistical Stability & 95% Confidence Intervals (UNSW-NB15)
| model | n_seeds | acc_mean | acc_std | acc_ci95_half | macro_f1_mean | macro_f1_std | macro_f1_ci95_half |
|:---|---:|---:|---:|---:|---:|---:|---:|
| CompactMLP | 5 | 0.7242 | 0.0115 | 0.0143 | 0.3935 | 0.0129 | 0.0160 |
| LogReg | 5 | 0.6843 | 0.0000 | 0.0000 | 0.3424 | 0.0000 | 0.0000 |

## 10. Sustained 10,000-Flow FR5 Endurance Soak Test
Executed across 10 consecutive windows (`1,000` real CICIoT2023 flows each) traversing nominal load, ramp-up, DDoS saturation, **deadband hold (`72%`, `71%`)**, and recovery. Steady-state RSS delta from Window 1 to Window 10 is **`+0.05 MB`** (zero leak), with exactly **3 hysteresis-governed tier switches**.

| window | cpu_pct | active_tier | flows | wall_ms | p50_us | p95_us | p99_us | rss_mb | rss_drift_mb | cumulative_switches |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 25 | FULL | 1000 | 19838.4 | 3634.5 | 38127.6 | 58817.2 | 257.94 | 0.00 | 0 |
| 2 | 32 | FULL | 1000 | 7023.0 | 3194.3 | 4424.8 | 5679.7 | 257.96 | 0.02 | 0 |
| 3 | 58 | REDUCED | 1000 | 1103.8 | 329.9 | 656.2 | 822.1 | 257.98 | 0.04 | 1 |
| 4 | 64 | REDUCED | 1000 | 880.8 | 282.7 | 374.7 | 484.8 | 257.98 | 0.04 | 1 |
| 5 | 88 | MINIMAL | 1000 | 661.9 | 110.3 | 153.2 | 239.8 | 257.98 | 0.04 | 2 |
| 6 | 91 | MINIMAL | 1000 | 673.8 | 112.8 | 159.6 | 210.1 | 257.98 | 0.04 | 2 |
| 7 | 72 | MINIMAL | 1000 | 650.9 | 110.5 | 139.2 | 178.4 | 257.99 | 0.05 | 2 |
| 8 | 71 | MINIMAL | 1000 | 664.9 | 110.0 | 163.5 | 208.4 | 257.99 | 0.05 | 2 |
| 9 | 30 | FULL | 1000 | 6630.2 | 3064.1 | 3669.4 | 3898.5 | 257.99 | 0.05 | 3 |
| 10 | 24 | FULL | 1000 | 6829.0 | 3135.6 | 3714.9 | 3888.7 | 257.99 | 0.05 | 3 |

![10k-Flow Soak and HW-Cost Features](figures/phase2_soak_hwcost.png)

## 11. Zero-Dependency C99 TinyML Export & Hardware Follow-Up Boundary
- **Header Artifact:** `models/phase2/ciciot_mlp_int8.h` (`26,763` bytes source, `5,664` bytes raw INT8 weights + FP32 biases)
- **Topology:** `46 -> 64 -> 32 -> 8` (`30.01%` magnitude-pruned sparsity, symmetric INT8 per-layer scale)
- **SHA-256 (manifest-verified):** `df13ad2cb9fee92f4a4cca7ace230b42560ab25cbc866b4e86e0bb01e562123f`
- **Entry Point:** `fogids_predict_int8(const float *raw_x, float *probs_out)` (zero heap allocation, portable across ARM Cortex-M / ESP32 / Raspberry Pi 4)
- **Physical-Hardware Follow-Ups (Outside Software Simulation Scope):**
  1. Direct USB-C wattmeter power readings and thermal throttling curves on physical Raspberry Pi 4 hardware.
  2. Live wire-level Layer-2 TCP flag/IAT packet sniffing via Npcap + `scapy` (local host currently runs OS-level TCP/UDP socket classification via `psutil`).
  3. On-target C99 compilation (`arm-none-eabi-gcc` / `gcc -O2`) verifying hardware MAC cycle counts once an embedded toolchain is attached.
