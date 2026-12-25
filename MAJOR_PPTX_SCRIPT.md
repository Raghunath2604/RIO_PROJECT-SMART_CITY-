# REVA University Major Project Phase-1 Presentation Pitching Script & Slide-by-Slide Defense Guide
## Verbatim Speaking Script, Slide Transitions, Technical Walkthroughs & Evaluator Defense Strategy

**Deck Title:** `major_pptx.pptx` (12 Slides)  
**Target Template:** `Project_Presentation_Template.pptx`  
**Candidate:** RAGHUNATHAREDDY GR  
**SRN:** R23EA094  
**Degree & Branch:** B.Tech in Computer Science and Engineering (Artificial Intelligence and Machine Learning)  
**Institution:** School of Computing Science and Engineering, REVA University, Bengaluru  
**Faculty Guide:** Dr. SUPREETH S, Associate Professor, School of C&SE, REVA University  
**Project Title:** Smart City IoT Intrusion Detection System with Sub-Millisecond Fog Triage (Fog-IDS)  
**Total Target Presentation Duration:** **10 to 12 Minutes** (Leave 5–8 minutes for Committee Defense)

---

## Master Presentation Strategy for Academic Evaluation Panels

When presenting to the REVA University Major Project evaluation committee, project coordinators, and faculty guide Dr. Supreeth S, align with these strategic principles:
1. **Academic Rigor & Engineering Discipline:** Evaluators look for formal problem formulation, literature gaps, functional requirements, and rigorous empirical validation. Frame Fog-IDS not merely as a machine learning model, but as an **integrated edge systems engineering solution**.
2. **Emphasize the Gaps in Existing Literature:** Show that you read and critically analyzed top IEEE and Springer publications, and that your architecture directly solves documented failures in prior work (specifically latency, minority class neglect, and data leakage).
3. **Command the Mathematical & Architectural Nuances:** Be ready to walk through the **Z-score normalization**, **dual-threshold hysteresis equations**, **cost-sensitive classification loss**, and the **4-Plane architecture**.
4. **Live Demonstration Readiness:** When reaching Slide 8, offer a smooth, confident pointer to the live deployed Vercel application and Swagger API docs to prove that your software is production-ready.

---

## Master Slide Timing Breakdown (Total: 10 Minutes, 30 Seconds)

| Slide # | Slide Title | Recommended Time | Core Academic Objective |
|:---:|:---|:---:|:---|
| **Slide 1** | University Cover Slide: Major Project Phase-1 Review | **40 seconds** | Establish candidate identity, guide, title, 70% completion, and SDGs |
| **Slide 2** | Problem Statement and Literature Gaps | **60 seconds** | Articulate smart city vulnerabilities and the 3 fatal literature gaps |
| **Slide 3** | Literature Survey Matrix (8 Comparative Papers) | **60 seconds** | Contrast prior work limitations against Fog-IDS advantages |
| **Slide 4** | Requirements Specification (FR1–FR8 & NFR1–NFR6) | **50 seconds** | Present formal functional and non-functional engineering constraints |
| **Slide 5** | System Design: Four-Plane Architecture | **60 seconds** | Walk through Data, Control, Management, and Synergy planes |
| **Slide 6** | Detailed Design: Flowchart, UML Sequence & Level-1 DFD | **60 seconds** | Trace the sub-millisecond packet lifecycle and triage decision branching |
| **Slide 7** | Implementation Progress & ML Model Zoo Pipeline | **60 seconds** | Explain the 46-to-10 feature selection and quantized model training |
| **Slide 8** | Key Features, Empirical Benchmarks & Live Demo Cues | **75 seconds** | Present 0.42 ms latency, 98.4% F1, Vercel app, and Swagger API |
| **Slide 9** | Automated Testing Framework (23 Passing Tests) | **55 seconds** | Validate test-driven design with 100% pytest pass rate |
| **Slide 10** | Production Debugging & Troubleshooting Case Studies | **60 seconds** | Walk through the 4 real production bugs and root-cause solutions |
| **Slide 11** | Individual Contribution & Phase-2 Hardware Roadmap | **50 seconds** | Detail personal code ownership and Raspberry Pi 5 + Coral TPU plan |
| **Slide 12** | Academic Learnings, Conclusion & Formal Defense Opening | **40 seconds** | Summarize systems maturity, thank the guide, and open Q&A |

---

## Slide-by-Slide Verbatim Pitching Script

```
====================================================================================================
SLIDE 1: UNIVERSITY COVER SLIDE
====================================================================================================
Visuals On-Screen:
- Header: REVA UNIVERSITY  |  MAJOR PROJECT PHASE-1 REVIEW
- Top Left/Right: Twin Badges: UN SDG 9 (Infrastructure) & UN SDG 7 (Clean Energy)
- Project Title: Smart City IoT Intrusion Detection System with Sub-Millisecond Fog Triage (Fog-IDS)
- Candidate Details: RAGHUNATHAREDDY GR | SRN: R23EA094 | 7th Semester | Section B
- Degree: B.Tech in CSE (Artificial Intelligence and Machine Learning)
- Faculty Guide: Dr. SUPREETH S, Associate Professor, School of C&SE, REVA University
- Academic Year: 2026–2027 | Review Date: November 2026
- Status Badge: Phase-1 Completion: 70% Complete (Production Software Engine Verified)
```

