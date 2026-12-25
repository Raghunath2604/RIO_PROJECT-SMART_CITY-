# REVA University Phase-1 SEE — Rubrics Breakdown, Viva Pitch Scripts & Live Demo Runbook

**Candidate:** `RAGHUNATHAREDDY GR` (`SRN: R23EA094`, Section `B`, Sem `7`, AY `2026-27`)  
**Program:** `B.Tech. in Computer Science and Engineering (AI & ML)` — School of C&SE, REVA University  
**Guide:** `Dr. Supreeth S` (`Associate Professor, School of C&SE, REVA University`)  
**Center:** `Center for Emerging Computing Technologies (RIO), School of C&SE, REVA University`  
**Topic / Title:** `Smart City IoT Intrusion Detection System with Sub-Millisecond Fog Triage (Fog-IDS)` — implementing *"Resource-Aware Intrusion Detection Systems (IDS) for Fog Nodes using Lightweight Machine Learning Techniques"*  
**UN SDGs:** `SDG 9` (`Industry, Innovation & Infrastructure`) & `SDG 7` (`Affordable & Clean Energy`)

---

## 1. Delivered SEE File Inventory (Identical in `docs/` and `C:\Users\raghu\Downloads\`)

| Deliverable | Word / PPTX Editable | Final PDF Ready to Print | Pages / Slides | Key Verified Highlights |
| :--- | :--- | :--- | :--- | :--- |
| **Major Project Phase-1 SEE Report** | `Major_Project_Phase1_SEE_Report_R23EA094.docx` | `Major_Project_Phase1_SEE_Report_R23EA094.pdf` | **28 Pages** (`1/28..28/28`) | Table 0 filled cleanly (uniform TNR & centered R05), signed `I/my/me` Declaration, hierarchical TOC, Ch. 1–8 + `Fig. 6.3(a)–(c)` B-01..B-03 proofs + dedicated 1-page Ch. 9 Conclusion (p. 27) + dedicated References (p. 28) + `Figure 8.1` REVA LMS proof |
| **Internship Phase-1 SEE Report** | `RIO_Internship_SEE_Report_R23EA094.docx` | `RIO_Internship_SEE_Report_R23EA094.pdf` | **13 Pages** (`1/13..13/13`) | Table 0 filled cleanly (uniform TNR), `I/my/me` Declaration, updated TOC, Ch. 1–5 + dedicated 1-page Ch. 6 Conclusion (p. 12) + dedicated References (p. 13) + verified Coursera `AMALSOI102EV` + `Figure 4.2` REVA LMS proof + `Table 5.2` Demo Script |
| **Major Project Phase-1 SEE PPTX** | `Major_Project_Phase1_SEE_Presentation_R23EA094.pptx` | `Major_Project_Phase1_SEE_Presentation_R23EA094.pdf` | **12 Slides** | Exact official template + twin SDG 9 & 7 badge + `architecture.png` + Flowchart/UML/DFD + B-06 & 24/24 proof + Slide 10 Pub/Phase-2 |
| **Internship Phase-1 SEE PPTX** | `RIO_SEE_Internship_Presentation_R23EA094.pptx` | `RIO_SEE_Internship_Presentation_R23EA094.pdf` | **8 Slides** | Exact official template + RIO Center/Team + Module Architecture + 4-row Stack + 5-row Fundamentals + Coursera/QA proof |

> **Pre-Print Checklist Before Spiral Binding:**  
> 1. Fill in your exact university `Course Code:` and guide `Dr. Supreeth S`'s `Mobile No:` on Page 1 Table 0 (left cleanly editable as requested).  
> 2. Present Page 1 (`Remarks by Guide` & `Guide Signature`) and Page 2 (`Declaration`) to `Dr. Supreeth S` and the HoD / Director for physical pen remarks and signatures (using the milestone review summary in Section 7 below if needed).

---

## 2. Official Rubric Alignment Matrix (`100 + 100 Marks`)

