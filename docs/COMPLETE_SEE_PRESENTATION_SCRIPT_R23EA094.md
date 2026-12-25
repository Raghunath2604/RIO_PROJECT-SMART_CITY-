# Complete Semester-End (SEE) Presentation & Viva Script — Fog-IDS

**Candidate:** `RAGHUNATHAREDDY GR` (`SRN: R23EA094`, Section `B`, Sem `7`, AY `2026-27`)  
**Program:** B.Tech. in Computer Science and Engineering (AI & ML), School of C&SE, REVA University  
**Guide:** Dr. Supreeth S (`Associate Professor, School of C&SE`)  
**Center:** Center for Emerging Computing Technologies (RIO), School of C&SE, REVA University  
**Official RIO Topic:** *"Resource-Aware Intrusion Detection Systems (IDS) for Fog Nodes using Lightweight Machine Learning Techniques"*  
**Project Title:** *Smart City IoT Intrusion Detection System with Sub-Millisecond Fog Triage (Fog-IDS)*  
**UN SDGs:** **SDG 9** *(Industry, Innovation & Infrastructure)* & **SDG 7** *(Affordable & Clean Energy)*

> **How to use this script:**  
> Read the quoted text aloud in a calm, confident pace. `[POINT AT]` cues tell you where to gesture on the slide or screen so the examiners follow your eyes instead of reading dense text. Do **not** memorize every comma—memorize the **structure + bold numbers**!

---

## 0. 30-Second Elevator Pitch *(Use if asked "Give me a quick overview")*

> "Good morning Sir/Madam. My project, **Fog-IDS**, protects resource-constrained smart city IoT gateways—like traffic hubs, power grids, and water SCADA nodes—against cyberattacks in **under one millisecond** right at the fog edge. Instead of sending raw traffic to a central cloud with over **150 milliseconds** of lag, Fog-IDS combines **LightGBM** (**98.03% binary**, **96.74% 8-class** accuracy) with ultra-light **CompactMLP (132.1 µs)** and **Logistic Regression (78.6 µs)** tiers controlled by an **asymmetric CPU hysteresis switcher (FR5)** that avoids flapping during traffic bursts. It is deployed live on FastAPI, Streamlit, and Vercel, secured by **12 SHA-256 signed models**, logs **RFC3339 SIEM alerts**, and passes **24 out of 24 automated tests**."

---

## Part 1 — Major Project Phase-1 SEE Script (`12 Slides`, Target ~9–10 Minutes)

Deck: `Major_Project_Phase1_SEE_Presentation_R23EA094.pptx` (Report: `Major_Project_Phase1_SEE_Report_R23EA094.pdf`, 28 pages)

### Slide 1 — Title Slide (`~25s`)
`[Action: Stand straight, make eye contact with examiners and Dr. Supreeth Sir.]`
> "Good morning respected Examiners and my Guide, Dr. Supreeth Sir. I am **Raghunathareddy GR**, SRN **R23EA094**, from 7th Semester B.Tech. CSE (AI & ML), Section B. Today I am presenting Phase-1 of my Major Project—**Fog-IDS: Smart City IoT Intrusion Detection System with Sub-Millisecond Fog Triage**, executed at the **Center for Emerging Computing Technologies (RIO)**.  
> `[POINT AT SDG 9 & 7 badges]` The project directly aligns with **UN SDG 9** for resilient digital smart-city infrastructure and **UN SDG 7** for energy-efficient edge computing."

### Slide 2 — Introduction (`~45s`)
`[POINT AT left side — Smart-City Risk & Cloud-Only Flaw]`
> "Modern smart cities run on embedded IoT nodes—adaptive traffic intersections, smart AMI electric meters, and water treatment SCADA controllers. These sensors cannot run heavy host firewalls, and they are constantly targeted by high-volume **DDoS floods**—which make up **72.81%** of real CICIoT2023 traffic—along with **Mirai botnets**, **Reconnaissance**, **Spoofing**, and stealthy **Web-Based** attacks.  
> Sending all raw telemetry to a central cloud fails in practice because wide-area backhaul adds **over 150 milliseconds** of round-trip latency and saturates upstream links during a flood. On the other hand, running a heavy edge model like **Random Forest** stalls the fog CPU at **33.8 milliseconds per single streamed flow**.  
> `[POINT AT Fog-IDS Overview]` **Fog-IDS** solves both problems by placing a **resource-aware multi-tier ML appliance** directly on the fog gateway: LightGBM for high accuracy under normal load, stepping smoothly down to sub-millisecond CompactMLP (**132.1 µs**) and LogReg (**78.6 µs**) under CPU spikes."