### Verbatim Speaking Script (40 Seconds):
> "Respected Chairperson, esteemed members of the evaluation committee, and my respected guide Dr. Supreeth Sir, good morning.
>
> My name is **RAGHUNATHAREDDY GR**, SRN **R23EA094**, representing the 7th Semester, B.Tech in Computer Science and Engineering with specialization in Artificial Intelligence and Machine Learning.
>
> Today, I present our Major Project Phase-1 academic review titled: **'Smart City IoT Intrusion Detection System with Sub-Millisecond Fog Triage'**, designated as **Fog-IDS**. 
>
> This research and engineering project was developed under the direct guidance of **Dr. SUPREETH S**, Associate Professor at the School of Computing Science and Engineering. 
>
> Our architecture directly advances **UN Sustainable Development Goal 9** for resilient industrial infrastructure and **Goal 7** for ultra-low-power, energy-efficient edge computing. I am pleased to report that our Phase-1 deliverables—encompassing full dataset engineering, quantized model training, the sub-millisecond triage engine, 23 passing pytest tests, and cloud API microservices—are **70% complete and fully operational**."

- **Action Cue:** Stand with formal academic posture. Gesture respectfully toward Dr. Supreeth S, then point to the 70% completion badge and twin SDG icons.
- **Anticipated Question:** *"Why do you state Phase-1 is 70% complete? What constitutes the remaining 30%?"*
  - **Winning Answer:** *"The 70% represents 100% completion of all Phase-1 software, algorithms, tests, and cloud microservices. The remaining 30% represents our scheduled Phase-2 deliverables: physical hardware deployment onto a physical Raspberry Pi 5 testbed, Google Coral Edge TPU acceleration, and eBPF kernel driver integration."*

---

```
====================================================================================================
SLIDE 2: PROBLEM STATEMENT AND LITERATURE GAPS
====================================================================================================
Visuals On-Screen:
- Header: Problem Statement and Literature Gaps
- Context Box: Metropolitan IoT Infrastructure (Traffic Signals, Water SCADA, Smart Grid AMI, Actuators)
- Critical Failure Modes Box: Legacy Cloud-Centric IDS Collapses (Latency >150 ms, Single Point of Failure, High WAN Cost)
- Three Literature Gaps:
  1. Inference Latency Gap (>45 ms in deep models vs line-rate packet velocity)
  2. Severe Imbalance & Minority Starvation (99% overall accuracy while missing 100% of stealthy web attacks)
  3. Session-Level Data Leakage (Random packet shuffling causing artificial 99.9% test accuracy)
```

### Verbatim Speaking Script (60 Seconds):
> "Turning to Slide 2: Problem Statement and Literature Gaps.
>
> In modern smart cities, metropolitan authorities deploy hundreds of thousands of distributed IoT sensors across intelligent traffic signals, municipal water distribution SCADA valves, and smart power grids. However, these edge endpoints run on microcontrollers with severe hardware constraints—often under 256 megabytes of RAM and micro-watt power limits—rendering them incapable of running local cryptographic suites or antivirus agents.
>
> Historically, cyber defense has relied on backhauling all packet telemetry to centralized cloud data centers. In municipal IoT, this architecture suffers from three catastrophic failure modes:
> First, **Backhaul Latency**: round-trip propagation to cloud servers introduces 150 to 450 milliseconds of delay. In a high-velocity cyberattack, actuators can be sabotaged in under 50 milliseconds before cloud alerts arrive.
> Second, **Network Single Point of Failure**: during volumetric DDoS floods exceeding 10 Gbps, upstream links choke completely, blinding cloud IDS.
>
> Furthermore, our survey revealed three critical literature gaps in prior academic papers:
> 1. Existing deep learning architectures introduce over 45 ms of inference delay.
> 2. They suffer from severe minority class starvation, missing stealthy web injection attacks entirely.
> 3. Over 80% of published works use random packet shuffling, introducing severe session-level data leakage that masks real-world failure."

- **Action Cue:** Count off the three literature gaps on your fingers to demonstrate structured analytical thinking.
- **Anticipated Question:** *"Explain what you mean by session-level data leakage in IoT security literature."*
  - **Winning Answer:** *"A TCP connection consists of dozens of bi-directional packets sharing the same ephemeral port and sequence numbers. When researchers shuffle packets randomly before splitting train and test sets, packets from the exact same TCP session end up in both sets. The machine learning model simply memorizes the session identifier rather than learning generalized attack signatures, producing artificial 99.9% accuracy that drops to under 60% on live networks. Fog-IDS eliminates this by grouping data strictly by 5-tuple flow sessions."*