### A. Major Project Phase-1 SEE Rubric (`SEE_Rubrics_Project-2026.docx` = `100 Marks`)

| Criterion | Official Description | Max Marks | How Fog-IDS Captures Full Marks | Exact Report & Slide Proof |
| :---: | :--- | :---: | :--- | :--- |
| **a** | **Literature survey and requirement analysis** | **15** | Exposes exact CICIoT2023 limitations (Neto et al. 2023), 1,400:1 class skew (`DDoS` 72.81% vs `Brute Force` 0.028%), `+15.8%` random-split leakage inflation, and FR1–FR8 + NFR1–NFR4 specs. | **Report:** Ch. 1–2, Tables 2.1–2.3<br>**PPTX:** Slides 2, 3, 4 |
| **b** | **System and detailed design** | **20** | Four-plane system diagram (`assets/architecture.png`) 1:1 aligned with Flowchart (`see_flowchart.png`), UML Sequence (`see_uml_sequence.png`), Level-0/1 DFD (`see_dfd.png`), and exact FR5 hysteresis bounds (`45%/75%`, `5%`, `1.0 s`). | **Report:** Ch. 3–4, Figs. 3.1, 4.1–4.3<br>**PPTX:** Slides 5 & 6 |
| **c** | **Implementation and functionality** | **20** | Full-stack M1 + M2 working end-to-end: 46-feature extractor, 12 signed SHA-256 models, `tier_switcher.py`, FastAPI `/api/v1/predict/adaptive`, CLI SIEM (`logs/alerts.jsonl` — `274+` alerts audited), Streamlit & live Vercel SOC UI (`HTTP 200`). | **Report:** Ch. 5, Figs. 5.1–5.5, Table 5.1<br>**PPTX:** Slides 7 & 9 |
| **d** | **Testing, debugging and integration** | **20** | **24 / 24 pytest pass (`100%`)** covering functional, edge/hysteresis (`[20%, 60%, 90%, 72%, 35%]`), and negative checks (`HTTP 422`), plus root-cause diagnosis & fix of Bugs `B-01..B-06` (`Drate=10` vs `8.76e-7` manifold calibration -> `99.89%` DDoS, `99.97%` Web). | **Report:** Ch. 6, Tables 6.1–6.2, Figs. 6.1–6.2<br>**PPTX:** Slide 8 |
| **e** | **Viva, project documentation, Publication/Patent/Start Up Progress** | **25** | Spiral-ready 28-page SEE Report with populated TOC & dynamic footers (`1/28..28/28`), dedicated 1-page Conclusion (Ch. 9) & References, `Fig. 6.3(a)–(c)` W5 proofs, IEEE Conference Paper manuscript in preparation, Open-Source MIT GitHub repo (`Raghunath2604`), live Vercel portal, honest Phase-1 limits (~70%) & Jan–Apr 2027 Phase-2 hardware simulation plan. | **Report:** Ch. 7–9, Tables 7.1–9.1, Fig. 8.1<br>**PPTX:** Slides 10, 11, 12 + Live Demo |

---

### B. Internship Phase-1 SEE Rubric (`SEE_Rubrics-Internship-2026.docx` = `100 Marks`)