### Slide 3 — Literature Gaps and Requirements (`~50s`)
`[POINT AT left — Literature Limitations & Gaps]`
> "When I surveyed six peer-reviewed studies—starting with Neto et al. (2023) on CICIoT2023, along with deep-learning, Transformer, quantization, federated, and NetFlow schema papers—I found five concrete gaps:
> 1. **Severe class imbalance:** DDoS dominates at **72.81%**, while rare **Web-Based (0.051%)** and **Brute Force (0.028%)** attacks get starved to under 30% recall.
> 2. **Data leakage:** Naive random train/test splitting leaks correlated burst packets across splits, inflating reported F1 scores. I prevented this using **disjoint session-aware MD5-checked splits**: **152,525 training** and **124,844 held-out test** flows.
> 3. **Batch vs. streaming illusion:** Papers report batch-amortized timing, hiding single-row dispatch overhead—for example, Random Forest looks fast in batch (**5.05 µs**), yet collapses to **33.8 ms** when streamed one flow at a time.
> 4. **Static execution without hysteresis:** Models cannot shed load cleanly when gateway CPU spikes.
> 5. **Black-box alerts:** SOC analysts need per-feature explanations and standard **RFC3339** audit logs.  
> `[POINT AT right — FR/NFR list]` On the right, our traceable requirements (**FR1–FR9**, **NFR1–NFR3**) lock down sub-millisecond latency (`<1.0 ms`), compact model size (`<150 KB` reduced tier), SHA-256 integrity, and 100% automated test pass rate."

### Slide 4 — Problem and Objectives (`~35s`)
`[POINT AT Problem Statement box]`
> "In one sentence, our problem statement is: *how do we accurately classify multi-vector IoT cyber intrusions within sub-millisecond fog latency and tight edge CPU/memory budgets—without minority-class starvation, train/test leakage, or tier oscillation under burst traffic?*  
> `[POINT AT Objectives]` Our five measurable objectives map directly to Phase-1 deliverables:
> - **O1:** Build a leak-free **46-feature** CICIoT2023 benchmark across Binary, 8-Class, and 34-Class tasks.
> - **O2:** Restore rare **Web-Based** and **Brute Force** recall above **70–84%** using cost-sensitive class weighting.
> - **O3:** Hit **sub-millisecond** single-row streaming latency (`<1.0 ms`).
> - **O4:** Engineer **FR5** asymmetric hysteresis switching (**45% / 75% CPU, 5% buffer, 1.0 s dwell**) to prevent flapping.
> - **O5:** Ship a production FastAPI microservice, SHA-256 registry, local XAI, RFC3339 SIEM logging, live SOC web console, and **24 passing automated tests**."

### Slide 5 — System Design (`~60s`)
`[POINT AT the Four-Plane architecture diagram left to right]`
> "This diagram shows the **Four-Plane Fog-IDS architecture**, separating fast packet triage from heavy management I/O:
> - **Plane 1 — Ingestion (`src/schema.py`, `src/loader.py`):** Extracts the canonical **46 NetFlow features** (21 binary flags and 25 continuous flow stats) and sanitizes divide-by-zero `+inf`, `-inf`, and `NaN` values directly to `0.0`.
> - **Plane 2 — FR5 Adaptive Control (`src/tier_switcher.py`):** Monitors live host CPU via `psutil` and runs our asymmetric hysteresis state machine to choose `FULL`, `REDUCED`, or `MINIMAL` tier without oscillating.
> - **Plane 3 — Multi-Tier ML Inference (`src/model_registry.py`, `src/infer.py`):** Verifies **SHA-256 checksums** on all **12 serialized models** before loading and dispatches **LightGBM**, **CompactMLP**, or **LogReg**.
> - **Plane 4 — SOC & Security Operations (`src/explain.py`, `src/security_logger.py`):** Computes top-5 local XAI feature attributions, appends immutable **RFC3339 JSONL** events to `logs/alerts.jsonl` (over **306 verified alerts** recorded), and serves the **FastAPI OpenAPI 3.1** gateway, **Streamlit** command center, and live **Vercel** SOC dashboard."