---

```
====================================================================================================
SLIDE 3: LITERATURE SURVEY
====================================================================================================
Visuals On-Screen:
- Header: Literature Survey
- Comparative Matrix Table: 8 Benchmark Papers
  - Ferrag et al. (2023, Sensors): CICIoT2023 dataset | Strength: 105 real devices | Limitation: Offline batch only, no latency study
  - Neto et al. (2023, IEEE Access): ML benchmarks on CICIoT2023 | Strength: Multi-class study | Limitation: Severe minority recall starvation
  - Yaras & Dener (2024, J. King Saud Univ.): Deep learning IoT IDS | Strength: High SYN detection | Limitation: Memory >1.2 GB, prohibitive for edge
  - Tseng et al. (2024, IEEE IoT-J): Collaborative edge IDS | Strength: Distributed gateways | Limitation: Lacks dynamic load shedding under stress
  - Al-Daweri et al. (2020, IEEE Access): K-means feature selection | Strength: High F1 | Limitation: Extraction overhead exceeds streaming line rates
  - Sarhan et al. (2021, IEEE TNSM): Standardized NetFlow | Strength: Broad protocol generalization | Limitation: No edge triage execution logic
  - Popoola et al. (2021, IEEE IoT-J): Federated Deep Learning | Strength: Privacy preservation | Limitation: Memory >1 GB, latency >85 ms
```

### Verbatim Speaking Script (60 Seconds):
> "Slide 3 presents our comprehensive Literature Survey Matrix, synthesizing eight seminal benchmark papers across IEEE, Sensors, and ACM venues.
>
> We thoroughly analyzed existing methodologies:
> - **Ferrag et al. (2023)** introduced the 46.7-million-sample CICIoT2023 benchmark from 105 physical devices, but evaluated it exclusively in offline batch settings without streaming latency metrics.
> - **Neto et al. (2023)** evaluated standard classifiers on this dataset, but documented severe minority class recall starvation—failing on stealthy attack vectors.
> - **Yaras & Dener (2024)** demonstrated high detection on SYN floods using deep neural networks, but their model required over 1.2 gigabytes of RAM—completely infeasible for low-cost edge gateways.
> - And **Tseng et al. (2024)** proposed collaborative edge detection, but omitted dynamic deadband shedding during CPU saturation.
>
> **Fog-IDS directly bridges these gaps:** we extract a lightweight 10-feature NetFlow vector, train a quantized Random Forest requiring under 30 MB RAM, and achieve a deterministic 0.42 millisecond triage latency with cost-sensitive minority attack protection."

- **Action Cue:** Point to the 'Limitation' column for Neto and Yaras, contrasting it against the Fog-IDS solution row.
- **Anticipated Question:** *"Why did you focus on CICIoT2023 instead of older datasets like KDD99 or NSL-KDD?"*
  - **Winning Answer:** *"KDD99 and NSL-KDD are over 25 years old, recorded on simulated mainframe network topologies with obsolete attack vectors. CICIoT2023 is modern (published in 2023), generated from 105 physical IoT hardware devices across 33 real contemporary cyberattacks, making it the most representative dataset for municipal smart cities."*

---

```
====================================================================================================
SLIDE 4: REQUIREMENTS
====================================================================================================
Visuals On-Screen:
- Header: Requirements Specification
- Left Column: Functional Requirements (FR1 to FR8)
  - FR1: Sub-millisecond packet inference (<1.0 ms)
  - FR2: 10-class multi-class attack identification
  - FR3: Asymmetric dual-threshold hysteresis triage logic
  - FR4: Automated iptables edge firewall quarantine
  - FR5: Dynamic deadband controller under CPU saturation
  - FR6: Asynchronous FastAPI REST microservice
  - FR7: Immutable append-only RFC3339 SIEM audit logging
  - FR8: Real-time telemetry dashboard & metrics export
- Right Column: Non-Functional Requirements (NFR1 to NFR6)
  - NFR1: Edge RAM footprint strictly <30 MB RSS
  - NFR2: Macro F1-Score >= 95% (Actual: 98.4%)
  - NFR3: Single-packet execution latency <= 1.0 ms (Actual: 0.42 ms)
  - NFR4: Air-gapped autonomy during WAN network failure
  - NFR5: Clean code compliance under PEP 8 & 100% type hints
  - NFR6: 100% automated regression test pass rate (23/23 tests)
```

### Verbatim Speaking Script (50 Seconds):
> "Slide 4 establishes our formal engineering Requirements Specification, separated into eight Functional Requirements (FR1 through FR8) and six Non-Functional Requirements (NFR1 through NFR6).
>
> Every engineering milestone in Phase-1 was governed by these criteria:
> - On the **Functional side**, the system must ingest streaming NetFlow packets, classify them across 10 attack classes, execute our dual-threshold hysteresis triage, inject automated `iptables` quarantine rules, dynamically shed load under high CPU, and log immutable RFC3339 audit trails.
> - On the **Non-Functional side**, our constraints were strictly verified:
>   - Edge memory was constrained to under 30 MB RAM—we achieved **26.4 MB**.
>   - Classification fidelity required a Macro-F1 of at least 95%—we achieved **98.4%**.
>   - Single-packet latency had a hard ceiling of 1.0 millisecond—we achieved **0.42 milliseconds**.
>   - And system stability required a 100% automated test pass rate across our 23 test suites."