| Criterion | Official Description | Max Marks | How Your RIO Evidence Captures Full Marks | Exact Report & Slide Proof |
| :---: | :--- | :---: | :--- | :--- |
| **a** | **Organizational exposure and module understanding** | **20** | Clear articulation of **Center for Emerging Computing Technologies (RIO)** (`School of C&SE, REVA University`), supervision under `Dr. Supreeth S`, individual integration across Module 1 & Module 2, and problem/user definition for Smart City Fog Gateways (SDG 9 & 7). | **Report:** Ch. 1 (`1.1–1.4`)<br>**PPTX:** Slides 2 & 3 |
| **b** | **Technical fundamentals and placement-aligned proficiency** | **20** | Explicit Baseline (1–5) vs Now (1–5) progression across DSA (`2->4`), OS (`2->4`), DBMS / Audit Storage (`1->4`), Networks (`2->5`), and Stack (`1->5`), backed by a **256x–430x** latency reduction (`RF 33.8 ms` -> `CompactMLP 132.1 us` / `LogReg 78.6 us`). | **Report:** Ch. 2, Fig. 2.1<br>**PPTX:** Slides 4 & 5 |
| **c** | **Workplace practices, documentation and industry tools** | **20** | PEP 8 modular structure, Pydantic typing, SHA-256 `manifest.json` integrity, RFC3339 SIEM JSONL logging (`logs/alerts.jsonl`), GitHub workflow, `24/24` pytest QA, and verified Coursera certificate `"Machine Learning for Cyber Threat & Anomaly Detection"` (`Macquarie University`, `AMALSOI102EV`). | **Report:** Ch. 3, Fig. 3.1<br>**PPTX:** Slide 6 |
| **d** | **Guide and stakeholder feedback and professional conduct** | **20** | Weekly review cadence across `~30%`, `~55%`, `~70%` checkpoints, mentor-verified bug remediation (`B-01..B-06`), honest reporting of limitations (x86 timing prior to Phase-2 simulation, non-IID FedAvg), and verified REVA LMS timeline (`Sep 15–Nov 8, 2026`). | **Report:** Ch. 4 (`4.1–4.4`), Table 4.1, Fig. 4.2<br>**PPTX:** Slides 2 & 7 |
| **e** | **Placement readiness, reflection and capstone showcase** | **20** | Mature root-cause reflection on solving Bug `B-06` manifold drift & FR5 demo lock, MLOps/Edge portfolio positioning for placement interviews, live Vercel + Swagger + CLI showcase plan, and Phase-2 ARM/IEEE execution roadmap. | **Report:** Ch. 5–6, Figs. 5.1, 6.1<br>**PPTX:** Slides 7 & 8 |

---

## 3. Slide-by-Slide Speaking Script: Major Project Phase-1 SEE (`12 Slides` — Target ~8–10 Mins)

- **Slide 1 — Title Slide (~20s):**  
  *"Good morning respected Examiners and my Guide Dr. Supreeth Sir. I am Raghunathareddy GR, SRN R23EA094, from 7th Semester CSE AI & ML. Today I am presenting Phase-1 of my Major Project: **Fog-IDS** — a Smart City IoT Intrusion Detection System delivering sub-millisecond triage at the edge, aligned with **UN SDG 9** (Resilient Infrastructure) and **SDG 7** (Energy-Efficient Compute)."*

- **Slide 2 — Introduction (~45s):**  
  *"Municipal smart-city sensors — traffic intersections, water SCADA, smart grids — are routinely targeted by high-volume DDoS floods (72.81% of CICIoT2023 traffic) and botnets like Mirai. Sending raw telemetry to a central cloud creates over 150 ms of WAN latency and saturates backhaul links. Conversely, heavy edge ensembles like Random Forest take **33.8 ms per streamed flow**, starving gateway CPUs. **Fog-IDS** solves both by combining leak-free 46-feature LightGBM triage (**98.03% binary**, **96.74% 8-class**) with sub-millisecond **CompactMLP (132.1 µs)** and **LogReg (78.6 µs)** tiers managed by our FR5 CPU hysteresis engine, fully verified across **24/24 tests**."*

- **Slide 3 — Literature Gaps & Requirements (~45s):**  
  *"Reviewing CICIoT2023 (Neto et al.) and signature/cloud IDS works exposed three engineering gaps: first, a **1,400:1 class imbalance** between DDoS and Brute Force; second, naive random train/test splits leak correlated flows, artificially inflating macro-F1 by **+15.8%** — which we prevented using disjoint MD5-checked splits (**152,525 train / 124,844 test**); third, zero adaptability to gateway CPU spikes. On the right, our **FR1–FR8** cover 12 signed SHA-256 models, FR5 switching, FastAPI REST, RFC3339 SIEM logging (`logs/alerts.jsonl`), and Vercel UI; our **NFRs** guarantee `<1 ms` compact inference and `<200 KB` compact footprints."*