### Slide 6 — Detailed Design (`~50s`)
`[POINT AT Fig 2a, then Fig 2b, then Fig 2c]`
> "Our detailed design maintains strict **1-to-1 traceability** with the actual Python codebase across three diagrams:
> - **Left — Flowchart (`Fig 2a`):** Every incoming 46-D vector is sanitized, scaled, and checked against the **1.0-second dwell timer (τ)**. Upward escalation fires at **45%** and **75% CPU**; downward recovery requires a **5% hysteresis deadband**—meaning CPU must drop to **≤70%** or **≤40%**—preventing flapping.
> - **Center — UML Sequence (`Fig 2b`):** Traces a real `POST /api/v1/predict/adaptive` request from the IoT gateway through FastAPI, `AdaptiveTierSwitcher`, SHA-256 `ModelRegistry`, local XAI, and RFC3339 SIEM logging, returning `HTTP 200 OK` with the label, severity, tier, and latency in microseconds.
> - **Right — Level-0 / Level-1 DFD (`Fig 2c`):** Decomposes the six processes backed by three persistent stores: **D1** (StandardScaler parameters), **D2** (12-model SHA-256 registry), and **D3** (`logs/alerts.jsonl` SIEM store)."

### Slide 7 — Implementation Progress (`~45s`)
`[POINT AT the 3 milestone columns left to right]`
> "Phase-1 reached **~70% overall completion** across three audited milestones tracked on the REVA University LMS:
> - **~30% Milestone (Weeks 1–4):** Built the 46-feature schema, leak-free **277,369-row** balanced CICIoT2023 split, and 12 SHA-256 signed model bundles.
> - **~55% Milestone (Weeks 5–8):** Delivered the FR5 hysteresis switcher, FastAPI gateway, CLI SIEM streamer, and fixed Bugs **B-01 to B-05**. Notably, I submitted the Week-5 refinement and debug report **6 days and 1 hour early** on November 8, 2026.
> - **~70% Milestone (Weeks 9–14):** Completed full Module 1 + Module 2 integration, deployed live on **Vercel** and **GitHub** (50+ tracked commits with CI passing), resolved Bug **B-06**, and passed **24/24 pytest cases**."

### Slide 8 — Testing and Bug Fixes (`~65s`)
`[POINT AT pytest terminal proof and Bug B-06 proof]`
> "Verification covers **functional tests**, **edge/hysteresis boundary tests**, **security tamper checks**, and **negative tests**—passing **24 out of 24 pytest tests in 9.42 seconds** with zero failures and zero warnings.  
> We also documented and fixed **six real engineering bugs (B-01 to B-06)**—with before-and-after screenshot evidence in Chapter 6 of my report:
> - **B-01:** Vercel returned HTTP 500 on flat array payloads because `api/index.py` called `.get()` on a list—fixed with a polymorphic dict/list normalizer.
> - **B-02:** Windows CP1252 console crashed on Greek `Δ` and `τ` symbols—fixed with ASCII fallbacks and UTF-8 wrappers.
> - **B-03:** 27 Scikit-learn version warnings stalled CI to **48.2 seconds**—fixed to **7.36 seconds (84.7% faster)**.
> - **B-04 & B-05:** Fixed an architecture plotting error and restored missing `cli.py` exports in GitHub Actions.
> - **B-06 (my sharpest catch):** Unspecified continuous preset features originally defaulted to `10.0`. Because real CICIoT2023 `Drate` averages `8.76e-7`, `10.0` pushed test vectors over **35,000 standard deviations out-of-manifold**, causing LightGBM to misclassify attacks as `Recon`, while the FR5 demo skipped its 1-second dwell timer. After calibrating real 46-D centroids and stepping the epoch cleanly, every threat verified cleanly: **DDoS 99.89%**, **Mirai 98.92%**, **Brute Force 99.71%**, and **Web-Based 99.97%**."