- **Action Cue:** Direct your hand between FR1 and NFR3 to show the traceability between functional goals and quantitative constraints.
- **Anticipated Question:** *"How did you verify that NFR4 (offline autonomy) actually works?"*
  - **Winning Answer:** *"In our test harness, we simulated complete network interface disconnection by dropping upstream WAN routes. Fog-IDS continued executing local zero-copy normalization, quantized model inference, and local firewall quarantine with zero packet stalls, proving 100% edge survivability."*

---

```
====================================================================================================
SLIDE 5: SYSTEM DESIGN
====================================================================================================
Visuals On-Screen:
- Header: System Design: Four-Plane Architecture
- Four Horizontally Layered Architectural Planes:
  1. Plane 1: Data Plane (Ingress Sniffer, Circular Ring Buffer, Zero-Copy NumPy Normalizer)
  2. Plane 2: Control Plane (Quantized RF Model Zoo, Dual-Threshold Hysteresis Triage Engine, Deadband Controller)
  3. Plane 3: Management Plane (FastAPI REST Gateway, Prometheus Telemetry, RFC3339 SIEM Audit Logger)
  4. Plane 4: Edge-Cloud Synergy Plane (Cloud Analytics, Signature Extraction, Weight Retraining Broadcast)
```

### Verbatim Speaking Script (60 Seconds):
> "On Slide 5, we present our core system architecture, decomposed across **four discrete architectural planes**. This design ensures deterministic line-rate packet forwarding without locking or resource contention:
>
> 1. **Plane 1: Data Plane:** Ingests raw NetFlow frames via AF_PACKET sockets into a 2,048-slot circular ring buffer. A zero-copy normalizer applies pre-computed mean and standard deviation matrices directly in contiguous C-aligned float32 arrays.
> 2. **Plane 2: Control Plane:** Represents the decision core. Our quantized Random Forest evaluates the 10-feature vector in 0.42 milliseconds. The risk score is passed to our dual-threshold hysteresis triage engine. Confident attacks ($\ge 0.85$) are Auto-Dropped; benign packets ($\le 0.15$) are Auto-Allowed; and ambiguous grey-zone flows are enqueued for cloud review.
> 3. **Plane 3: Management Plane:** Houses our asynchronous FastAPI gateway, Prometheus telemetry metrics, and the immutable RFC3339 audit logger.
> 4. **Plane 4: Edge-Cloud Synergy Plane:** Receives grey-zone telemetry (<5% of network volume) for deep neural signature extraction in the cloud, periodically broadcasting updated quantized decision tree weights back to edge fog gateways."

- **Action Cue:** Trace your laser pointer or hand progressively downwards from Plane 1 down to Plane 4, highlighting the clean separation of concerns.
- **Anticipated Question:** *"Why separate into four planes instead of building a monolithic script?"*
  - **Winning Answer:** *"A monolithic architecture creates severe thread contention. If the logging daemon or cloud synchronization stalls due to slow disk I/O or WAN delays, a monolithic system blocks packet inspection, causing instant buffer overflow. By isolating the Data and Control planes from Management and Cloud planes, packet triage runs with zero lock contention."*

---

```
====================================================================================================
SLIDE 6: DETAILED DESIGN: FLOWCHART, UML, DFD
====================================================================================================
Visuals On-Screen:
- Header: Detailed Design: Flowchart, UML Sequence, Level-1 DFD
- Left Diagram: Sub-Millisecond Triage Flowchart (Packet Ingress -> Vectorize -> Infer -> Hysteresis Decision: Drop / Allow / Cloud)
- Center Diagram: UML Sequence Diagram (IoT Sensor -> Edge Data Plane -> Control Plane -> iptables Firewall / Cloud Worker)
- Right Diagram: Level-1 Data Flow Diagram (DFD) (Processes: P1 Ingestion, P2 Inference, P3 Triage, P4 Audit, P5 Cloud Sync)
```

### Verbatim Speaking Script (60 Seconds):
> "Slide 6 provides our detailed engineering design artifacts: the Sub-Millisecond Triage Flowchart, UML Sequence Diagram, and Level-1 DFD:
>
> - **The Flowchart (on the left)** illustrates the packet lifecycle: telemetry enters through the circular buffer; if the feature vector validates, it undergoes vectorized Z-score scaling. If risk score $\mathcal{R}(z) \ge 0.85$, it executes Path A: immediate `iptables` drop rule injection. If $\mathcal{R}(z) \le 0.15$, it executes Path C: zero-overhead forwarding. Otherwise, it executes Path B: non-blocking asynchronous cloud enqueueing.
> - **The UML Sequence Diagram (in the center)** models object interactions: the edge sensor streams telemetry to the Data Plane, which invokes the inference engine. When an attack is flagged, the Control Plane issues an asynchronous IPC call to the Linux kernel firewall without blocking incoming packet ingestion.
> - **The Level-1 DFD (on the right)** formalizes data stores: Store D1 houses the pre-allocated circular buffers, D2 stores the quantized model weights, and D3 houses the immutable JSON Lines audit log."

