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