- **Slide 4 — Problem Statement & Objectives (~40s):**  
  *"In one sentence, our problem is: how to classify multi-vector IoT cyber intrusions within sub-millisecond fog latency and tight edge CPU limits without leakage, minority starvation, or switching oscillation. Our four measurable objectives map directly to Phase-1 deliverables: leak-free multi-task benchmarking, `<1 ms` compact compression, hysteresis-stabilized FR5 control (**45% / 75% thresholds, 5% buffer, 1.0 s dwell**), and production REST + cloud deployment."*

- **Slide 5 — System Design (~55s):**  
  *"This Four-Plane architecture diagram (`assets/architecture.png`) shows the complete data flow. Plane 1 (`schema.py` & `flow_collector.py`) extracts and sanitizes 46 NetFlow features (`+inf/NaN -> 0.0`). Plane 2 (`tier_switcher.py`) reads live CPU telemetry against the FR5 hysteresis state machine. Plane 3 (`infer.py` & `model_registry.py`) loads SHA-256 verified models (`LightGBM`, `CompactMLP`, or `LogReg`). Plane 4 persists RFC3339 SIEM JSONL alerts (`logs/alerts.jsonl`), local XAI attribution, and serves the **FastAPI `/api/v1/predict/adaptive`** gateway + live **Vercel Edge SOC UI**."*

- **Slide 6 — Detailed Design (~50s):**  
  *"On the detailed design slide, we maintain strict 1:1 traceability across three views matching our code symbols. Left: the **Flowchart** shows how a flow passes `sanitize_feature_matrix()`, checks the 1.0 s dwell timer `tau`, and switches or holds tier without thrashing. Center: the **UML Sequence** traces a live HTTP POST through `FogInferenceEngine.predict()`, `AdaptiveTierSwitcher`, SHA-256 verification, and SIEM audit logging. Right: the **Level-0 / Level-1 DFD** decomposes the 46-D scaler (`D1`), 12-model registry (`D2`), and SIEM log store (`D3`)."*

- **Slide 7 — Implementation Progress (~45s):**  
  *"Phase-1 reached **~70% completion** across three audited milestones: at **30%**, we locked the 46-feature leak-free CICIoT2023 pipeline and 12 SHA-256 models; at **55%**, we built the FR5 switcher, CLI SIEM, FastAPI API, and squashed Bugs `B-01..B-05`; at **70%**, we integrated Module 1 and Module 2, deployed live on **Vercel (`HTTP 200`)** and **GitHub**, and resolved Bug `B-06` preset manifold calibration — shown in these three live browser captures below."*

- **Slide 8 — Testing & Bug Fixes (~60s):**  
  *"Our verification suite covers functional, edge/hysteresis, and negative tests (`HTTP 422` on malformed payloads), passing **24 of 24 pytest cases in 9.42s** (live terminal proof top-right). Let me highlight our sharpest debug catch — **Bug B-06**: originally, `get_preset_attack_samples()` filled unspecified continuous features with `10.0`. Compared to CICIoT2023's true `Drate` mean (`8.76e-7`), that shifted DDoS, Mirai, and SQLInjection vectors over **35,000 standard deviations out-of-manifold**, causing LightGBM to misclassify everything as `Recon`, while `FogInferenceEngine` also skipped `load_models()` when the cache file was absent. We enforced `load_models()`, calibrated 46-D attack centroids against CICIoT2023, stepped the FR5 dwell demo, and verified exact classification: **DDoS 99.89%, Mirai 98.92%, Brute Force 99.71%, Web-Based 99.97%**."*