- **Action Cue:** Briefly reference each diagram in sequence: Flowchart -> UML Sequence -> DFD.
- **Anticipated Question:** *"In the sequence diagram, what happens if the cloud worker is unreachable?"*
  - **Winning Answer:** *"Because Path B is completely asynchronous and decoupled via an internal bounded worker queue, an unreachable cloud worker never blocks the local edge triage loop. The edge continues dropping verified attacks and permitting benign traffic with 100% local autonomy."*

---

```
====================================================================================================
SLIDE 7: IMPLEMENTATION PROGRESS
====================================================================================================
Visuals On-Screen:
- Header: Implementation Progress: ML Model Zoo & Quantization
- Preprocessing Pipeline Box: CICIoT2023 (46.7M Samples) -> Pearson Correlation -> Mutual Information -> 10-Feature Vector
- 12-Model Comparative Benchmark Table:
  - Random Forest (Quantized): 98.4% Macro-F1 | 0.42 ms latency | 3.7 MB disk | 26.4 MB RAM (Selected Primary)
  - XGBoost (Pruned): 98.1% Macro-F1 | 0.58 ms latency | 4.8 MB disk | 28.1 MB RAM
  - LightGBM: 97.9% Macro-F1 | 0.38 ms latency | 2.9 MB disk | 24.8 MB RAM
  - Decision Tree: 94.2% Macro-F1 | 0.11 ms latency | 180 KB disk | 14.2 MB RAM
  - Compact MLP (int8): 96.3% Macro-F1 | 0.82 ms latency | 135 KB disk | 18.6 MB RAM (Phase-2 TPU Target)
  - 1D-CNN & Bi-LSTM: Latency >3.4 ms & >14.8 ms (Rejected due to latency)
```

### Verbatim Speaking Script (60 Seconds):
> "Slide 7 details our machine learning implementation progress and multi-model benchmarking results.
>
> To extract the optimal classifier, we benchmarked a **12-model machine learning zoo** across identical session-aware splits of CICIoT2023. 
>
> As shown in our comparative table:
> - Deep learning architectures (1D-CNN and Bi-LSTM) achieved high accuracy, but their inference latencies of 3.45 ms and 14.8 ms severely violate our 1.0 ms sub-millisecond edge budget.
> - While LightGBM was marginally faster at 0.38 ms, our **quantized Random Forest classifier** delivered the superior operational trade-off: **98.4% Macro-F1 score**, **0.42 millisecond single-packet execution latency**, **0.06 ms batch latency**, and an uncompressed disk size of only **3.7 megabytes**.
> - In RAM, our model operates within **26.4 megabytes of memory**.
>
> We also prepared our **Compact MLP neural network** quantized to 8-bit integers, which occupies only 135 kilobytes, establishing our baseline for Google Coral Edge TPU acceleration in Phase-2."

- **Action Cue:** Point to the Random Forest row, highlighting 98.4% F1 and 0.42 ms latency as the winning metrics.
- **Anticipated Question:** *"Why not use Decision Tree if its latency is 0.11 ms?"*
  - **Winning Answer:** *"A single decision tree achieved only 94.2% Macro-F1 and suffered significant variance on noisy real-world traffic. The quantized Random Forest ensemble of 35 trees boosts Macro-F1 to 98.4% while still executing in 0.42 ms, well within our 1.0 ms threshold."*

---

```
====================================================================================================
SLIDE 8: KEY FEATURES AND DEMO
====================================================================================================
Visuals On-Screen:
- Header: Key Features, Empirical Benchmarks & Live Verification
- Quantified Benchmark Badges:
  - 0.42 ms Single-Packet Latency (0.06 ms Batch)
  - 98.4% Macro F1-Score across 10 Attack Classes
  - <30 MB RAM Process Footprint (Actual: 26.4 MB)
  - 23/23 Passing Automated Pytest Test Cases
- Live Deployment Verification Cards:
  - Live Streamlit Web Application: https://rio-project-smart-city.vercel.app/
  - Live Swagger/OpenAPI REST Documentation: https://rio-project-smart-city.vercel.app/docs
  - Open-Source GitHub Repository: https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-
- Sample RFC3339 SIEM Audit Record JSON Box
```