### Slide 9 — Results / Demo (`~60s`)
`[POINT AT the benchmark table row by row]`
> "These are empirical results across **124,844 unseen real CICIoT2023 test flows**:
> - **LightGBM (FULL Tier):** Achieves **98.03% binary accuracy (0.9060 Macro-F1, 517.8 KB, 1.21 ms)** and **96.74% 8-class accuracy (0.8099 Macro-F1, 4.1 MB, 1.88 ms)**, lifting rare **Web-Based recall to 84.0%** and **Brute Force recall to 73.4%**.
> - **CompactMLP (REDUCED Tier):** Hits **83.38% accuracy** in just **132.1 µs** per single flow and **135.4 KB**—comfortably inside our **1.0 ms** real-time SLA.
> - **LogReg (MINIMAL Tier):** Emergency load-shedding tier running in **78.6 µs** and **5.3 KB** (**76.99%** accuracy).
> - **RandomForest (Baseline):** Achieves **95.24% accuracy**, yet consumes **48.5 MB** and **33.8 ms per streamed flow**—making **CompactMLP 256× faster** and **LogReg 429× faster** for live edge streaming.  
> I also want to be transparent about four Phase-1 boundaries: (1) we evaluated a balanced 277,369-row subset of the 5.49M-row file; (2) Phase-1 timings are x86 profiles prior to Phase-2 throttled hardware simulation; (3) Vercel runs verified pure-Python ML weights (`LightGBM`, `CompactMLP`, `LogReg` for binary & 8-class) inside serverless bundle limits while full `RandomForest`/`34class`/live `psutil` simulation run locally; and (4) 4-node linear **FedAvg** drops to **0.5201 Macro-F1** under non-IID skew, motivating Phase-2 non-linear federation."

### Slide 10 — Phase-1 Status and Phase-2 Plan (`~45s`)
`[POINT AT left — Completed ~70%, then right — Publication & Phase-2]`
> "So Phase-1 stands solidly at **~70% complete**, with Modules 1 & 2, 12 signed SHA-256 models, live Vercel hosting, and 24/24 tests verified.  
> For **Publication and Open-Source Status**, our **IEEE Conference Paper** manuscript is prepared, and the full codebase is live under the MIT License on GitHub alongside the public Vercel console.  
> For the remaining **30% Phase-2 roadmap (Jan–Apr 2027)**, aligned directly with the official RIO brief, we execute:
> 1. **Resource-constrained fog hardware simulation** (CPU/RAM-throttled containers replaying attacks and comparing energy, RAM, FPR, and latency vs. a central cloud WAN equivalent),
> 2. **Feature selection, pruning, and INT8 quantization** (shrinking 46 features to Top-15),
> 3. **Cross-dataset validation on UNSW-NB15** and non-linear federated upgrades (`FedProx` / `Fed-GBDT`), and
> 4. **Threshold policy tuning and final IEEE paper submission.**"

*(Optional 10-second bonus line **ONLY if examiner asks "Have you already started Phase-2?"**):*
> "Yes Sir—I have already prototyped the Phase-2 simulation harness in `src/hardware_sim.py` and `UNSW-NB15` loader (`82,332` real test flows). Under our `Fog-Pi4-Sim-256MB` simulation with `CompactMLP-INT8`, we already measured **37.5× lower latency** (**4.96 ms vs 186.13 ms** cloud WAN) and **119.7× lower energy** (**28.76 J vs 3,443.37 J** per 1,000 flows) while staying inside the **256 MB** RAM budget (**153.5 MB RSS**)."

### Slide 11 — Conclusion (`~30s`)
> "To conclude, Phase-1 of Fog-IDS delivers a complete, verified, sub-millisecond adaptive edge intrusion detection system—combining **98.03% / 96.74% LightGBM fidelity**, **132.1 µs / 78.6 µs** edge streaming speed, zero-flapping **FR5 hysteresis**, **SHA-256** integrity, **RFC3339** SIEM forensics, and **24/24** passing automated tests. Personally, this project taught me the critical gap between notebook metrics and production systems—catching data leakage, streaming vs. batch illusions, and out-of-manifold preset bugs."

### Slide 12 — Thank You (`~15s`)
`[POINT AT links at bottom]`
> "Thank you respected Examiners and Dr. Supreeth Sir for your time and guidance. All source code, OpenAPI Swagger docs, and the live Vercel SOC portal are linked on this slide. I am happy to show a quick live demo or take your questions."

---

## Part 2 — RIO Internship SEE Script (`8 Slides`, Target ~5–6 Minutes)

Deck: `RIO_SEE_Internship_Presentation_R23EA094.pptx` (Report: `RIO_Internship_SEE_Report_R23EA094.pdf`, 13 pages)

### Slide 1 — Title Slide (`~15s`)
> "Good morning Examiners and Dr. Supreeth Sir. I am **Raghunathareddy GR (R23EA094)**. I am presenting my Semester-7 **RIO Internship** work completed at the **Center for Emerging Computing Technologies, REVA University**, on **Fog-IDS**—aligned with **UN SDG 9 and SDG 7**."