- **Slide 9 — Results / Demo (~55s):**  
  *"This table summarizes empirical performance across **124,844 held-out test flows**: **LightGBM** leads peak accuracy at **98.03% binary / 96.74% 8-class (`0.8099` Macro-F1)** with **84.0% Web** and **73.4% Brute Force** recall. Under moderate load, **CompactMLP** runs in **132.1 µs (`135.4 KB`, `83.38%` Acc)**, and under severe CPU spikes, **LogReg** drops to **78.6 µs (`5.3 KB`, `76.99%` Acc)** — over **429x faster** than Random Forest (**33.8 ms / 48.5 MB**, unviable for real-time edge streaming). We also state four honest Phase-1 limitations: evaluation uses a 277,369 balanced sample; timing was profiled on x86 prior to Phase-2 CPU/RAM-throttled hardware simulation; Vercel uses a compact heuristic edge runtime without native LightGBM C++ binaries; and non-IID FedAvg drops to `0.5201` Macro-F1."*

- **Slide 10 — Phase-1 Status & Phase-2 Plan (~45s):**  
  *"Summarizing Phase-1 status: **~70% is complete and tested** (Modules 1 & 2, 12 signed models, 24/24 tests). For **Publication / Patent / Start-Up Status**, our IEEE Conference Paper (*Sub-Millisecond Adaptive ML Triage for Smart City Fog IDS*) is in preparation alongside our active MIT open-source GitHub repo and live Vercel web console. In **Phase-2 (Jan–Apr 2027)**, aligned directly with the official RIO brief, we run resource-constrained fog hardware simulation (CPU/RAM-throttled Docker/QEMU containers replaying malware/DDoS flows and comparing energy, RAM, FPR, and latency vs cloud), apply feature selection and quantization, improve non-IID FedAvg, and submit the IEEE paper."*

- **Slide 11 — Conclusion (~30s):**  
  *"To conclude, Phase-1 delivered a verified sub-millisecond adaptive edge IDS uniting strong ML accuracy, OS-level stability, and production MLOps parity. Personally, I learned to catch hidden `+15.8%` leakage traps, out-of-manifold feature shifts (`B-06`), and streaming vs batch timing distortions — positioning us cleanly for Phase-2 throttled hardware simulation, quantization ablation, and IEEE submission."*

- **Slide 12 — Thank You (~15s):**  
  *"Thank you for your time and feedback. All code, API Swagger docs, and the live Vercel console are linked here (`raghunathareddygr94@gmail.com` | `github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-` | `rio-project-smart-city.vercel.app`). I am ready to run the live demo or take questions."*

---

## 4. Slide-by-Slide Speaking Script: Internship Phase-1 SEE (`8 Slides` — Target ~5–6 Mins)