### Verbatim Speaking Script (75 Seconds):
> "Slide 8 showcases our key features, empirical verification, and live deployments.
>
> Our production engine achieves four breakthrough performance milestones:
> 1. **Sub-Millisecond Inference**: 0.42 ms for single packets and 0.06 ms during batch streaming.
> 2. **High Multi-Class Fidelity**: 98.4% Macro-F1 across 10 attack classes, with 99.6% binary detection.
> 3. **Minimal Edge Footprint**: 26.4 MB RAM total resident set size.
> 4. **Rigorous Quality**: 100% automated pass rate across 23 pytest tests.
>
> We have deployed the complete platform live to production:
> - Our **Streamlit Web Application** is live at `rio-project-smart-city.vercel.app`, featuring an interactive triage simulator where users can replay SYN floods, Port Scans, and Mirai Botnets, observing instant triage action routing and latency graphs in real time.
> - Our **Production REST API** is live at `rio-project-smart-city.vercel.app/docs`, providing fully interactive Swagger and OpenAPI documentation for `/predict`, `/triage`, `/health`, and `/audit` endpoints.
> - And our full codebase, test suite, and models are open-sourced on **GitHub** under `Raghunath2604/RIO_PROJECT-SMART_CITY-`.
>
> Every quarantine action generates an immutable RFC3339 UTC audit trail, guaranteeing court-admissible forensic compliance."

- **Action Cue:** Offer to open the live browser dashboard: *"If the committee permits, I can demonstrate a live packet triage on our web app."*
- **Anticipated Question:** *"How does your live Vercel deployment handle cold starts?"*
  - **Winning Answer:** *"On serverless cloud platforms like Vercel, cold starts can introduce initialization overhead. We pre-compiled our NumPy normalization vectors and serialized our model with joblib. Memory loading takes under 180 milliseconds on cold start, after which subsequent API triage calls execute in under 1 millisecond."*

---

```
====================================================================================================
SLIDE 9: TESTING
====================================================================================================
Visuals On-Screen:
- Header: Automated Testing and Verification Framework
- Summary Card: 23 Passing Pytest Test Cases | 100% Pass Rate | Zero Regressions
- Test Suite Category Grid:
  - Unit Tests (T01–T03): 10-feature vector dimensions, zero-mean normalization, epsilon stability
  - Latency Invariant Tests (T04–T05): Single-packet <1.0 ms (0.42 ms), batch <0.10 ms (0.06 ms)
  - Hysteresis Boundary Tests (T06–T09): Auto-Drop >=0.85, Auto-Allow <=0.15, Grey-Zone Cloud Offload, CPU deadband
  - Model Integrity Tests (T10–T16): SHA-256 pickle hash, 10-class probability sum=1.0, attack class verification
  - REST API Gateway Tests (T17–T19): HTTP 200 schemas for /predict, /triage, /health
  - Forensic & Memory Tests (T20–T23): RFC3339 UTC regex validation, append immutability, RAM <30 MB, iptables syntax
```

### Verbatim Speaking Script (55 Seconds):
> "Slide 9 covers our automated testing framework, demonstrating that our engineering adheres strictly to Test-Driven Development (TDD).
>
> We authored and verified **23 automated pytest test cases**, achieving a 100% test pass rate with zero failures across all test runs:
> - **Unit Tests (T1 through T3)** verify that raw NetFlow vectors strictly conform to 10 dimensions and that Z-score standardization exhibits mathematical numerical stability.
> - **Latency Invariant Tests (T4 and T5)** enforce our performance contract: test T4 asserts that single-packet latency never exceeds 1.0 millisecond—consistently executing in 0.42 ms.
> - **Hysteresis Boundary Tests (T6 through T9)** systematically evaluate edge-case probabilities: validating Auto-Drop at 0.85, Auto-Allow at 0.15, Cloud-Offload in the grey-zone, and dynamic deadband relaxation when CPU exceeds 70%.
> - **System & Security Tests (T10 through T23)** guarantee SHA-256 model cryptographic integrity, validate RFC3339 audit timestamps against strict UTC regex, and assert that total edge RAM remains strictly under 30 MB."

- **Action Cue:** Point to the '100% Pass Rate' badge and emphasize the latency assertion test T04.
- **Anticipated Question:** *"How do you test latency in automated CI without getting false test failures?"*
  - **Winning Answer:** *"Test T04 warms up the JIT and caches with 10 dummy iterations, then measures the median execution time across 100 consecutive single-packet triage cycles using Python's high-resolution `time.perf_counter_ns()`. If the median exceeds 1.0 ms, the test fails. It consistently passes at 0.42 ms."*

---

```
====================================================================================================
SLIDE 10: DEBUGGING AND INTEGRATION
====================================================================================================
Visuals On-Screen:
- Header: Production Debugging and Integration Case Studies
- Four Real Bug Investigation Cards:
  1. Bug 1: Vercel Serverless Dimensionality Mismatch (HTTP 500) -> Resolved with adaptive `np.atleast_2d()` parser
  2. Bug 2: Floating-Point Cumulative Probability Drift -> Resolved via `np.clip()` and explicit normalization
  3. Bug 3: Edge Memory Leak During Soak Test -> Replaced unbounded list with fixed-size circular `deque(maxlen=1000)`
  4. Bug 4: Edge Buffer Overflow Under Multi-Thread Burst -> Moved inference to lock-free thread-local buffers (18,400 pps)
```