### Slide 2 — Organisation and Team (`~35s`)
> "My internship was carried out at **CECT (RIO Track)**, School of C&SE, REVA University, which incubates applied smart-city engineering across AI/ML, Edge Computing, and Cybersecurity. Under the guidance of **Dr. Supreeth S**, I individually owned end-to-end engineering across Module 1 and Module 2, following weekly LMS checkpoints (**~30%, ~55%, and ~70%**)—including submitting Week-5 **6 days 1 hour early**—and structured root-cause debug reports for Bugs **B-01 to B-06**."

### Slide 3 — Assigned Module and Problem Statement (`~45s`)
`[POINT AT Four-Plane diagram]`
> "My assigned module was the **Edge AI Inference Pod, FR5 Dynamic Tier Switcher, FastAPI Gateway, and Automated Verification Pipeline**. The users are municipal SOC operators protecting traffic cameras, AMI power meters, and water SCADA gateways. They face two blockers: cloud-only IDS adds **>150 ms** lag under DDoS floods, while static Random Forest stalls at **33.8 ms (48.5 MB)**. My success criteria were ≥95% binary accuracy, >70% rare-attack recall, <150 KB reduced neural size, **<1.0 ms** streaming latency, and 100% passing tests—all achieved."

### Slide 4 — Tech Stack and My Contribution (`~45s`)
`[POINT AT 4-row table]`
> "Across the stack: **HTML5/CSS3/JS on Vercel & Streamlit** for the live SOC UI; **Python 3.12, FastAPI, LightGBM, CompactMLP, and LogReg** for sub-millisecond multi-tier triage; **CICIoT2023 + RFC3339 JSONL** for datasets and SIEM logging; and **Pytest, GitHub Actions, and SHA-256 manifests** for QA and security. My personal weekly contributions progressed from leak-free 46-D splits in Weeks 1–4, to FR5 hysteresis and Bugs B-01..B-05 in Weeks 5–8, to Vercel deployment, Bug B-06 calibration, and **24/24 tests** in Weeks 9–14."

### Slide 5 — Fundamentals: Baseline vs Now (`~45s`)
`[POINT AT 1-to-5 scores column]`
> "Tracking my core CS fundamentals from Week 1 onboarding to Semester-End:
> - **Data Structures & Algorithms:** `2 → 4` *(chunked two-pass sampling, burst hash splits, vectorized inference)*.
> - **Operating Systems:** `2 → 4` *(`psutil` CPU/RAM telemetry, FR5 dwell locking, Windows CP1252 UTF-8 fix)*.
> - **DBMS / Audit Storage:** `1 → 4` *(append-only RFC3339 JSONL SIEM logs—306 entries—and SHA-256 JSON manifests)*.
> - **Computer Networks:** `2 → 5` *(46 CICIoT2023 NetFlow features across TCP flags, IAT, and 33 real attacks)*.
> - **Assigned Tech Stack:** `1 → 5` *(FastAPI, LightGBM, CompactMLP, Streamlit, Pytest CI, Docker, Vercel)*.  
> Practically, this produced a **256×–429× streaming latency reduction** from Random Forest (**33.8 ms**) down to CompactMLP (**132.1 µs**) and LogReg (**78.6 µs**)."

### Slide 6 — Workplace Practices and Industry Tools (`~40s`)
`[POINT AT Coursera certificate badge / proof]`
> "I followed industry practices throughout: **PEP 8** modular code in `src/`, **Pydantic** API typing, mandatory **pytest** CI gates before merge, reproducible reports (`REPORT.md`, `RUNBOOK.md`), and **SHA-256** verification on 12/12 model artifacts. I also completed the verified Coursera certification **'Machine Learning for Cyber Threat & Anomaly Detection'** from **Macquarie University** (Verify ID: **`AMALSOI102EV`**, completed Dec 9, 2026) and applied its anomaly-detection and class-imbalance methods directly in Fog-IDS."

### Slide 7 — Reflection and Key Learnings (`~45s`)
> "This internship shifted my mindset from building notebook prototypes to engineering **latency-bounded production systems**. My toughest challenge was **Bug B-06**: default `10.0` continuous features shifted attack presets **>35,000 standard deviations** out of CICIoT2023 support, misclassifying threats as `Recon` while batch timing hid Random Forest's **33.8 ms** streaming bottleneck. Profiling true `N=1` rows, enforcing `load_models()`, and calibrating real 46-D centroids raised verified detection to **98.92%–99.97%** across all attacks and prepared me strongly for ML Systems and MLOps interviews."

### Slide 8 — What Next and Thank You (`~25s`)
> "Next, Phase-2 executes CPU/RAM-throttled fog hardware simulation measuring energy, RAM, FPR, and latency against a cloud equivalent, followed by feature-selection/INT8 quantization, UNSW-NB15 cross-dataset checks, non-linear federated learning, and our IEEE paper submission. Thank you for your time—I am ready for questions or a live demonstration."