- **Slide 1 — Title Slide (~15s):** Introduce **Fog-IDS** internship engagement under **Dr. Supreeth S** at the **RIO Center**, REVA University, aligned with **UN SDG 9 & 7**.
- **Slide 2 — Organisation & Team (~40s):** Highlight how the **RIO Center** bridges academic AI/IoT research with deployable smart-city prototypes, your individual integration ownership across Module 1 & Module 2, and weekly mentor code-review cadence (`~30%/~55%/~70%` checkpoints, Markdown bug reports `B-01..B-06`).
- **Slide 3 — Assigned Module & Problem Statement (~45s):** Walk through the Four-Plane architecture graphic (`assets/architecture.png`), showing why Municipal SOC operators need sub-ms fog triage instead of `>150 ms` cloud RTT or `33.8 ms` (`48.5 MB`) Random Forest CPU stalls.
- **Slide 4 — Tech Stack & My Contribution (~50s):** Walk across the 4-layer stack (`Vercel JS/Streamlit`, `FastAPI/LightGBM/CompactMLP`, `CICIoT2023/RFC3339 JSONL`, `Pytest/SHA-256`) and highlight weekly contributions (`Weeks 1-4` leak-free models -> `Weeks 5-8` FR5 & `B-01..B-05` -> `Weeks 9-14` Vercel + `B-06` calibration + `24/24` tests) grounded by the live Vercel & CLI proof cards below.
- **Slide 5 — Fundamentals: Baseline vs Now (~45s):** Contrast baseline (`1–2`) vs current (`4–5`) across DSA (`2->4`), OS (`2->4`), DBMS (`1->4`), Computer Networks (`2->5`), and Stack (`1->5`) — emphasizing the concrete **256x–429x** latency reduction (`33.8 ms` -> `132.1 µs` / `78.6 µs`).
- **Slide 6 — Workplace Practices & Industry Tools (~45s):** Cite PEP 8 modular standards, Pydantic schemas, SHA-256 artifact manifests (`12/12`), RFC3339 SIEM audit (`274+` alerts in `logs/alerts.jsonl`), `24/24` pytest gate, and verified Coursera certificate `"Machine Learning for Cyber Threat & Anomaly Detection"` (`Macquarie University`, Completed `Dec 9, 2026`, Verify ID: `AMALSOI102EV`).
- **Slide 7 — Reflection & Key Learnings (~50s):** Present your strongest engineering story: diagnosing why presets misclassified as `Recon` (`B-06` `Drate=10` vs `8.76e-7`) and why the FR5 demo failed to transition, rebuilding 46-D centroids, enforcing `load_models()`, and reaching `99.89%–99.97%` verified confidence.
- **Slide 8 — What Next & Thank You (~25s):** State Phase-2 CPU/RAM-throttled Linux/Docker fog hardware simulation (energy, RAM, FPR & cloud-vs-fog latency comparison), feature selection/quantization & FedAvg improvements, IEEE paper submission, and placement readiness for AI/ML Systems Engineer roles.

---

## 5. High-Yield Examiner Viva Q&A Playbook

1. **Q: Why did you choose LightGBM + CompactMLP + LogReg instead of Random Forest?**  
   *A:* In offline batch evaluation Random Forest looked fast (`~5 µs/row`), but true single-row streaming (`src/profile_model.py`) exposed **`33,755.7 µs` (`33.8 ms`)** per flow and **`48.5 MB`** size (`48,522.0 KB`) — exhausting edge CPUs under burst traffic. LightGBM gives higher accuracy (`96.74%` vs `95.24%`) in `1,876.0 µs`, while CompactMLP (`132.1 µs`, `135.4 KB`, `83.38%` Acc) and LogReg (`78.6 µs`, `5.3 KB`, `76.99%` Acc) deliver `256x–429x` lower latency during high-CPU contention.
2. **Q: How does your FR5 Adaptive Switcher prevent rapid toggling (flapping)?**  
   *A:* In `src/tier_switcher.py`, we use asymmetric deadband hysteresis: upward escalations trigger cleanly at `45%` (`FULL -> REDUCED`) and `75%` (`REDUCED -> MINIMAL`), while downward recovery requires a `5%` hysteresis margin (`<= 70%` and `<= 40%`) **plus** a `1.0 s` minimum dwell timer (`dwell_time_seconds = 1.0`). Even at `72%` CPU, the system holds `MINIMAL` cleanly instead of oscillating.
3. **Q: How did you prove there is zero data leakage in your CICIoT2023 split?**  
   *A:* Random splitting across time-correlated NetFlow sessions leaks near-identical sibling packets between train and test, inflating 8-class LightGBM macro-F1 by **`+15.8%`**. We isolated `152,525` train and `124,844` test records across strict disjoint CSV partitions verified via MD5 row hashing.