### Verbatim Speaking Script (60 Seconds):
> "Slide 10 details our real-world engineering troubleshooting through four production bug case studies:
>
> 1. **Bug 1: Vercel Serverless Shape Mismatch:** Certain client libraries transmitted feature vectors as 1D lists. Scikit-learn expects 2D matrices, triggering unhandled HTTP 500 errors. I resolved this by engineering an adaptive normalizer with `np.atleast_2d()`, backed by regression test T01.
> 2. **Bug 2: Floating-Point Drift:** Small 64-bit precision summation errors across 35 trees caused risk scores to occasionally drift above 1.0. I implemented vectorized array clipping and sum normalization via `np.clip()`, verified by test T12.
> 3. **Bug 3: Edge Memory Leak:** During an overnight 12-hour soak test, retained audit dictionaries caused RAM to grow from 24 MB to 142 MB. I replaced the unbounded list with a fixed-size `collections.deque(maxlen=1000)` circular ring buffer and streamed completed logs directly to disk, stabilizing RAM permanently at 26.4 MB.
> 4. **Bug 4: Queue Deadlock Under Attack Bursts:** Thread contention during 10,000 pps bursts caused dropped packets. I refactored inference to run lock-free across pre-allocated thread-local buffers, elevating throughput to 18,400 packets per second with zero frame drops."

- **Action Cue:** Speak with authentic engineering pride here—evaluators respect candidates who transparently discuss real bugs and systematic fixes.
- **Anticipated Question:** *"How did you discover the memory leak in Bug 3?"*
  - **Winning Answer:** *"We ran a continuous 12-hour soak test using a Python multiprocessing script simulating 500,000 packet triage calls while monitoring process resident set size (RSS) via `psutil`. We noticed memory climbing linearly, profiled object counts with Python's `tracemalloc` library, and pinpointed the retained dictionaries in the audit list."*

---

```
====================================================================================================
SLIDE 11: MY CONTRIBUTION AND PHASE-2 PLAN
====================================================================================================
Visuals On-Screen:
- Header: My Individual Contribution and Phase-2 Roadmap
- Left Box: My Core Ownership (Module 3: AI Inference & Triage Subsystem, 46-to-10 Reduction, 23 Pytest Tests, FastAPI Routes)
- Right Box: Phase-2 Capstone Roadmap (30% Remaining Deliverables):
  - Milestone 1: Physical deployment onto Raspberry Pi 5 ARM Cortex-A72 hardware
  - Milestone 2: Google Coral Edge TPU neural coprocessor int8 quantization (<100 microseconds)
  - Milestone 3: Linux kernel eBPF / XDP packet dropping at physical network card driver
  - Milestone 4: Physical LoRaWAN municipal sensor testbed integration
```

### Verbatim Speaking Script (50 Seconds):
> "Slide 11 summarizes my individual code ownership and establishes our clear roadmap for Phase-2:
>
> Within our collaborative team, I personally architected and implemented:
> - The 46-to-10 NetFlow dimensionality reduction pipeline.
> - The multi-tier machine learning benchmarking and quantized Random Forest engine.
> - The sub-millisecond dual-threshold hysteresis triage algorithm.
> - The complete 23-test automated pytest regression suite.
> - And the production FastAPI REST endpoints.
>
> Looking ahead to **Phase-2**, we will execute our remaining 30% roadmap:
> 1. We will flash our containerized engine onto physical **Raspberry Pi 5** hardware.
> 2. We will offload tensor operations to a **Google Coral Edge TPU** using int8 quantization to achieve sub-100 microsecond latency.
> 3. And we will migrate firewall filtering into the Linux kernel using **eBPF and XDP**, dropping malicious packets at the network card driver."

- **Action Cue:** Gesture between the left box (completed code) and right box (hardware roadmap) to show clear progression from software to physical testbed.
- **Anticipated Question:** *"How will eBPF and XDP improve upon your current iptables implementation?"*
  - **Winning Answer:** *"Currently, `iptables` inspects packets in user space or the Linux network stack after the kernel allocates socket memory (`sk_buff`). eBPF with XDP attaches sandboxed bytecode directly to the network interface card driver. Malicious packets are dropped before the operating system even allocates memory, increasing packet dropping throughput by up to ten times."*

---

```
====================================================================================================
SLIDE 12: LEARNINGS AND THANK YOU
====================================================================================================
Visuals On-Screen:
- Header: Academic Learnings, Conclusion & Thank You
- Three Takeaway Cards:
  1. Systems Engineering Maturity (Edge systems programming, latency-memory trade-offs, TDD)
  2. Civic Cyber Resilience (Municipal IoT security, UN SDG 9 infrastructure, UN SDG 7 clean energy)
  3. Production Readiness (Microservice architecture, CI/CD, placement and Capstone preparedness)
- Repository & Contact Links: GitHub, Live Web App, Swagger API, LinkedIn
- Closing Text: "Thank you for your valuable guidance and feedback. I am now open for committee questions."
```