---

## Part 3 — Exact Live Demo Walkthrough (Website + Terminal)

Run these **in exact order** when the examiners say *"Show us it working"*:

1. **Browser — Live Vercel 8-Tab Console** (`https://rio-project-smart-city.vercel.app/`) — *or double-click `START_DEMO.bat` for all 12 models + `34class` + `RandomForest` + live `psutil` simulation on `http://127.0.0.1:8000`*
   - **Tab 1 — Traffic Monitor:** Click **`DDoS-SYN`**, **`Mirai`**, **`Brute Force`**, **`SQL Injection`**, and **`Benign`** under *Inject burst* (or click **`Start Stream`** for 3s then **`Stop Stream`**). Point at `BLOCKED EVENTS` starting at `0` and incrementing strictly with the 4 municipal zone cards.
   - **Tab 2 — Tier Control (FR5):** Click **`Run 20→60→90→72→35% Sweep`**. Point at row 4 (`72% → MINIMAL / LogReg — HOLD — prevented flapping`).
   - **Tab 3 — Flow Inspector:** Switch preset to **`SqlInjection`** (`Web-Based`, `99.97%`), then **`BenignTraffic`** (green **`Benign Support`** XAI badges), then back to **`DDoS-SYN_Flood`** (red **`Attack Support`**). Click **`Add to Firewall Rules`**.
   - **Tab 4 — Firewall & SIEM:** Show the new rule added (`5 → 6`, persists on reload), plus live RFC3339 alerts loaded from `/api/v1/alerts`.
   - **Tab 5 — CSV Forensics:** Click **`Load Real CICIoT2023 Sample (200 Flows)`** to run real 200-flow CSV inference and show the green `Benign` donut slice and threat breakdown.
   - **Tab 6 — Benchmarks & Phase-2:** Click **`Compare vs. Cloud WAN`** (`37.53×` mean / `45.13×` p50 speedup, `119.7×` energy saved on `Fog-Pi4-Sim-256MB`), switch to `Fog-DDoS-Exhausted` / `LogReg-INT8`, test **`Evaluate Policy`** on `BenignTraffic` (`balanced_default`) vs `SqlInjection` (`zero_miss_edge`), and browse the 6 tables + 4 charts.
   - **Tab 7 — API Console:** Select `POST /api/v1/predict` → click **`Send Request`** (or open `/docs` tab: `https://rio-project-smart-city.vercel.app/docs`).
   - **Tab 8 — Architecture:** Walk through Planes 1 → 4 on the clean 8-class diagram.
   - *Say:* *"This is our live production Fog-IDS console running verified trained ML weights directly on Vercel—every chart, sweep, XAI attribution, CSV scan, and Phase-2 policy check runs live against real API endpoints."*

2. **Terminal — End-to-End Production Demo (`python run_production_demo.py`)**
   - *Point at the 6 steps printing live:*
     - `[STEP 1]` 12 SHA-256 verified models loaded
     - `[STEP 2]` `DDoS 99.89%`, `Mirai 98.92%`, `Brute Force 99.71%`, `Web-Based 99.97%`
     - `[STEP 3]` Top local XAI feature attributions (`IAT`, `Header_Length`, `Rate`, `Min`)
     - `[STEP 4]` CPU sweep: `20% FULL → 60% REDUCED → 90% MINIMAL → 72% HOLD (no flapping!) → 35% FULL`
     - `[STEP 5-6]` `200` real CICIoT2023 flows classified via `CompactMLP` and logged to `logs/alerts.jsonl`
   - *Say:* *"Notice CPU stepping from 90% down to 72%—because of the 5% downward hysteresis deadband, it holds MINIMAL tier cleanly instead of flapping back and forth, then recovers cleanly at 35%."*

3. **Terminal — Quick Audit, Phase-2 Sim & Pytest (if examiner asks for proof)**
   - Run `python cli.py audit` → shows `12/12 SHA-256 Checksums Valid`, RFC3339 SIEM alerts in `logs/alerts.jsonl`, `SYSTEM OPERATIONAL READINESS: 100%`.
   - Run `python cli.py simulate-fog --profile Fog-Pi4-Sim-256MB --model CompactMLP-INT8 --flows 50` → live single-core OS-isolated fog simulation (`p50 ~3.6 ms`, `0%` SLA miss, `~153 MB ≤ 256 MB`).
   - Run `python -m pytest -q` → **`66 passed`** (`24` Phase-1 core + `9` Phase-2 + `33` production hardening/security/metrics/real-data parity tests).

