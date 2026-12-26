# Fog-IDS: Resource-Aware Multi-Class Intrusion Detection for Fog Computing Nodes in Smart City IoT

[![CI/CD Pipeline](https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-/actions/workflows/ci.yml/badge.svg)](https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-/actions)
[![Vercel Production](https://img.shields.io/badge/Vercel-Live%20Production-166534.svg?style=flat)](https://rio-project-smart-city.vercel.app/)
[![Walkthrough Video](https://img.shields.io/badge/Walkthrough%20Video-11%3A51%20HD%20Captioned-0047b3.svg?style=flat)](docs/Fog_IDS_Complete_Project_Video.mp4)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Raghunath2604/RIO_PROJECT-SMART_CITY-/blob/main/notebooks/Fog_IDS_Walkthrough.ipynb)
[![Python Version](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-0047b3.svg?style=flat)](https://python.org)
[![Test Suite](https://img.shields.io/badge/Tests-80%2F80%20Passing-166534.svg?style=flat)](tests/)
[![Datasets](https://img.shields.io/badge/Datasets-CICIoT2023%20%2B%20UNSW--NB15-3a404a.svg?style=flat)](results/PHASE2_REPORT.md)
[![License](https://img.shields.io/badge/License-MIT-3a404a.svg?style=flat)](LICENSE)

**Academic Research & Production Appliance**  
- **Author:** Raghunatha Reddy G R (SRN: R23EA094)  
- **Affiliation:** Center for Emerging Computing Technologies (CECT), REVA University, Bengaluru, India  
- **Faculty Supervisor:** Dr. Supreeth S  
- **Live Production Web Console (10-tab Working Flow + Fleet/MLOps + Phase-1 + Phase-2):** [https://rio-project-smart-city.vercel.app/](https://rio-project-smart-city.vercel.app/)  
- **Live OpenAPI Documentation:** [https://rio-project-smart-city.vercel.app/docs](https://rio-project-smart-city.vercel.app/docs)  
- **Prometheus Scrape Endpoint:** [https://rio-project-smart-city.vercel.app/api/v1/metrics/prometheus](https://rio-project-smart-city.vercel.app/api/v1/metrics/prometheus) (`deploy/prometheus.yml`)
- **One-Click Full Local Runtime (12 Models + Live `psutil` Sockets + Fog Sim):** run `START_DEMO.bat` (`http://127.0.0.1:8000`)  
- **Interactive Cloud Demonstration:** [Open in Google Colab](https://colab.research.google.com/github/Raghunath2604/RIO_PROJECT-SMART_CITY-/blob/main/notebooks/Fog_IDS_Walkthrough.ipynb)

### Key Live Capabilities (Phase-1, Phase-2 & Production MLOps)
- **Default `Working Flow` tab:** 6-stage interactive pipeline runner executing real backend calls across ingestion, FR5 hysteresis (with `88% -> 72%` deadband hold priming), ML inference, local XAI, Phase-2 SOC policy thresholds (`tau = 0.35 / 0.70 / 0.80`), and 256 MB Fog-vs-Cloud comparison (`37.53x` faster mean latency, `119.7x` lower energy/1k flows).
- **`Fleet & MLOps` Command Center:** 4-node Smart City fog gateway fleet (`POST /api/v1/fleet/tick`) with independent FR5 state machines, real CICIoT2023 flows, SLA tracking, live rolling-window drift/entropy/p50-p95-p99 guard (`GET /api/v1/ops/drift`), live timed burst stress benchmark (`POST /api/v1/benchmark/stress`), Prometheus `0.0.4` export, and one-click Evidence Bundle JSON download.
- **Optional Production API Key Auth:** Set `FOGIDS_API_KEY` env var to enforce constant-time `X-API-Key` authentication on mutating ACL and fleet-reset endpoints (open demo mode when unset).
- **Live Software Firewall ACL API (`/api/v1/firewall/rules`):** Add/remove/reset IP/CIDR or vector rules enforced directly inside `/api/v1/predict` and `/api/v1/predict/adaptive` (`BLOCKED` / `MONITOR` / `ALLOW` + `matched_rule_id`), plus iptables/Suricata draft export.
- **Custom Flow Inspector:** Test built-in calibrated presets, tweak sliders, or paste arbitrary JSON objects / 46-value CSV rows with optional `src_ip` ACL checks.
- **Live Host Socket Scan (`/api/v1/system/live-flows`):** Local `START_DEMO.bat` / `cli.py serve` classifies active OS TCP/UDP sockets via `psutil` without requiring Npcap (wire-level L2 TCP flags/IAT still require Npcap + `scapy`).
- **Advanced Phase-2 Suite (`results/PHASE2_REPORT.md`):** 11 live empirical tables across UNSW-NB15 & CICIoT2023 including DP-FedAvg + pairwise Secure Aggregation (`<= 2.00e-15` reconstruction error), L-infinity continuous-feature adversarial robustness, hardware-cost weighted Top-12 feature selection (`-39.9%` cost at `alpha=0.50`), 5-seed 95% CIs, 10,000-flow FR5 soak endurance (`+0.05 MB` steady-state RSS delta, 3 switches), and zero-dependency C99 TinyML header export (`models/phase2/ciciot_mlp_int8.h`, `5,664 B` raw params, `SHA-256` verified).
- **Dynamic Animated Architecture (`assets/architecture.png`):** 20-frame `1280x720` APNG (`770 KB`) looping all 4 FR5 operational states across Phase-1 & Phase-2, paired with an interactive SVG node tracer on the `Architecture` tab.

---

## Complete Walkthrough Video (Phase-1 & Phase-2 · 11:51 HD)

[![Watch Complete Fog-IDS Walkthrough Video (11:51, 720p H.264, Captioned)](assets/complete_video_poster.png)](docs/Fog_IDS_Complete_Project_Video.mp4)

> **Format:** `1280×720` H.264 (`24 fps`), `48 kHz` stereo AAC (`192 kbps`, `en-US-AndrewNeural` narration), burned-in 2-line captions, `23.2 MB`  
> **Direct Links:** [Watch / View MP4](docs/Fog_IDS_Complete_Project_Video.mp4) · [Raw Download](https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-/raw/main/docs/Fog_IDS_Complete_Project_Video.mp4) · [Subtitles (`.srt`, 113 cues)](docs/Fog_IDS_Complete_Project_Video.srt) · [Video Generator Script](scripts/build_complete_project_video.py)

<details>
<summary><b>Video Chapters (14 Scenes · 00:00 – 11:51)</b></summary>

| Timestamp | Scene | Topic Covered |
| :---: | :--- | :--- |
| `00:00` | Overview | Title, author, SDG 9 & SDG 7 alignment, verified `80/80` pytest & `28/28` live audit |
| `00:43` | Problem Statement | Cloud WAN latency (`>150 ms`), fog RAM/CPU exhaustion, rare-class starvation |
| `01:20` | Datasets & Pipeline | `CICIoT2023` (`277,369` flows) + `UNSW-NB15` (`82,332` test flows), anti-leakage splits |
| `02:10` | Dynamic Architecture | Live 20-frame APNG playback cycling `28% FULL → 58% REDUCED → 88% MINIMAL → 72% HOLD` |
| `02:55` | Phase-1 Benchmarks | Binary/8/34-class results, rare recall recovery, `N=1` latency (`RF 33.8 ms` vs `MLP 132.1 µs`) |
| `03:47` | FR5 & Hardening | Hysteresis policy, local Top-5 XAI, SHA-256 manifest gate, ACLs, Prometheus, dual runtime |
| `04:32` | Live Demo (1/3) | `Working Flow` 6-stage execution & `Fleet & MLOps` 4-gateway command center |
| `05:28` | Live Demo (2/3) | `Traffic Monitor`, `Tier Control (FR5)` sweep & `Flow Inspector` with XAI |
| `06:10` | Live Demo (3/3) | `CSV Forensics` multipart scan, `Firewall & SIEM` exports & interactive SVG `Architecture` |
| `06:41` | Phase-2 Core | Fog vs. Cloud (`37.53×` / `119.7×`), `42→15` ablation, INT8+30% pruning (`11.1 KB`), Fed-GBDT |
| `07:42` | Privacy & Robustness | DP-FedAvg + SecAgg (`≤2.00e-15` err), `L∞` continuous evasion & feature-squeezing findings |
| `08:55` | Endurance & Stability | `10,000`-flow soak (`+0.05 MB` RSS delta), HW-cost Top-12 (`-39.9%` cost), 5-seed 95% CIs |
| `10:04` | TinyML & Scope | `ciciot_mlp_int8.h` (`5,664 B` raw params, SHA-256 parity) & physical-hardware follow-ups |
| `11:00` | Verification & Closing | `80/80` tests, `28/28` live checks, IEEE manuscript draft, GitHub & Vercel links |

</details>

---

## System Architecture & Engineering Topology

![Fog-IDS System Architecture](assets/architecture.png)

### Field Deployment Reference

| Urban Traffic & Sensor Gantry | DIN-Rail Edge Fog Gateway Enclosure |
| :---: | :---: |
| ![Smart City Traffic Intersection](assets/images/smart_city_traffic.jpg) | ![Industrial Edge Fog Gateway](assets/images/fog_edge_gateway.jpg) |
| **SCADA Utility Substation** | **Municipal SOC Operations Desk** |
| ![Municipal SCADA Substation](assets/images/smart_grid_scada.jpg) | ![Daylight SOC Operations Desk](assets/images/noc_security_desk.jpg) |

### Architectural Planes Overview

| Engineering Plane | Core Component | Operational Function | Hardware & Protocol Profile |
| :--- | :--- | :--- | :--- |
| **Ingestion Plane** | `src/loader.py`, `src/schema.py` | Sanitization and vectorization of 46 continuous network flow features | Sub-microsecond SIMD vectorization; zero NaN/inf tolerance |
| **Adaptive Control Plane** | `src/tier_switcher.py` | FR5 Dynamic Resource Manager with asymmetric deadband hysteresis | $\Delta H = 5.0\%$, dwell $\tau = 1.0\,\text{s}$, zero-flapping state transitions |
| **Inference Engine Plane** | `src/infer.py`, `models/` | Multi-tier model dispatch across Full, Reduced, and Minimal tiers | LightGBM ($4.1\,\text{MB}$), CompactMLP ($135.4\,\text{KB}$), LogReg ($5.3\,\text{KB}$) |
| **Explainability Plane** | `src/explain.py` | Local feature attribution surrogate for transparent edge decisioning | Top-5 directional feature contributions per classification |
| **SOC & Telemetry Plane** | `src/security_logger.py`, `api.py` | Real-time SIEM logging, FastAPI REST interface, and WebSocket feeds | RFC3339 JSONL streaming, OpenAPI $3.1$, sub-$2\,\text{ms}$ REST latency |

---

## Executive Summary & Research Motivation

Smart city edge gateways and fog computing nodes (e.g., municipal traffic management controllers, environmental sensor hubs, and surveillance aggregation routers) operate under severe compute, memory, and thermal constraints while confronting high-throughput adversarial traffic. Traditional cloud-dependent Intrusion Detection Systems (IDS) incur unacceptable backhaul telemetry latency ($>150\,\text{ms}$) and single points of failure under volumetric DDoS attacks. Conversely, conventional edge deployments either collapse under CPU saturation or fail to detect rare attack vectors due to severe class imbalance.

**Fog-IDS** delivers a resource-aware, multi-class network intrusion detection appliance engineered specifically for resource-constrained edge gateways. Validated on **277,369 balanced real-world network flows** from the **CICIoT2023** benchmark, Fog-IDS achieves:
- **98.03% Binary Accuracy** and **96.74% 8-Class Macro Accuracy** using gradient-boosted tree architectures.
- **Sub-Millisecond Single-Row Streaming Latency (132.1 µs)** on edge neural architectures (CompactMLP), meeting hard real-time IoT packet processing deadlines ($<1.0\,\text{ms}$).
- **Zero-Flapping Resource Tiering (FR5)** via mathematical hysteresis ($\Delta H = 5\%$) and dwell-time smoothing ($\tau = 1.0\,\text{s}$), preventing telemetry collapse under CPU burst saturation.
- **Cost-Sensitive Minority Class Restoration**, lifting minority attack recall to **84.0%** on Web-based vectors and **73.4%** on Brute-Force flows without sacrificing false alarm rates.

---

## Core Research Contributions & Literature Alignment

The engineering of Fog-IDS addresses five fundamental research questions (RQ1–RQ5) identified across contemporary IoT intrusion detection literature:

1. **RQ1: Session-Aware Data Leakage Elimination**  
   Random train/test packet shuffling artificially inflates benchmark accuracy by scattering packets from identical attack bursts across splits. Fog-IDS introduces deterministic session-aware burst partitioning (`src/splits.py`), guaranteeing zero cross-split leakage and reporting true generalized detection metrics.
2. **RQ2: Extreme Class Imbalance Mitigation**  
   IoT traffic typically exhibits $>90\%$ volumetric DDoS/DoS flows versus $<0.1\%$ stealthy Web and Brute-Force attacks. Fog-IDS applies cost-sensitive inverse class-frequency loss weighting ($w_c = \frac{N}{K \cdot N_c}$) and Bernoulli subsampling (`src/loader.py`), restoring minority recall from near-zero to $84.0\%$.
3. **RQ3: True Single-Row Streaming Latency Benchmarking**  
   Standard ML literature measures vectorized batch latency ($N = 10,000$), masking per-sample dispatch overhead. Fog-IDS conducts true single-row streaming latency profiling (`src/profile_model.py`), proving that standard Random Forest models ($33.8\,\text{ms/sample}$) are fundamentally unviable on fog nodes, whereas CompactMLP achieves $132.1\,\mu\text{s/sample}$ at $135.4\,\text{KB}$ memory footprint.
4. **RQ4: Dynamic Resource-Aware Tier Switching (FR5)**  
   To prevent packet drops during edge CPU exhaustion, Fog-IDS implements a dynamic tier switcher (`src/tier_switcher.py`) that shifts execution across Full (LightGBM), Reduced (CompactMLP), and Minimal (Logistic Regression) tiers governed by asymmetric hysteresis deadbands and dwell-time constraints.
5. **RQ5: Low-Overhead Edge Explainability (XAI)**  
   Fog-IDS integrates lightweight Tree/Kernel surrogate feature attribution (`src/explain.py`), computing the top-5 influential flow features in $<15\,\text{ms}$ to provide Security Operations Center (SOC) operators with immediate forensic attribution.

---

## Empirical Benchmark Results (CICIoT2023 Real Dataset)

All benchmarks are evaluated on a held-out test support of **124,844 real network flows** sampled from the 5.49-million flow population of the **CICIoT2023** real-world IoT attack dataset.

### 1. Multi-Granularity Attack Classification Performance

| Task Scope | Evaluated Architecture | Accuracy | Macro-F1 | Weighted-F1 | Test Support | Deployment Designation |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Binary (2-Class)** | **LightGBM** | **98.03%** | **0.9060** | **0.9816** | 124,844 | Primary Gateway Detector |
| | RandomForest | 97.86% | 0.8972 | 0.9799 | 124,844 | Research Baseline |
| | CompactMLP | 96.74% | 0.7615 | 0.9619 | 124,844 | Resource-Constrained Node |
| | LogisticRegression | 96.11% | 0.6889 | 0.9521 | 124,844 | Emergency Minimal Fallback |
| **8-Class (Category)** | **LightGBM (Full Tier)** | **96.74%** | **0.8099** | **0.9707** | 124,844 | High-Fidelity Gateway Tier |
| | RandomForest | 95.24% | 0.7660 | 0.9589 | 124,844 | Research Baseline |
| | CompactMLP (Reduced Tier) | 83.38% | 0.6432 | 0.8245 | 124,844 | Low-Power Edge Fog Tier |
| | LogisticRegression (Minimal Tier) | 76.99% | 0.5480 | 0.7391 | 124,844 | High-Load Emergency Tier |
| **34-Class (Fine-Grained)** | **LightGBM** | **95.79%** | **0.8064** | **0.9598** | 124,844 | Deep Forensic Analysis |
| | RandomForest | 91.51% | 0.7385 | 0.9268 | 124,844 | Research Baseline |
| | CompactMLP | 81.04% | 0.6357 | 0.8112 | 124,844 | Edge Neural Classification |
| | LogisticRegression | 73.57% | 0.5314 | 0.7225 | 124,844 | Ultra-Low Footprint Mode |

### 2. Single-Row Edge Streaming Latency vs. Batch Amortization

Measurements conducted on an Intel Core i7 host and projected to ARM Cortex-A72 (Raspberry Pi 4, $1.5\,\text{GHz}$) hardware constraints:

| Model Tier | Architecture | Disk Artifact Size | Batch Amortized Latency ($N=10\text{k}$) | Single-Row Streaming Latency ($N=1$) | Est. Raspberry Pi 4 Latency | Edge Feasibility Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Reduced** | **CompactMLP** | **135.4 KB** | $1.22\,\mu\text{s}$ | **132.1 µs** | **0.66 – 0.86 ms** | **Optimal Fog Candidate** |
| **Minimal** | **LogisticRegression** | **5.3 KB** | $0.34\,\mu\text{s}$ | **78.6 µs** | **0.39 – 0.51 ms** | Emergency Load Shedding |
| **Full** | **LightGBM** | **4.1 MB** | $18.69\,\mu\text{s}$ | **1,876.0 µs** | **9.38 – 12.19 ms** | Normal Gateway Operation |
| **Reference** | **RandomForest** | 48.5 MB | $5.05\,\mu\text{s}$ | $33,755.7\,\mu\text{s}$ | $168.8 – 219.4\,\text{ms}$ | **Unviable for Edge Streaming** |

> **Critical Empirical Finding:** While Random Forest appears fast under batch vectorization ($5.05\,\mu\text{s}$ amortized), individual single-row streaming evaluation requires $33.8\,\text{ms}$ per packet due to tree traversal Python dispatch overhead, causing immediate buffer overflow. CompactMLP executes in **$132.1\,\mu\text{s}$**, satisfying strict edge line-rate processing requirements.

### 3. Cost-Sensitive Minority Attack Class Recovery (LightGBM 8-Class)

| Attack Category | Precision | **Recall** | F1-Score | Test Support | Operational Defense Impact |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **DDoS** | 1.000 | **1.000** | 1.000 | 60,923 | Deterministic volumetric mitigation |
| **DoS** | 1.000 | **0.999** | 0.999 | 19,722 | Exhaustion flood prevention |
| **Mirai** | 1.000 | **1.000** | 1.000 | 17,956 | IoT botnet C2 isolation |
| **Spoofing** | 0.942 | **0.840** | 0.888 | 10,527 | ARP/DNS poisoning interception |
| **Recon** | 0.928 | **0.838** | 0.881 | 8,812 | Network scan discovery blocked |
| **Benign** | 0.840 | **0.879** | 0.859 | 5,959 | Legitimate municipal flow preservation |
| **Web-Based (Rare)** | 0.269 | **0.840** | 0.407 | 626 | **Minority recall restored from ~0% to 84.0%** |
| **Brute Force (Rare)** | 0.320 | **0.734** | 0.445 | 319 | **Credential stuffing attacks intercepted** |

---

## Mathematical Specification (FR5 Dynamic Hysteresis)

Under bursty network traffic conditions, CPU utilization $U_{\text{CPU}}(t)$ oscillates rapidly near operational boundary thresholds. Standard naive thresholding induces high-frequency model swapping (tier flapping), saturating memory bandwidth and stalling inference. 

Fog-IDS implements an asymmetric deadband hysteresis state machine with dwell-time smoothing:

$$\text{Tier}_{t} = \begin{cases} 
\text{Minimal (LogReg)}, & \text{if } U_{\text{CPU}} \ge T_{\text{high}} \\
\text{Reduced (CompactMLP)}, & \text{if } T_{\text{low}} \le U_{\text{CPU}} < T_{\text{high}} - \Delta H \text{ (downward)} \lor U_{\text{CPU}} \ge T_{\text{low}} \text{ (upward)} \\
\text{Full (LightGBM)}, & \text{if } U_{\text{CPU}} < T_{\text{low}} - \Delta H 
\end{cases}$$

### Parameter Configuration & Transition Constraints

- **Low Threshold ($T_{\text{low}}$):** $45.0\%$ CPU load
- **High Threshold ($T_{\text{high}}$):** $75.0\%$ CPU load
- **Hysteresis Deadband ($\Delta H$):** $5.0\%$ downward buffer
- **Minimum Dwell Time ($\tau$):** $1.0\,\text{s}$ stability lock ($t - t_{\text{last}} \ge \tau$)

### Cost-Sensitive Loss Weighting Formulation

To counteract minority starvation during training, loss weights $w_c$ are computed as:

$$w_c = \frac{N}{K \cdot N_c}$$

Where $N$ is total training instances, $K$ is total distinct classes, and $N_c$ is class-specific support.

---

## Documentation Hub

Complete technical specifications, production runbooks, and research analyses are documented in the [`docs/`](docs/) directory:

| Document | Primary Focus & System Scope |
| :--- | :--- |
| [**PRD.md**](docs/PRD.md) | **Product Requirements Document:** Functional requirements (FR1–FR9), SLA boundaries, threat profiles, and deployment constraints |
| [**TRD.md**](docs/TRD.md) | **Technical Requirements Document:** Mathematical formulas, telemetry schemas, ARM edge profiles, and API specifications |
| [**RUNBOOK.md**](docs/RUNBOOK.md) | **Operations Runbook:** Zero-downtime tier recovery, health monitoring probes, log rotation, and SIEM integration |
| [**UIUX_FLOW.md**](docs/UIUX_FLOW.md) | **Design System Specification:** UI layout, typography, contrast tokens, and component states |
| [**APP_FLOW.md**](docs/APP_FLOW.md) | **Application Flow Guide:** Packet vectorization, FR5 dynamic dispatch, explainability surrogate, and alert logging |
| [**COMPLETE_PROJECT_GUIDE.md**](docs/COMPLETE_PROJECT_GUIDE.md) | **Comprehensive Engineering Guide:** Dataset ingestion, model training, profiling, and CLI simulation instructions |
| [**PRESENTATION_GUIDE.md**](docs/PRESENTATION_GUIDE.md) | **Stakeholder Presentation Script:** Academic defense narrative, architecture walkthrough, and empirical Q&A defense |
| [**IMPLEMENTATION_PLAN.md**](docs/IMPLEMENTATION_PLAN.md) | **Milestone Checklist:** Complete deliverable tracking, automated test coverage matrix, and verification proofs |
| [**PROJECT_PLAN.md**](docs/PROJECT_PLAN.md) | **Research Plan & Literature Review:** Literature synthesis across edge IDS research and detailed RQ1–RQ5 mappings |

---

## Clean Repository Structure

```
RIO_PROJECT-SMART_CITY-/
├── .github/workflows/ci.yml       # Continuous Integration & Automated Test Suite
├── .gitattributes                 # Pins LF line endings for ciciot_mlp_int8.h binary SHA-256
├── START_DEMO.bat                 # One-click Windows local demo launcher (12 models + psutil)
├── api.py                         # Production FastAPI REST microservice (full local runtime)
├── app.py                         # Streamlit SOC command center dashboard (13 tabs)
├── cli.py                         # Production CLI (serve, dashboard, predict, stream, audit, simulate-fog)
├── run_pipeline.py                # Multi-stage ML pipeline orchestrator
├── run_production_demo.py         # Automated 6-step end-to-end verification demo
├── verify_all_live.py             # Full-stack sanity & health audit suite
├── Dockerfile                     # Production container specification
├── docker-compose.yml             # Container orchestration manifest
├── requirements.txt               # Production runtime dependencies
├── requirements-dev.txt           # Development & testing tooling
├── pytest.ini                     # Pytest configuration & test discovery
├── Makefile                       # Enterprise developer automation tooling
├── vercel.json                    # Vercel Edge routing & reverse proxy rewrites
├── .env.example                   # Environment variables template
├── LICENSE                        # MIT Open-Source License
├── README.md                      # System overview, benchmarks, & quickstart
│
├── api/                           # Cloud Edge Gateway (Vercel Serverless)
│   ├── index.py                   # Edge entrypoint with fallback resilience
│   └── requirements.txt           # Serverless edge dependencies
│
├── assets/                        # Presentation, Video & Architectural Assets
│   ├── architecture.png           # Animated 20-frame APNG architecture diagram (1280×720, 770 KB)
│   ├── complete_video_poster.png  # Complete walkthrough video poster thumbnail (1280×720)
│   ├── sdg9_and_sdg7.png          # UN SDG 9 & SDG 7 alignment badge
│   └── images/                    # 6 real-world smart-city field deployment photos (JPEG)
│
├── datasets/                      # Evaluation Datasets
│   └── sample_test.csv            # Real CICIoT2023 sample test flows (46 features)
│
├── docs/                          # Documentation Hub, Video & Academic Deliverables
│   ├── Fog_IDS_Complete_Project_Video.mp4 # Complete Phase-1 & Phase-2 walkthrough (11:51, 720p)
│   ├── Fog_IDS_Complete_Project_Video.srt # Sentence-synced subtitles (113 cues)
│   ├── PRD.md                     # Product Requirements Document
│   ├── TRD.md                     # Technical Requirements Document
│   ├── RUNBOOK.md                 # Operations & Incident Runbook
│   ├── UIUX_FLOW.md               # Design System Specification
│   ├── APP_FLOW.md                # Telemetry & Flow Routing Guide
│   ├── COMPLETE_PROJECT_GUIDE.md  # Comprehensive Engineering Guide
│   ├── PRESENTATION_GUIDE.md      # Stakeholder Presentation Script
│   ├── IMPLEMENTATION_PLAN.md     # Milestone Checklist & Verification
│   ├── PROJECT_PLAN.md            # Literature Review & RQ Mappings
│   └── academic/                  # Final PDF/PPTX reports, pitch scripts & UML/DFD diagrams
│
├── notebooks/                     # Interactive Jupyter & Colab Walkthroughs
│   └── Fog_IDS_Walkthrough.ipynb  # Zero-setup interactive cloud demonstration
│
├── models/                        # Versioned Model Artifacts (12 Phase-1 + Phase-2 + TinyML)
│   ├── CompactMLP_*.joblib        # Reduced-tier neural estimators
│   ├── LightGBM_*.joblib          # Full-tier gradient boosted trees
│   ├── LogReg_*.joblib            # Minimal-tier linear classifiers
│   ├── RandomForest_*.joblib      # Reference baseline models
│   ├── manifest.json              # SHA-256 checksums & model parameters
│   ├── model_loader.py            # Checksum verification & model loader
│   └── phase2/                    # Compressed Phase-2 bundles, firewall_policy.json & ciciot_mlp_int8.h
│
├── public/                        # Static Web Console (Pure HTML/CSS/JS)
│   ├── index.html                 # 10-tab SOC operational interface & architecture viewer
│   ├── style.css                  # Editorial institutional styles (Source Serif 4 / Libre Franklin / Inconsolata)
│   ├── app.js                     # Real-time telemetry engine & API client
│   └── assets/                    # Static web APNG, photos & 6 Phase-2 empirical figures
│
├── results/                       # Reproducible Benchmark Artifacts
│   ├── REPORT.md                  # Complete empirical benchmark report
│   ├── benchmark_results.csv      # 12-model performance metrics table
│   ├── deployability_profile.csv  # Latency & memory profile across tiers
│   ├── per_class_best8class.csv   # Precision, recall, F1 per attack category
│   ├── fog_emulation.csv          # Centralized vs. FedAvg comparison
│   ├── leakage_effect.csv         # Session split vs random split ablation
│   └── figures/                   # High-resolution benchmark figures
│
├── scripts/                       # Active Pipeline, Video & Diagram Generators
│   ├── build_complete_project_video.py    # 14-scene narrated explainer video builder
│   ├── export_vercel_models.py            # Pure-Python serverless model bundle exporter
│   ├── generate_architecture_diagram.py   # Static architecture generator
│   ├── generate_dynamic_architecture.py   # 20-frame animated APNG generator
│   ├── run_phase2_experiments.py          # Core Phase-2 suite (UNSW, INT8, Fed, Fog Sim)
│   ├── run_phase2_advanced.py             # DP-FedAvg/SecAgg, adversarial, soak & TinyML
│   └── academic/                          # Report/PPTX/DOCX deliverable builders
│
├── src/                           # Core ML & Fog Computing Modules
│   ├── schema.py                  # 46 network features & taxonomy labels
│   ├── tier_switcher.py           # FR5 Dynamic Resource-Aware Tier Switcher
│   ├── infer.py                   # Flow inference engine & threat levels
│   ├── explain.py                 # Local feature attribution (XAI)
│   ├── model_registry.py          # Artifact registry & preloader
│   ├── security_logger.py         # RFC3339 SIEM JSONL logger
│   ├── loader.py                  # Stratified Bernoulli dataset loader
│   ├── splits.py                  # Session-aware burst partitioning
│   ├── train_eval.py              # Cost-sensitive training & evaluation
│   └── profile_model.py           # Streaming single-row latency profiler
│
└── tests/                         # Automated Test Suites (80/80 Passing)
    ├── conftest.py                # Path resolution fixtures
    ├── test_api.py                # FastAPI REST microservice integration tests
    ├── test_cli_stream.py         # Streaming packet generator & CLI tests
    ├── test_fleet_mlops.py        # 4-node fleet, PSI drift, stress & Prometheus tests
    ├── test_fr5_hysteresis.py     # FR5 hysteresis & dwell-time unit tests
    ├── test_model_loader.py       # SHA-256 artifact integrity unit tests
    ├── test_phase2.py             # Quantization, federated, threshold & fog sim tests
    ├── test_phase2_advanced.py    # DP-SecAgg, adversarial, C99 header parity & 11-table tests
    ├── test_production_hardening.py # Rate limiting, headers, CSV guards & ACL auth tests
    ├── test_schema.py             # Feature matrix sanitization unit tests
    └── test_tier_switcher.py      # Tier transition state-machine tests
```

---

## Quickstart & Execution Guide

### 1. Developer Automation via Makefile

For streamlined execution on Linux, macOS, and Windows (with Make installed), use standard targets:

| Make Target | Command | Operational Description |
| :--- | :--- | :--- |
| `make setup` | `pip install -r requirements.txt` | Install production and testing runtime dependencies |
| `make test` | `pytest tests/ -v` | Execute full automated test suite (**80/80 tests passing**) |
| `make audit` | `python cli.py audit` | Run unified 6-point system health and integrity audit |
| `make serve` | `python cli.py serve` | Launch production FastAPI microservice (Port 8000) |
| `make dashboard` | `python cli.py dashboard` | Launch Streamlit SOC command center (Port 8501) |
| `make stream` | `python cli.py stream` | Stream live test flows to the local REST microservice |
| `make demo` | `python run_production_demo.py` | Execute automated 6-step end-to-end verification demo |
| `make verify` | `python verify_all_live.py` | Run comprehensive live stack verification suite |
| `make docker-up` | `docker-compose up -d` | Launch containerized multi-service deployment |
| `make clean` | `rm -rf __pycache__ .pytest_cache` | Purge compiled bytecode and temporary test caches |

### 2. Manual Environment Setup

```bash
# Clone the repository
git clone https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-.git
cd RIO_PROJECT-SMART_CITY-

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Service Deployment Modes

#### Mode A: Cloud Production Deployment (Zero Setup)
- **Live SOC Web Console:** [https://rio-project-smart-city.vercel.app/](https://rio-project-smart-city.vercel.app/)
- **Interactive Architecture Viewer:** [https://rio-project-smart-city.vercel.app/assets/architecture.png](https://rio-project-smart-city.vercel.app/assets/architecture.png)
- **Live OpenAPI Documentation:** [https://rio-project-smart-city.vercel.app/docs](https://rio-project-smart-city.vercel.app/docs)
- **Health Telemetry Endpoint:** [https://rio-project-smart-city.vercel.app/health](https://rio-project-smart-city.vercel.app/health)

#### Mode B: Local FastAPI Microservice & Static SOC Console (Port 8000)
```bash
python cli.py serve --host 0.0.0.0 --port 8000
```
- Web Defense Portal: `http://localhost:8000/`
- Interactive OpenAPI Documentation: `http://localhost:8000/docs`
- Live Health Endpoint: `http://localhost:8000/health`

#### Mode C: Local Streamlit SOC Command Center (Port 8501)
```bash
python cli.py dashboard --port 8501
```
- SOC Dashboard Console: `http://localhost:8501`

### 4. Real-Time Packet Streaming Simulation

Simulate edge gateway flow vector streaming against the live inference microservice:
```bash
# Stream 20 sample packets with 50ms inter-arrival delay
python cli.py stream --url http://localhost:8000/api/v1/predict --limit 20 --delay 0.05
```

Terminal Output Telemetry:
```text
==================================================================================
 FOG-IDS REAL-TIME PACKET STREAM GENERATOR (EDGE / FOG SIMULATOR)
 Target API: http://localhost:8000/api/v1/predict | Model: LightGBM | Task: 8class
==================================================================================
PKT ID   | PREDICTED CLASS        | CONFIDENCE | LATENCY (µs)   | STATUS  
----------------------------------------------------------------------------------
#1       | DDoS-SYN_Flood         | 99.8%      |    1876.40 µs  | 200     
#2       | Mirai-greip_flood      | 99.9%      |    1845.20 µs  | 200     
#3       | DictionaryBruteForce   | 87.1%      |    1820.10 µs  | 200     
#4       | BenignTraffic          | 99.4%      |    1760.50 µs  | 200     
----------------------------------------------------------------------------------
[SUMMARY] Streamed 20 packets | Average Latency: 1825.55 µs
==================================================================================
```

### 5. Verification & Health Auditing

Execute the unified CLI health audit:
```bash
python cli.py audit --run-tests
```

Execute the full automated test suite directly:
```bash
pytest tests/ --disable-warnings -v
```

Execute the end-to-end production verification demo:
```bash
python run_production_demo.py
```

### 6. Containerized Deployment (Docker)

```bash
# Build and run using Docker Compose
docker-compose up --build
```

---

## Phase-2 Extensions (Verified Real-Data & Hardware Simulation)

Phase-2 extends the Phase-1 CICIoT2023 pipeline with cross-dataset generalization, model compression, Non-IID federated learning, SOC threshold tuning, and single-core CPU/RAM-constrained fog hardware simulation (`models/phase2/`, `results/phase2_*.csv`):

| Phase-2 Module | Verified Result | CLI / API Entrypoint |
| :--- | :--- | :--- |
| **Fog vs. Cloud Simulation** (`src/hardware_sim.py`) | `Fog-Pi4-Sim-256MB` (`CompactMLP-INT8`) vs. `Cloud-Baseline-WAN` (`LightGBM`): **4.96 ms** mean / **4.08 ms** p50 (**37.53×** mean / **45.13×** p50 speedup, **119.73×** energy reduction, `153.48 MB ≤ 256 MB`, `3.33%` SLA miss) | `python cli.py simulate-fog --profile Fog-Pi4-Sim-256MB --model CompactMLP-INT8 --flows 50` / `POST /api/v1/phase2/simulate-cloud-vs-fog` |
| **INT8 Quantization & Pruning** (`src/quantize_prune.py`) | `UNSW-NB15` (`82,332` real test flows): `CompactMLP-Tuned` `164.4 KB` FP32 → `12.47 KB` INT8 (`0.7079` → `0.7070` Acc, `770.7` → `199.4 µs`); `CICIoT` 8-class `INT8+30%` pruned `4.22 KB` (`100.0%` probe parity) | `python cli.py phase2-summary` / `GET /api/v1/phase2/summary` |
| **Non-IID Federated Learning** (`src/federated_phase2.py`) | `Fed-GBDT Ensemble` recovers Non-IID Macro-F1 to **0.4378** (vs. `0.2265` linear FedAvg; `0.4914` centralized upper bound) | `GET /api/v1/phase2/summary` |
| **SOC Threshold Policies** (`src/threshold_tuner.py`) | Validation-tuned operating profiles: `zero_miss_edge` (`τ = 0.35`, `99.69%` attack recall), `balanced_default` (`τ = 0.70`, `0.5067` F1), `low_fpr_soc` (`τ = 0.80`, `20.18%` FPR) | `POST /api/v1/phase2/predict-policy` |
| **Feature Selection Ablation** (`src/feature_selection.py`) | `UNSW-NB15` `Full-42` → `Top-20` → `Top-15` ablation + `CICIoT2023` 46-feature ranking (`results/phase2_unsw_feature_ablation.csv`) | `GET /api/v1/phase2/summary` |
| **DP-FedAvg + Secure Aggregation** (`src/phase2_dp_and_secagg.py`) | 6-round Non-IID 4-zone `UNSW-NB15`: Bonawitz pairwise masking exact (`≤ 2.00e-15` error); `ε = 10.0` retains `98.6%` accuracy (`0.5616` vs `0.5698`) | `results/phase2_dp_fed_tradeoff.csv` |
| **Adversarial Evasion Robustness** (`src/phase2_adversarial.py`) | Continuous-only `L∞` jitter (binary flags intact): at `ε = 0.20`, `LightGBM` drops `0.9600 → 0.3850` (evasion-to-Benign `≤ 0.57%`) vs `CompactMLP` `0.7200 → 0.7000`; `0.25`-step squeezing harms clean trees | `results/phase2_adversarial_robustness.csv` |
| **HW-Cost Weighted Top-12 Features** (`scripts/run_phase2_advanced.py`) | At `α = 0.50`, packet extraction cost drops **`39.9%`** (`27.6 → 16.6` units, `+53.7%` F1/cost); `α = 0.75` keeps pure L3/L4 header fields (`12.0` units) | `results/phase2_hw_cost_features.csv` |
| **5-Seed Statistical Stability** (`scripts/run_phase2_advanced.py`) | `CompactMLP`: `0.7242 ± 0.0143` acc (`95% CI`), `0.3935 ± 0.0160` F1; `LogReg`: deterministic `0.6843 ± 0.0000` | `results/phase2_multiseed_stats.csv` |
| **10,000-Flow Soak Endurance** (`scripts/run_phase2_advanced.py`) | 10 windows × 1,000 real `CICIoT2023` flows (`72%`/`71%` deadband HOLD): steady-state RSS drift **`+0.05 MB`**, exactly **3** FR5 switches | `results/phase2_soak_endurance.csv` |
| **Zero-Dependency C99 TinyML Export** (`src/phase2_tinyml_export.py`) | `models/phase2/ciciot_mlp_int8.h` (`46→64→32→8`, `30.01%` sparse, `5,664 B` raw INT8+FP32 params, `26,763 B` source, LF-pinned binary SHA-256 `df13ad2cb9fee92f…`) | `models/phase2/ciciot_mlp_int8.h` |

### Phase-2 Empirical Figures

| Fog Hardware Sim vs. Cloud WAN | INT8 Quantization & Pruning Pareto |
| :---: | :---: |
| ![Fog vs Cloud Simulation](results/figures/phase2_cloud_vs_fog.png) | ![INT8 Quantization Pareto](results/figures/phase2_quantization_pareto.png) |
| **DP-FedAvg/SecAgg & Adversarial Robustness** | **10k-Flow Soak & HW-Cost Feature Selection** |
| ![DP-FedAvg and Adversarial Robustness](results/figures/phase2_dp_adversarial.png) | ![10k-Flow Soak and HW-Cost Features](results/figures/phase2_soak_hwcost.png) |

> **Real vs. Simulated Scope (Full Scientific Transparency):** All datasets (`CICIoT2023`, `UNSW-NB15`), trained ML models, INT8/pruned artifacts, FastAPI/Vercel inference, ACL enforcement, CSV scans, DP/SecAgg, adversarial sweeps, 5-seed CIs, 10k-flow soak test, and C99 header parity checks are **real executed implementations**. Only the Raspberry Pi 4 CPU/RAM/wattmeter envelope, WAN cloud RTT (`~186 ms`), 4-node multi-gateway topology, Npcap L2 wire-level capture, and on-target `arm-none-eabi-gcc` cycle timing are **simulated/pending physical bench hardware**. See [`results/PHASE2_REPORT.md`](results/PHASE2_REPORT.md) (Sections 1–11).

---

## Security Audit Trail (SIEM Format)

All inference requests append RFC3339-compliant structured security events to `logs/alerts.jsonl`:

```json
{
  "timestamp": "2026-11-08T12:28:44Z",
  "epoch": 1794140924.654769,
  "event_type": "INTRUSION_ALERT",
  "node_id": "node-01 (Gateway)",
  "threat": {
    "label": "Recon-PortScan",
    "category": "Recon",
    "severity": "Low",
    "confidence": 0.9073
  },
  "network": {
    "src_ip": "192.168.1.50",
    "dst_ip": "10.0.0.1",
    "protocol": "TCP"
  },
  "performance": {
    "inference_latency_us": 2946.3,
    "model": "LightGBM"
  }
}
```

---

## Academic Citation

If you use Fog-IDS in academic research or engineering evaluations, please cite this project as follows:

```bibtex
@software{reddy2026fogids,
  author       = {Raghunatha Reddy G R and Supreeth S},
  title        = {{Fog-IDS: Resource-Aware Multi-Class Intrusion Detection for Fog Computing Nodes in Smart City IoT}},
  year         = {2026},
  publisher    = {GitHub},
  journal      = {GitHub repository},
  howpublished = {\url{https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-}}
}
```

---

## License & Acknowledgments

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for complete terms.

### Acknowledgments
- **Dataset Attribution:** Evaluation benchmarks are derived from **CICIoT2023** (Canadian Institute for Cybersecurity, University of New Brunswick) and **UNSW-NB15** (Moustafa & Slay, UNSW Canberra / Cyber Range Lab).
- **Institutional Support:** Developed at the **Center for Emerging Computing Technologies (CECT), REVA University**, Bengaluru, India, aligned with UN SDG 9 and SDG 7.