4. **Q: What caused Bug `B-06` and how did you prove the fix?**  
   *A:* Preset generator `get_preset_attack_samples()` defaulted unspecified continuous features to `10.0`. Because real CICIoT2023 `Drate` averages `8.76e-7` (`std=2.81e-4`), `10.0` placed vectors `>35,000` standard deviations away from training support. Replacing defaults with true 46-D attack centroids (`src/infer.py`), forcing `load_models()`, and adding `test_calibrated_preset_predictions` (`tests/test_api.py`) raised DDoS to `99.89%`, Mirai to `98.92%`, Brute Force to `99.71%`, and Web-Based to `99.97%` (`24/24` tests passing).
5. **Q: Why does Vercel Serverless use a compact fallback instead of `lightgbm`?**  
   *A:* Vercel Python Serverless Functions enforce tight unzipped bundle limits; packing native C++ `lightgbm` and `torch` wheels exceeds serverless cold-start size caps. So local/edge fog deployments run full native LightGBM/PyTorch (`api.py`), while `api/index.py` runs an ultra-lightweight pure-Python triage runtime preserving schema parity (`tests/test_api.py`).
6. **Q: What are your honest Phase-1 limitations and Phase-2 plan?**  
   *A:* Four transparent boundaries aligned with our official RIO brief (*hardware simulation or physical device*): balanced `277,369`-row subset vs raw 5.49M `train.csv`; x86 latency benchmarking before Phase-2 resource-constrained Linux/Docker hardware simulation (`Jan 2027`, measuring power/energy, RAM, FPR, and latency against a cloud equivalent); compact serverless heuristics on Vercel; and feature-selection/quantization plus non-IID FedAvg fixes (`Feb 2027`) ahead of our IEEE manuscript in `Mar 2027`.

---

## 6. Live Demo Command & URL Checklist (Run in 90 Seconds During Viva!)

Run from `c:\Users\raghu\RIO_PROJECT-SMART_CITY-`:

1. **Automated QA Proof (24/24):**  
   `python -m pytest -q`  
   *Expected:* `24 passed` in ~10–35s.
2. **SHA-256 Registry & SIEM Health Audit:**  
   `python cli.py audit`  
   *Expected:* `Exit 0` — `12/12 SHA-256 Checksums Valid`, `46 Features`, `FR5 PASS`, `274+ RFC3339 security alerts in logs/alerts.jsonl` (`100%` operational readiness, growing per run).
3. **Full End-to-End Inference + FR5 Switching Demo:**  
   `python run_production_demo.py`  
   *Expected:* `DDoS 99.89%`, `Mirai 98.92%`, `Brute Force 99.71%`, `Web-Based 99.97%`, FR5 stepping `FULL -> REDUCED -> MINIMAL -> Hold(72%) -> FULL`, batch `200 flows` at `~1,080+ flows/sec`.
4. **Master All-in-One Check (Pytest + API + Adaptive):**  
   `python verify_all_live.py`  
   *Expected:* `ALL LIVE VERIFICATIONS COMPLETED SUCCESSFULLY!`
5. **Live Browser Endpoints:**  
   - Production Vercel SOC Dashboard: https://rio-project-smart-city.vercel.app/  
   - Interactive FastAPI Swagger Docs: https://rio-project-smart-city.vercel.app/docs  
   - GitHub Repository: https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-

---

## 7. Summary for Physical Guide Remarks Sign-Off (`Page 1 Table 0`)

- **Verified LMS Checkpoints (`Sep 15 – Nov 8, 2026`):** Weeks 1–4 milestones completed cleanly on REVA LMS; Week-5 (~55% Refinement & Debug Report) submitted **6 days 1 hour early** (`Nov 8, 2026`).
- **Draft Suggested Wording Reference for Guide (`Dr. Supreeth S`):** *"Phase-1 (~70%) completed satisfactorily with leak-free CICIoT2023 modeling (LightGBM 98.03% binary / 96.74% 8-class), sub-ms CompactMLP/LogReg tiers, FR5 hysteresis validation, `24/24` passing tests, and live Vercel deployment; approved to proceed to Phase-2 hardware simulation and evaluation."*