---

## Part 4 — Top 12 Tough Examiner Viva Q&A

1. **Q: Why not just use Random Forest everywhere? Its accuracy is 95.24%.**  
   *A:* In batch evaluation Random Forest looked fast (`5.05 µs/row`), but single-row live streaming (`N=1`) revealed **`33.76 ms` per packet** and **`48.5 MB`** size—which stalls gateway queues under bursts. LightGBM gives higher accuracy (**96.74%**) in **1.88 ms**, while CompactMLP (**132.1 µs, 135.4 KB**) and LogReg (**78.6 µs, 5.3 KB**) run **256×–429× faster** during CPU spikes.

2. **Q: How does FR5 stop rapid switching (flapping) when CPU hovers near 75%?**  
   *A:* Two mathematical guards in `src/tier_switcher.py`: an **asymmetric 5% downward deadband** (up at `45%` / `75%`, down only at `≤40%` / `≤70%`) **plus** a **1.0-second minimum dwell timer (τ)**. So oscillating at `72%` holds `MINIMAL` cleanly.

3. **Q: How did you prevent data leakage on CICIoT2023?**  
   *A:* Naive random row splitting places correlated burst packets from the same attack session in both train and test. I used disjoint chunked partitions checked by **MD5 digests** across **152,525 training** and **124,844 held-out test** flows.

4. **Q: How did you handle the extreme 2,595:1 imbalance between DDoS and Brute Force?**  
   *A:* Two-pass stratified balanced sampling (6,000-row cap per class on training memory limits) plus inverse-frequency **`class_weight='balanced'`** cost-sensitive weighting—lifting **Web-Based recall to 84.0%** and **Brute Force recall to 73.4%** without generating fake synthetic packets.

5. **Q: Explain Bug B-06—what actually went wrong?**  
   *A:* Our preset generator filled unspecified continuous features with `10.0`. Real CICIoT2023 `Drate` averages `8.76e-7`, so `10.0` shifted vectors **>35,000 standard deviations out-of-manifold**—causing LightGBM to output `Recon`. Calibrating real 46-D centroids and forcing `load_models()` lifted all four presets to **98.92%–99.97%**.

6. **Q: Why does Vercel Serverless not run native LightGBM directly?**  
   *A:* Native C++ `lightgbm` and `torch` wheels exceed Vercel Python Serverless unzipped bundle limits. So local/Docker fog gateways run full verified LightGBM/CompactMLP/LogReg (`api.py`), while `api/index.py` uses a lightweight pure-Python dispatcher preserving identical OpenAPI 3.1 contracts.

7. **Q: How do you protect model files from tampering on an exposed fog node?**  
   *A:* `src/model_registry.py` verifies every artifact's **SHA-256 digest** against `models/manifest.json` *before* calling `joblib.load`. Any single-byte tampering raises a `ValueError` immediately before pickle deserialization executes.

8. **Q: Why are your reports aligned with UN SDG 9 and SDG 7 (and not just SDG 11)?**  
   *A:* **SDG 9** covers resilient, secure digital infrastructure (protecting civic IoT/SCADA networks from DDoS blackouts), and **SDG 7** covers energy-efficient computing (replacing power-hungry cloud backhaul and heavy 48.5 MB ensembles with sub-150 KB, sub-millisecond fog triage).

9. **Q: What happens if a sensor sends `NaN` or `+inf` values (e.g., zero-duration flow)?**  
   *A:* Every REST dict/list and CSV matrix passes through `sanitize_feature_matrix()` inside `src/schema.py`, clamping `NaN`, `+inf`, and `-inf` deterministically to `0.0` before `StandardScaler` runs—preventing runtime crashes.

10. **Q: Is Phase-2 real physical Raspberry Pi hardware or hardware simulation?**  
    *A:* Aligned with the official RIO topic (*"resource-constrained hardware simulation or physical device"*), Phase-2 uses **OS-isolated hardware simulation** (CPU-affinity/RAM-capped fog profile + parametric ARM Cortex-A72 TDP energy and WAN RTT models) compared directly against a central cloud baseline—transparently documented without fabricating physical sensor wattage.