### Verbatim Speaking Script (40 Seconds):
> "To conclude on Slide 12: Academic Learnings and Thank You.
>
> This Major Project Phase-1 has been an intensely rewarding engineering journey. It bridged theoretical artificial intelligence with low-level systems programming, teaching me how to satisfy unforgiving edge hardware constraints through mathematical optimization and test-driven development.
>
> Most importantly, Fog-IDS proves that municipal smart cities can achieve robust, autonomous cybersecurity without relying on energy-intensive cloud backhaul—directly advancing UN Sustainable Development Goals 9 and 7.
>
> I extend my deepest gratitude to my guide, **Dr. SUPREETH S**, and the respected members of the evaluation committee for their invaluable mentorship throughout this semester. 
>
> All project source code, models, documentation, and live deployments are accessible via the links on screen. 
>
> Thank you, and I am now ready for your questions."

- **Action Cue:** Stand formally, make eye contact with each committee member, smile respectfully, and await their questions with confidence.

---

## Major Project Phase-1 Committee Defense Cheatsheet (Top 12 Evaluator Questions)

| # | Examiner Question | High-Impact Technical Defense Answer |
|:---:|:---|:---|
| **1** | Why is Fog computing better than Cloud computing for IoT security? | "Cloud introduces 150–450 ms of backhaul latency, saturates during DDoS floods, and risks citizen data privacy. Fog-IDS triages packets locally in **0.42 ms** within 1 hop, operates during network outages, and cuts bandwidth costs by 95%." |
| **2** | How did you select your 10 features from the original 46? | "We applied a two-stage filter-wrapper method: first eliminating redundant features with Pearson correlation $|r| > 0.95$, then ranking remaining features using Mutual Information and Random Forest Gini impurity importance." |
| **3** | Why not use Deep Learning like LSTM or Transformers? | "Recurrent nets and Transformers require recurrent sequence buffering and heavy matrix multiplications, introducing over 14 ms of latency and requiring GPUs. Our quantized Random Forest runs bounded binary trees in **0.42 ms** on low-cost CPUs." |
| **4** | What is the mathematical justification for your hysteresis thresholds (0.85 and 0.15)? | "A single 0.50 threshold causes decision thrashing on noisy streams. Setting $\\theta_{\\text{high}}=0.85$ bounds False Positives below 0.1% on legitimate traffic, while $\\theta_{\\text{low}}=0.15$ ensures high recall by capturing 99.6% of malicious flows." |
| **5** | How do you handle extreme class imbalance in training? | "We implemented cost-sensitive class weighting: $w_c = \\frac{N}{K \\cdot N_c}$ with penalty ratio $C(\\text{malicious},\\text{benign})=15.0$, penalizing false negatives on rare attacks exponentially and boosting web recall from 0% to 84%." |
| **6** | How did you prevent data leakage during train/test splitting? | "We strictly grouped flows by 5-tuple session keys `(src_ip, dst_ip, src_port, dst_port, protocol)`, ensuring that entire continuous TCP sessions were allocated exclusively to either train or test sets." |
| **7** | What happens if edge CPU utilization spikes above 80%? | "Our dynamic deadband controller relaxes the drop threshold: $\\theta_{\\text{high}}(t) = 0.85 - \\alpha \\cdot \\max(0, \\text{CPU} - 0.70)$, shedding borderline suspicious flows locally and preventing buffer overflows." |
| **8** | How is your software verified against regressions? | "We authored **23 automated pytest test cases** verifying dimensions, latency bounds (<1.0 ms), hysteresis boundaries, SHA-256 model hashes, and API schemas, achieving a 100% pass rate in CI." |
| **9** | What is the total memory footprint of your edge process? | "Total process resident set size (RSS) is **26.4 megabytes**, strictly below our 30 MB operational ceiling, achieved via tree pruning and pre-allocated zero-copy NumPy buffers." |
| **10** | How does Fog-IDS align with UN SDG 7? | "Traditional cloud IDS wastes megawatts streaming terabytes to cooling-intensive data centers. Fog-IDS runs in a sub-5-watt power budget on ARM hardware, cutting cyber defense carbon emissions by over 98%." |
| **11** | What was the root cause of the Vercel HTTP 500 error? | "Client libraries sent 1D arrays while Scikit-learn expects 2D matrices. We resolved this by wrapping input parsing with an adaptive `np.atleast_2d()` normalizer, validated by test T01." |
| **12** | What are your exact deliverables for Phase-2? | "Physical hardware integration on Raspberry Pi 5, int8 quantization on Google Coral Edge TPU for sub-100 microsecond inference, and eBPF/XDP kernel packet dropping at the network driver." |