11. **Q: Why did linear `FedAvg` drop to `0.5201` Macro-F1 across 4 fog nodes?**  
    *A:* When IoT attack classes are unevenly split across nodes (**non-IID skew**), linearly averaging local weights destroys non-linear decision boundaries. That directly motivates Phase-2's non-linear **FedProx** and **Federated GBDT** ensembles.

12. **Q: What makes your logs SIEM-ready?**  
    *A:* `src/security_logger.py` writes append-only **RFC3339 UTC timestamped JSONL** records (`logs/alerts.jsonl`, **306 verified alerts**) containing `node_id`, threat category, severity, confidence, `latency_us`, and snapshot metadata—ready for ingestion into Splunk, ELK, or Wazuh.

---

## Part 5 — One-Glance Numbers Cheat Sheet & Pre-Viva Checklist

| Metric / Item | Exact Verified Value |
| :--- | :--- |
| **Dataset & Features** | CICIoT2023 — `46` features (`21` binary flags + `25` continuous), `277,369` balanced flows (`152,525` train / `124,844` test) |
| **Raw Class Skew** | `5,491,971` train rows: DDoS `72.81%`, DoS `17.31%`, Mirai `5.64%`, Benign `2.36%`, Spoofing `1.05%`, Recon `0.76%`, Web `0.051%`, Brute Force `0.028%` |
| **LightGBM (FULL)** | Binary: **`98.03%`** (`0.9060` F1, `517.8 KB`, `1,214.8 µs`) · 8-Cls: **`96.74%`** (`0.8099` F1, `4.1 MB`, `1,876.0 µs`, Web **`84.0%`**, Brute **`73.4%`**) |
| **CompactMLP (REDUCED)** | 8-Cls: **`83.38%`** (`0.6432` F1, **`135.4 KB`**, **`132.1 µs`** streaming, `256×` faster than RF) |
| **LogReg (MINIMAL)** | 8-Cls: **`76.99%`** (`0.5480` F1, **`5.3 KB`**, **`78.6 µs`** streaming, `429×` faster than RF) |
| **RandomForest (Baseline)** | 8-Cls: `95.24%` (`0.7660` F1, **`48.5 MB`**, **`33,755.7 µs` / `33.8 ms`** streaming vs `5.05 µs` batch) |
| **FR5 Hysteresis Params** | `T_low = 45%`, `T_high = 75%`, `ΔH = 5.0%` (recover at `≤40%` / `≤70%`), `τ = 1.0 s` dwell |
| **Linear FedAvg (Phase-1)** | Centralized `95.32%` (`0.7678` F1) · Per-Node `95.50%` (`0.7790` F1) · FedAvg `75.84%` (**`0.5201`** F1) |
| **QA, Security & SIEM** | **`24/24`** Phase-1 core / **`66/66`** total repo pytest · **`12/12`** Phase-1 + **`4/4`** Phase-2 SHA-256 valid · **`500+`** RFC3339 alerts (rotating JSONL) |
| **Phase-1 Calibrated Demo** | DDoS `99.89%`, Mirai `98.92%`, Brute Force `99.71%`, Web `99.97%` · Batch `200` flows in `0.185s` (`1,082.9 flows/sec`) |
| **Coursera Cert (Internship)** | *Machine Learning for Cyber Threat & Anomaly Detection* — Macquarie Univ. (`AMALSOI102EV`, Dec 9, 2026) |
| **LMS Proof** | Week-5 (~55%) submitted **6 days 1 hour early** on Nov 8, 2026 |
| **Phase-2 Teaser (if asked)** | `Fog-Pi4-Sim-256MB` (`CompactMLP-INT8`) vs Cloud WAN: **`37.5×`** lower latency (`4.96 vs 186.13 ms`), **`119.7×`** lower energy (`28.76 vs 3,443.37 J/1k flows`), `UNSW-NB15` (`82,332` test flows) |

**Pre-Viva Checklist (5 Minutes Before Entering Room):**
- [ ] Fill `Course Code:` and Dr. Supreeth S's `Mobile No:` on Page 1 of printed reports; collect pen remarks & signatures.
- [ ] Open `https://rio-project-smart-city.vercel.app/` and `https://rio-project-smart-city.vercel.app/docs` in browser tabs to wake serverless cold start.
- [ ] Open terminal in `c:\Users\raghu\RIO_PROJECT-SMART_CITY-` ready to run `python run_production_demo.py`.
- [ ] Keep **both** `Major_Project_Phase1_SEE_Presentation_R23EA094.pdf` and `RIO_SEE_Internship_Presentation_R23EA094.pdf` open as backup if PowerPoint stalls.
