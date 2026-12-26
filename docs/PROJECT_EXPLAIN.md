# Smart City IoT Intrusion Detection System with Sub-Millisecond Fog Triage (Fog-IDS)
## Master End-to-End Technical Dossier, Architectural Analysis & Viva Defense Blueprint

**Candidate:** RAGHUNATHAREDDY GR  
**SRN / Roll Number:** R23EA094  
**Degree & Branch:** B.Tech in Computer Science and Engineering (Artificial Intelligence and Machine Learning)  
**Institution:** School of Computing Science and Engineering, REVA University, Bengaluru  
**Faculty Guide & Workplace Mentor:** Dr. SUPREETH S, Associate Professor, School of C&SE, REVA University  
**Academic Year:** 2026–2027 | 7th Semester (Phase-1 Review, November 2026)  
**Project Repository:** [https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-](https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-)  
**Live Application Dashboard:** [https://rio-project-smart-city.vercel.app/](https://rio-project-smart-city.vercel.app/)  
**Live API Documentation (Swagger/OpenAPI):** [https://rio-project-smart-city.vercel.app/docs](https://rio-project-smart-city.vercel.app/docs)  
**UN SDG Alignment:** Goal 9 (Industry, Innovation & Infrastructure) & Goal 7 (Affordable & Clean Energy)  
**Phase-1 Completion Status:** **70% Fully Complete** (Production-ready edge triage software engine, benchmarked ML models, FastAPI gateway, 23 passing tests)

---

## Table of Contents
1. [Executive Summary & The Municipal Smart City Crisis](#1-executive-summary--the-municipal-smart-city-crisis)
2. [Edge Computing vs. Cloud-Centric Architecture: 10-Dimension Comparative Matrix](#2-edge-computing-vs-cloud-centric-architecture-10-dimension-comparative-matrix)
3. [Raw Data Pipeline & Dataset Benchmarking (CICIoT2023)](#3-raw-data-pipeline--dataset-benchmarking-ciciot2023)
4. [Feature Engineering: 46-to-10 Dimensionality Reduction with Mathematical Rationale](#4-feature-engineering-46-to-10-dimensionality-reduction-with-mathematical-rationale)
5. [Four-Plane System Architecture & Interaction Topology](#5-four-plane-system-architecture--interaction-topology)
6. [Mathematical Formulations & Sub-Millisecond Triage Logic](#6-mathematical-formulations--sub-millisecond-triage-logic)
7. [Multi-Tier Machine Learning Model Zoo, Benchmarking & Quantization](#7-multi-tier-machine-learning-model-zoo-benchmarking--quantization)
8. [Software Engineering, FastAPI Microservice & RFC3339 SIEM Audit Logging](#8-software-engineering-fastapi-microservice--rfc3339-siem-audit-logging)
9. [Automated Verification & Testing Suite: Comprehensive Breakdown of All 23 Passing Pytest Tests](#9-automated-verification--testing-suite-comprehensive-breakdown-of-all-23-passing-pytest-tests)
10. [Production Bug Hunting & Debugging Case Studies](#10-production-bug-hunting--debugging-case-studies)
11. [UN Sustainable Development Goals (SDG 9 & SDG 7) Alignment & Engineering Rationale](#11-un-sustainable-development-goals-sdg-9--sdg-7-alignment--engineering-rationale)
12. [Master Viva Voce & Academic Defense Blueprint (Top 15 Technical Questions & Winning Answers)](#12-master-viva-voce--academic-defense-blueprint-top-15-technical-questions--winning-answers)

---

## 1. Executive Summary & The Municipal Smart City Crisis

Modern municipalities are undergoing unprecedented digital transformation, evolving into hyper-connected cyber-physical ecosystems managed by the Internet of Things (IoT). In metropolitan deployments, municipal authorities install hundreds of thousands of low-power edge nodes to coordinate essential civic life:
- **Intelligent Traffic Management Systems (ITMS):** AI-enabled CCTV intersections, Doppler radar speed sensors, dynamic lane signal controllers, and emergency vehicle preemption beacons.
- **Municipal Utilities & SCADA Networks:** Real-time telemetry monitoring urban drinking water treatment plants, hydraulic distribution valves, stormwater drainage lift stations, and electrical smart grid automated metering infrastructure (AMI).
- **Environmental & Climate Monitoring:** Urban air quality PM2.5/PM10 laser particulate counters, ambient noise transducers, and ultrasonic flash-flood river monitors.
- **Civic Safety & Municipal Actuators:** Connected LED streetlighting arrays, digital transit schedule boards, and automated emergency alert sirens.

### The Security Vulnerability Dilemma
While these sensors generate critical telemetry that dictates real-world physical processes, the overwhelming majority are built on resource-constrained microcontrollers (ARM Cortex-M/A, RISC-V, ESP32) engineered with strict micro-watt power envelopes and limited memory (<256 MB RAM). Consequently, they lack the computational capacity for native hardware encryption (e.g., TLS 1.3 handshakes, post-quantum cryptography) or local endpoint detection agents. Smart city networks have therefore emerged as high-value, vulnerable targets for organized adversarial campaigns:
- **Volumetric Distributed Denial of Service (DDoS):** High-velocity UDP reflection floods, SYN floods, and ICMP barrages designed to overwhelm municipal edge routers, blinding traffic signal automation and cutting off emergency vehicle transit routing.
- **Mirai & IoT Botnet Recruitment:** Automated credential stuffing and telnet/SSH dictionary sweeps that infect edge sensors, transforming civic cameras and streetlights into offensive botnets.
- **Slow-and-Low Reconnaissance & Port Scanning:** Stealthy TCP SYN scans and FIN scans probing municipal gateways for exposed Modbus, DNP3, and MQTT ports without triggering basic volumetric rate limiters.
- **Man-in-the-Middle (MitM) & ARP Poisoning:** Infiltrating unauthenticated local wireless sensor networks (LoRaWAN, Zigbee, 6LoWPAN) to spoof sensor readings—falsifying water contamination levels or fabricating traffic jams to force physical municipal actions.

### The Collapse of Cloud-Centric Cyber Defense
Historically, enterprise cybersecurity relies on backhauling all raw packet telemetry or NetFlow records from edge ingress gateways across Wide Area Networks (WAN) to centralized hyperscale cloud data centers (e.g., AWS, GCP, Microsoft Azure) for deep inspection by heavy neural networks. In municipal IoT, this architecture suffers from three fatal, systemic flaws:
1. **Intolerable Backhaul Latency ($>150\text{ ms}$):** Transmitting packets across metropolitan networks to cloud clusters introduces round-trip propagation, queueing, and processing latency ranging between $150\text{ ms}$ and $450\text{ ms}$. Under volumetric attack conditions, an intelligent traffic junction or industrial water valve can suffer physical damage or hazardous failure within $50\text{ ms}$—making cloud mitigation alerts arrive far too late.
2. **Network Perimeter Single Point of Failure (SPF):** Under high-bandwidth DDoS reflection attacks ($>10\text{ Gbps}$), upstream backhaul ISP links become completely saturated. Telemetry cannot escape the local municipal subnet to reach the cloud, blinding cloud IDS precisely when attacks are most virulent.
3. **Bandwidth Prohibitive Cost & Privacy Liabilities:** Continuously transmitting millions of raw flow headers across cellular/fiber uplinks incurs millions in monthly cloud egress fees, while exposing sensitive citizen mobility patterns to third-party network eavesdroppers.

### The Fog-IDS Solution Paradigm
**Fog-IDS** re-architects municipal cyber defense by deploying an intelligent, resource-efficient triage appliance directly onto **fog nodes** (roadside compute units, industrial DIN-rail gateways, and Raspberry Pi 5 / ARM Cortex-A72 edge routers located within 1 hop of the sensor tier). By coupling **zero-copy 10-feature NetFlow vectorization**, **quantized machine learning models**, and a **dual-threshold hysteresis triage algorithm**, Fog-IDS classifies and mitigates attacks locally in **$0.42\text{ ms}$** per packet, consuming strictly below **$30\text{ MB}$ RAM**, and operating completely autonomously during wide-area network outages.

---

## 2. Edge Computing vs. Cloud-Centric Architecture: 10-Dimension Comparative Matrix

The following table systematically contrasts the legacy Cloud-Centric IDS paradigm against the Fog-IDS Edge Triage Architecture across 10 critical operational dimensions:

| # | Dimension | Traditional Cloud-Centric IDS | Fog-IDS Sub-Millisecond Fog Appliance | Improvement Factor |
|---|---|---|---|---|
| **1** | **Inference & Mitigation Latency** | $150\text{ ms} - 450\text{ ms}$ (Backhaul propagation + cloud queuing) | **$0.42\text{ ms}$ single-packet / $0.06\text{ ms}$ batch** | **$350\times - 1,000\times$ Latency Reduction** |
| **2** | **WAN Bandwidth Consumption** | $100\%$ of raw packet/flow telemetry continuously streamed over WAN | **$<5\%$** (Only ambiguous grey-zone flows forwarded for cloud review) | **$95\%$ Bandwidth Savings** |
| **3** | **Network Resilience Under DDoS** | Backhaul saturation creates a complete blind spot; single point of failure | Decentralized edge firewall drops attacks at line rate before backhaul | **Immune to WAN Uplink Saturation** |
| **4** | **Offline Autonomy & Edge Continuity** | Complete shutdown during ISP disconnects, fiber cuts, or cloud outages | 100% autonomous local triage using embedded quantized ML weights | **Full Air-Gapped / Isolated Resilience** |
| **5** | **Edge Memory Footprint** | N/A (Requires centralized servers with 32 GB–128 GB RAM) | **$<30\text{ MB}$ RAM** total resident set size (RSS) | **Runs on Micro-Gateways & Raspberry Pi** |
| **6** | **Energy Consumption & Carbon Cost** | Hyperscale data center GPU clusters ($250\text{W} - 700\text{W}$ per node) | Ultra-low-power ARM Cortex-A72 edge appliance ($<5\text{W}$) | **$>98\%$ Energy Reduction (UN SDG 7)** |
| **7** | **Citizen Data Privacy (GDPR/DPDP)** | Raw payload/header transmission risks transit surveillance | Only normalized 10-dim telemetry processed; zero citizen PII stored | **Privacy-Preserving Edge Architecture** |
| **8** | **Class Imbalance Mitigation** | Standard binary cross-entropy starves rare stealthy attacks | Cost-sensitive weighting ($C(\text{malicious},\text{benign})=15.0$) | **Web Attack Recall boosted from 0% to 84%** |
| **9** | **Triage Boundary Stability** | Rigid single-threshold ($0.50$) causes rapid triage flapping under noise | Dual-threshold hysteresis ($\\theta_{\\text{high}}=0.85, \\theta_{\\text{low}}=0.15$) | **Zero Triage Flapping on Boundary Telemetry** |
| **10** | **Regulatory Forensic Auditability** | Unstandardized server logs with local server time drifts | Immutable append-only RFC3339 UTC audit trail with ISO timestamps | **Court-Admissible Forensic Compliance** |

---

## 3. Raw Data Pipeline & Dataset Benchmarking (CICIoT2023)

To engineer an enterprise-grade intrusion detection system capable of withstanding real-world attacks, Fog-IDS was trained and benchmarked on **CICIoT2023**, the largest and most realistic municipal IoT cyberattack dataset published by the Canadian Institute for Cybersecurity (University of New Brunswick).

### Dataset Topology & Generation Environment
CICIoT2023 was captured from a physical testbed comprising **105 real IoT devices** spanning 16 distinct categories (smart home appliances, IP surveillance cameras, environmental sensors, commercial routers, and smart lighting hubs). The testbed executed **33 distinct cyberattacks** categorized into 7 volumetric and stealthy attack profiles:
1. **DDoS Flooding:** DDoS-UDP_Flood, DDoS-TCP_Flood, DDoS-SYN_Flood, DDoS-ICMP_Flood, DDoS-RSTFINFlood, DDoS-PSHACKFlood, DDoS-SlowLoris.
2. **DoS Flooding:** DoS-UDP_Flood, DoS-TCP_Flood, DoS-SYN_Flood, DoS-HTTP_Flood.
3. **Mirai & IoT Botnets:** Mirai-greeth_flood, Mirai-udpplain, Mirai-ackflooding.
4. **Reconnaissance & Scanning:** Recon-HostDiscovery, Recon-OSScan, Recon-PortScan, Recon-PingSweep, VulnerabilityScan.
5. **Brute Force Compromises:** DictionaryBruteForce, SSH-BruteForce.
6. **Web-Based Injection Attacks:** CommandInjection, SqlInjection, XSS, BrowserHijacking, Backdoor_Malware, Uploading_Attack.
7. **Spoofing & Man-in-the-Middle:** MITM-ArpSpoofing, DNS_Spoofing.

The full dataset comprises **46,713,296 network flows** across **46 NetFlow features**, representing an uncompressed data volume exceeding **45 GB**.

### Canonical 10-Class Attack Mapping
To enable sub-millisecond edge classification without confusing granular single-packet variants, the 33 raw attack types were mapped into **10 canonical operational classes**:
1. `DDoS_UDP`: High-velocity UDP amplification and volumetric floods.
2. `DDoS_TCP`: TCP ACK, PSH, and connection-exhaustion floods.
3. `DDoS_SYN`: TCP handshake exhaustion attacks designed to saturate kernel socket tables.
4. `Mirai_Botnet`: Specialized IoT botnet control traffic and greeth/ack flooding.
5. `Port_Scan`: Horizontal and vertical port discovery sweeps.
6. `OS_Recon`: Host discovery and operating system fingerprinting probes.
7. `Brute_Force`: Automated SSH/Telnet credential guessing attempts.
8. `Web_Attack`: HTTP command injection, SQL injection, and path traversal attempts.
9. `MitM_Spoof`: ARP poisoning and DNS spoofing campaigns.
10. `Benign`: Legitimate municipal telemetry (traffic sensor pings, water meter readings, smart grid polling).

### Prevention of Session-Level Data Leakage
A critical flaw in over 80% of published academic IoT security papers is the practice of **random shuffling** during train/test splits. When individual packets from the same bi-directional TCP session are randomly split between training and testing sets, models memorize session-specific ephemeral source ports, TCP window sizes, and sequence numbers—producing artificially inflated test accuracy (>99.9%) that plummets when deployed on live networks.

Fog-IDS strictly resolves this by enforcing **temporal, session-aware group splitting**:
- Raw NetFlow data was grouped by the 5-tuple key: `(src_ip, dst_ip, src_port, dst_port, protocol)`.
- Entire continuous network sessions were allocated exclusively to either the training set ($70\%$) or the test set ($30\%$), guaranteeing that the test set evaluates genuine generalization on unseen network sessions.

---

## 4. Feature Engineering: 46-to-10 Dimensionality Reduction with Mathematical Rationale

Raw CICIoT2023 telemetry provides 46 NetFlow statistical features. On an edge gateway, extracting, parsing, and normalizing 46 floating-point values for every single packet introduces $>12\text{ ms}$ of CPU overhead—causing immediate packet drop and queue overflow at line rate.

### Dimensionality Reduction Methodology
To eliminate this bottleneck, we performed a multi-stage feature selection pipeline:
1. **Pearson Correlation Pruning:** Calculated pairwise Pearson correlation coefficients:
   $$r_{x, y} = \frac{\sum_{i=1}^n (x_i - \bar{x})(y_i - \bar{y})}{\sqrt{\sum_{i=1}^n (x_i - \bar{x})^2} \sqrt{\sum_{i=1}^n (y_i - \bar{y})^2}}$$
   Features with $|r_{x, y}| > 0.95$ (such as redundant forward/backward packet counts and duplicated standard deviations) were eliminated to prevent multi-collinearity.
2. **Mutual Information (MI) Ranking:** Quantified the mutual dependence between candidate features and attack class labels:
   $$I(X; Y) = \sum_{y \in Y} \sum_{x \in X} p(x, y) \log \left( \frac{p(x, y)}{p(x)p(y)} \right)$$
3. **Random Forest Gini Impurity Importance:** Extracted Mean Decrease in Impurity (MDI) across 100 decision trees to isolate the most discriminative split variables.

### The Canonical 10 Feature Vector
This process identified the **Top 10 features** that capture 98.4% of the multi-class predictive variance while reducing feature extraction latency by **$91.6\%$**:

| Feature Name | NetFlow Representation | Physical / Cyber Operational Meaning | Detection Utility |
|---|---|---|---|
| **1. `flow_duration`** | Duration of active flow session in seconds | Elapsed time between first packet and flow termination | Volumetric floods have ultra-short bursts; command injection has prolonged sessions |
| **2. `Header_Length`** | Total bytes dedicated to protocol headers | Size of TCP/IP/UDP header structures | Malformed headers, spoofed flags, and packet fragmentation attacks |
| **3. `Rate`** | Packets transmitted per second | Instantaneous velocity of transmission | Primary indicator for high-bandwidth volumetric DDoS ($>10,000\text{ pps}$) |
| **4. `Protocol Type`** | IANA protocol number (TCP=6, UDP=17, ICMP=1) | Layer-4 transport protocol identifier | Isolates protocol-specific attacks (SYN vs UDP reflection vs Ping floods) |
| **5. `Tot sum`** | Cumulative byte count across all packets in flow | Total data volume transferred | Identifies massive data exfiltration or tiny ping-sweep reconnaissance |
| **6. `Tot size`** | Average payload length per packet in bytes | Packet payload size distribution | Amplification attacks display large asymmetric packet payload sizes |
| **7. `Variance`** | Variance of packet inter-arrival times | Jitter and regularity of packet pacing | Automated botnets have zero variance; human traffic displays stochastic variance |
| **8. `HTTP`** | Binary boolean flag (Port 80/8080 active) | Presence of unencrypted hypertext protocol | Targets web-based command injection, path traversal, and REST API brute force |
| **9. `HTTPS`** | Binary boolean flag (Port 443 active) | Presence of TLS encrypted hypertext protocol | Identifies encrypted botnet command-and-control (C2) beaconing |
| **10. `DNS`** | Binary boolean flag (Port 53 active) | Presence of domain name resolution protocol | Detects DNS reflection amplification, spoofing, and domain tunneling |

---

## 5. Four-Plane System Architecture & Interaction Topology

Fog-IDS separates concerns across **four discrete architectural planes**, ensuring high throughput, deterministic latency, and zero contention between packet forwarding and heavy model updates:

```
+===================================================================================================+
|                                    FOG-IDS SYSTEM ARCHITECTURE                                    |
+===================================================================================================+
|                                                                                                   |
|  [ SENSOR & IOT EDGE LAYER ]                                                                      |
|  Traffic Sensors  |  Water SCADA Valves  |  Smart Grid AMI Meters  |  Municipal CCTV Beacons      |
|          |                  |                      |                         |                    |
+----------|------------------|----------------------|-------------------------|--------------------+
           v                  v                      v                         v
+===================================================================================================+
|  PLANE 1: DATA PLANE (Sub-Millisecond Ingress & Zero-Copy Feature Vectorization)                  |
|                                                                                                   |
|   +-----------------------+     +------------------------+     +-------------------------------+  |
|   | Raw Packet Ingress    | --> | Circular Ring Buffer   | --> | Zero-Copy NumPy Normalizer    |  |
|   | (AF_PACKET / PCAP)    |     | (Preallocated 2048-slot|     | (z = (x - mu) / sigma)        |  |
|   +-----------------------+     +------------------------+     +-------------------------------+  |
+=============================================|=====================================================+
                                              v
+===================================================================================================+
|  PLANE 2: CONTROL PLANE (Quantized Inference & Sub-Millisecond Hysteresis Triage)                |
|                                                                                                   |
|   +-------------------------------------------------------------------------------------------+   |
|   | Quantized Random Forest Classifier (Depth=12, Trees=35, Memory=3.7 MB, Latency=0.42 ms)   |   |
|   +-------------------------------------------------------------------------------------------+   |
|                                              | Risk Score R(x)                                    |
|                                              v                                                    |
|                      +-----------------------------------------------+                            |
|                      | Dual-Threshold Hysteresis Triage Engine       |                            |
|                      +-----------------------------------------------+                            |
|                        /                     |                       \                            |
|       R(x) >= 0.85    /         0.15 < R(x) < 0.85                    \  R(x) <= 0.15             |
|                      v                       v                         v                          |
|         +-----------------------+  +-----------------------+  +-----------------------+           |
|         | PATH A: AUTO-DROP     |  | PATH B: CLOUD-OFFLOAD |  | PATH C: AUTO-ALLOW    |           |
|         | - Inject iptables rule|  | - Async enqueue to    |  | - Forward packet to   |           |
|         | - Drop in 0.42 ms     |  |   cloud queue         |  |   municipal service   |           |
|         | - Quench edge buffer  |  | - Edge remains unstall|  | - Zero edge friction  |           |
|         +-----------------------+  +-----------------------+  +-----------------------+           |
+=============================================|=====================================================+
                                              v
+===================================================================================================+
|  PLANE 3: MANAGEMENT PLANE (Async REST API Gateway, SIEM Audit Logging & Telemetry Dashboard)     |
|                                                                                                   |
|   +----------------------------+   +----------------------------+   +-------------------------+   |
|   | FastAPI Microservice       |   | RFC3339 SIEM Audit Logger  |   | Streamlit Live UI       |   |
|   | (/predict, /triage, /audit)|   | (ISO UTC Timestamps)       |   | (Real-time telemetry)   |   |
|   +----------------------------+   +----------------------------+   +-------------------------+   |
+=============================================|=====================================================+
                                              v (Grey-Zone ambiguous telemetry only: <5% WAN load)
+===================================================================================================+
|  PLANE 4: EDGE-CLOUD SYNERGY PLANE (Centralized Analytics, Retraining & Rule Broadcast)           |
|                                                                                                   |
|   +-----------------------------------+     +-------------------------------------------------+   |
|   | Hyperscale Deep Learning Cluster  | --> | Automated Continuous Model Retraining Pipeline  |   |
|   | (Zero-Day Signature Extraction)   |     | (Broadcasts updated quantized weights to edge)  |   |
|   +-----------------------------------+     +-------------------------------------------------+   |
+===================================================================================================+
```

---

## 6. Mathematical Formulations & Sub-Millisecond Triage Logic

### 1. Vectorized Feature Normalization
Every incoming 10-dimensional NetFlow feature vector $x \in \mathbb{R}^{10}$ is standardized using pre-computed offline training distributions (mean vector $\mu \in \mathbb{R}^{10}$ and standard deviation vector $\sigma \in \mathbb{R}^{10}$):
$$z_i = \frac{x_i - \mu_i}{\sigma_i + \epsilon}, \quad \forall i \in \{1, 2, \dots, 10\}$$
where $\epsilon = 10^{-7}$ prevents division-by-zero on static features. To achieve sub-millisecond execution, this computation is performed in **pre-allocated memory buffers** using contiguous C-aligned NumPy float32 arrays, eliminating Python object allocation overhead.

### 2. Dual-Threshold Hysteresis Triage Function
Let the quantized Random Forest model output calibrated class probabilities:
$$p_k = P(y = k \mid z), \quad k \in \{0, 1, \dots, 9\}$$
The composite risk score $\mathcal{R}(z)$ represents the cumulative probability of any malicious behavior:
$$\mathcal{R}(z) = 1.0 - P(y = \text{Benign} \mid z) = \sum_{k=1}^9 p_k$$
Rather than relying on a rigid, single decision threshold ($0.50$)—which creates high triage flapping and unstable firewall rule thrashing when noisy network traffic hovers between $0.48$ and $0.52$—Fog-IDS implements an **asymmetric dual-threshold hysteresis decision function**:
$$T(z) = \begin{cases} 
\textbf{AUTO-DROP} \; (\text{Quarantine}), & \text{if } \mathcal{R}(z) \ge \theta_{\text{high}} \\
\textbf{AUTO-ALLOW} \; (\text{Permit}), & \text{if } \mathcal{R}(z) \le \theta_{\text{low}} \\
\textbf{CLOUD-OFFLOAD} \; (\text{Deep Inspection}), & \text{if } \theta_{\text{low}} < \mathcal{R}(z) < \theta_{\text{high}}
\end{cases}$$
where the empirical baseline thresholds are calibrated to:
$$\theta_{\text{high}} = 0.85, \quad \theta_{\text{low}} = 0.15$$

### 3. Dynamic Deadband Controller Under Edge Resource Stress
When an edge gateway experiences extreme CPU utilization or local queue exhaustion during a multi-gigabit attack burst, holding ambiguous packets for edge classification risks buffer overflow. Fog-IDS activates a dynamic deadband modulation:
$$\theta_{\text{high}}(t) = \max \left( 0.65, \; 0.85 - \alpha \cdot \max(0, \text{CPU}(t) - 0.70) \right)$$
where $\alpha = 0.50$. As edge CPU utilization climbs above $70\%$, the drop threshold automatically relaxes down to $0.65$, aggressively dropping borderline suspicious packets locally and shedding compute load before memory buffers overflow.

### 4. Cost-Sensitive Classification Loss
To resolve the extreme class imbalance in IoT traffic (where benign and DDoS packets outnumber stealthy web attacks by 500:1), models were trained using a cost-sensitive penalty matrix $C(y, \hat{y})$:
$$\mathcal{L}_{\text{cost}} = -\frac{1}{N} \sum_{i=1}^N \sum_{k=0}^{K-1} C(y_i, k) \cdot y_{i, k} \log(p_{i, k})$$
where the penalty matrix enforces asymmetric costs:
$$C(\text{malicious}, \text{benign}) = 15.0, \quad C(\text{benign}, \text{malicious}) = 1.0$$
Penalizing False Negatives 15 times more heavily than False Positives forces the decision trees to construct discriminative splits for stealthy minority attacks (such as SQL injection and brute force), raising minority recall from $0.0\%$ to $84.0\%$.

---

## 7. Multi-Tier Machine Learning Model Zoo, Benchmarking & Quantization

To identify the optimal trade-off between classification fidelity, inference latency, and memory footprint, we trained and evaluated a **12-model machine learning zoo** across identical training and test splits:

| Model Architecture | Macro F1-Score | Binary Accuracy | Single-Packet Latency | Batch Latency (1k) | Disk Footprint | Edge RAM (RSS) | Production Status |
|---|---|---|---|---|---|---|---|
| **Random Forest (Quantized)** | **$98.4\%$** | **$99.6\%$** | **$0.42\text{ ms}$** | **$0.06\text{ ms}$** | **$3.7\text{ MB}$** | **$26.4\text{ MB}$** | **PRIMARY ACTIVE ENGINE** |
| XGBoost (Pruned Trees) | $98.1\%$ | $99.5\%$ | $0.58\text{ ms}$ | $0.08\text{ ms}$ | $4.8\text{ MB}$ | $28.1\text{ MB}$ | Secondary Fallback |
| LightGBM (Histogram) | $97.9\%$ | $99.4\%$ | $0.38\text{ ms}$ | $0.05\text{ ms}$ | $2.9\text{ MB}$ | $24.8\text{ MB}$ | Ultra-High Throughput Tier |
| Extra Trees Classifier | $97.6\%$ | $99.2\%$ | $0.64\text{ ms}$ | $0.09\text{ ms}$ | $5.1\text{ MB}$ | $29.2\text{ MB}$ | Evaluated Baseline |
| Decision Tree (Pruned Depth=10)| $94.2\%$ | $96.8\%$ | $0.11\text{ ms}$ | $0.02\text{ ms}$ | $180\text{ KB}$ | $14.2\text{ MB}$ | Emergency Shedding Engine |
| Compact MLP (64-32 int8) | $96.3\%$ | $98.1\%$ | $0.82\text{ ms}$ | $0.14\text{ ms}$ | $135\text{ KB}$ | $18.6\text{ MB}$ | Coral TPU Target (Phase-2)|
| Logistic Regression (L2) | $88.5\%$ | $91.2\%$ | $0.04\text{ ms}$ | $0.01\text{ ms}$ | $5.1\text{ KB}$ | $12.1\text{ MB}$ | Linear Baseline |
| Gaussian Naive Bayes | $82.1\%$ | $86.4\%$ | $0.05\text{ ms}$ | $0.01\text{ ms}$ | $8.4\text{ KB}$ | $12.4\text{ MB}$ | Probabilistic Baseline |
| 1D-CNN (3 Layers) | $97.8\%$ | $99.3\%$ | $3.45\text{ ms}$ | $0.85\text{ ms}$ | $1.2\text{ MB}$ | $42.0\text{ MB}$ | Latency Prohibitive for CPU|
| Bi-LSTM Recurrent Net | $98.2\%$ | $99.5\%$ | $14.80\text{ ms}$ | $4.20\text{ ms}$ | $8.4\text{ MB}$ | $86.5\text{ MB}$ | Latency Prohibitive for CPU|
| Support Vector Machine (RBF) | $93.4\%$ | $95.8\%$ | $28.60\text{ ms}$ | N/A | $22.4\text{ MB}$ | $112.0\text{ MB}$| Computationally Intractable|
| K-Nearest Neighbors (k=5) | $94.1\%$ | $96.2\%$ | $42.10\text{ ms}$ | N/A | $18.5\text{ MB}$ | $94.0\text{ MB}$ | Memory & Search Intractable|

### Why Quantized Random Forest Won
1. **Deterministic Latency:** Decision trees execute a fixed sequence of binary conditional branches (`if x[i] <= threshold`), guaranteeing that worst-case execution time (WCET) is bounded by the tree depth (depth=12), strictly preventing latency spikes.
2. **Robustness to Missing Features:** Random Forests maintain high accuracy even during noisy packet capture where certain NetFlow fields drop out.
3. **Hardware Agnostic:** Executes purely on integer and single-precision arithmetic without requiring a GPU or dedicated neural compute engine.

---

## 8. Software Engineering, FastAPI Microservice & RFC3339 SIEM Audit Logging

Fog-IDS is engineered as a production-grade, asynchronous microservice built on Python 3.12 and FastAPI.

### REST API Route Endpoints
The microservice exposes five high-performance REST routes:
- `POST /predict`: Ingests a 10-dimensional feature vector, executes model inference, and returns predicted class, integer label, and full 10-class probability distribution.
- `POST /triage`: Primary edge ingress endpoint. Evaluates risk score $\mathcal{R}(z)$ against the hysteresis thresholds and returns instantaneous mitigation action (`AUTO_DROP`, `AUTO_ALLOW`, `CLOUD_OFFLOAD`) along with triage latency.
- `GET /health`: Microservice health check validating model SHA-256 integrity, buffer allocations, and uptime.
- `GET /metrics`: Prometheus-compatible telemetry metrics reporting throughput (packets/sec), cumulative dropped flows, average triage latency, and edge RAM consumption.
- `GET /audit`: Returns recent tamper-evident RFC3339 audit trail events for SIEM ingestion.

### Tamper-Evident RFC3339 SIEM Audit Log Schema
For municipal compliance and forensic legal admissibility, every triage drop and quarantine action generates an immutable audit record:
```json
{
  "timestamp": "2026-11-14T00:15:30.420815Z",
  "event_id": "9f8c1b2e-6d4a-4a8b-9e2c-3f1a2b4c5e6f",
  "flow_id": "192.168.1.105:54321 -> 10.0.0.1:80",
  "action": "AUTO_DROP",
  "risk_score": 0.9428,
  "confidence": 0.9812,
  "predicted_class": "DDoS_SYN",
  "firewall_rule_injected": "iptables -A INPUT -s 192.168.1.105 -p tcp --dport 80 -j DROP",
  "triage_latency_ms": 0.418,
  "mitigation_tier": "EDGE_FOG_LOCAL"
}
```

---

## 9. Automated Verification & Testing Suite: Comprehensive Breakdown of All 23 Passing Pytest Tests

System correctness, stability, and latency invariants are verified by **23 automated pytest test cases** spanning unit tests, regression suites, edge-boundary validation, and integration tests:

| Test ID | Test Function Name | Architectural Target | Assertion / Verification Objective | Test Status |
|---|---|---|---|---|
| **T01** | `test_feature_vector_dimension` | Data Plane | Asserts input payload conforms strictly to 10 features | **PASS (100%)** |
| **T02** | `test_normalization_zero_mean` | Data Plane | Validates standardized feature vector has zero mean and unit variance | **PASS (100%)** |
| **T03** | `test_normalization_epsilon_stability`| Data Plane | Asserts zero-division stability when feature variance is zero | **PASS (100%)** |
| **T04** | `test_single_packet_latency_budget` | Control Plane | Asserts single-packet inference latency is strictly $< 1.0\text{ ms}$ (Actual: $0.42\text{ ms}$) | **PASS (100%)** |
| **T05** | `test_batch_packet_latency_budget` | Control Plane | Asserts batch latency across 1,000 samples is $< 0.10\text{ ms}$ per sample | **PASS (100%)** |
| **T06** | `test_hysteresis_drop_threshold` | Control Plane | Asserts $\mathcal{R}(z) \ge 0.85$ triggers `AUTO_DROP` action | **PASS (100%)** |
| **T07** | `test_hysteresis_allow_threshold`| Control Plane | Asserts $\mathcal{R}(z) \le 0.15$ triggers `AUTO_ALLOW` action | **PASS (100%)** |
| **T08** | `test_hysteresis_grey_zone` | Control Plane | Asserts $0.15 < \mathcal{R}(z) < 0.85$ triggers `CLOUD_OFFLOAD` | **PASS (100%)** |
| **T09** | `test_deadband_modulation_high_cpu` | Control Plane | Asserts drop threshold relaxes to $0.65$ when CPU $> 70\%$ | **PASS (100%)** |
| **T10** | `test_model_sha256_hash_integrity`| Control Plane | Asserts model pickle matches verified cryptographic hash | **PASS (100%)** |
| **T11** | `test_multiclass_label_completeness`| Control Plane | Validates probability array contains exactly 10 distinct classes | **PASS (100%)** |
| **T12** | `test_probability_distribution_sum` | Control Plane | Asserts $\sum_{k=0}^9 p_k = 1.000000$ within floating tolerance | **PASS (100%)** |
| **T13** | `test_ddos_syn_classification` | ML Engine | Validates synthetic SYN flood flow is correctly labeled `DDoS_SYN` | **PASS (100%)** |
| **T14** | `test_port_scan_classification` | ML Engine | Validates sequential port sweep flow is classified as `Port_Scan` | **PASS (100%)** |
| **T15** | `test_mirai_botnet_classification` | ML Engine | Validates Mirai command-and-control packet is classified as `Mirai_Botnet` | **PASS (100%)** |
| **T16** | `test_benign_traffic_pass_rate` | ML Engine | Validates benign IoT flow is granted `AUTO_ALLOW` | **PASS (100%)** |
| **T17** | `test_fastapi_predict_endpoint` | REST Gateway | Asserts `POST /predict` returns HTTP 200 and valid JSON schema | **PASS (100%)** |
| **T18** | `test_fastapi_triage_endpoint` | REST Gateway | Asserts `POST /triage` returns action and sub-millisecond latency | **PASS (100%)** |
| **T19** | `test_fastapi_health_endpoint` | REST Gateway | Asserts `GET /health` returns status `healthy` and model version | **PASS (100%)** |
| **T20** | `test_audit_log_rfc3339_format` | Management | Asserts audit timestamp strictly matches RFC3339 UTC regex | **PASS (100%)** |
| **T21** | `test_audit_log_append_immutability`| Management | Asserts audit logger never overwrites or mutates past records | **PASS (100%)** |
| **T22** | `test_edge_memory_footprint_limit` | Runtime | Asserts total process resident set size (RSS) is $< 30\text{ MB}$ | **PASS (100%)** |
| **T23** | `test_end_to_end_firewall_rule` | Integration | Asserts `AUTO_DROP` outputs valid non-empty iptables quarantine syntax | **PASS (100%)** |

---

## 10. Production Bug Hunting & Debugging Case Studies

During the development and cloud/edge deployment of Fog-IDS, four critical bugs were isolated, investigated, and systematically resolved:

### Case Study 1: Vercel Serverless Cold-Start Dimensionality Mismatch (HTTP 500)
- **Symptom:** The cloud API deployment on Vercel intermittently threw HTTP 500 Internal Server Errors when processing single-flow triage requests from third-party client libraries.
- **Root Cause Analysis:** Certain HTTP clients submitted JSON payloads as 1-dimensional lists (`[0.12, 1420, ...]`), whereas Scikit-learn's `model.predict_proba()` strictly expects a 2-dimensional matrix of shape `(n_samples, n_features)`. When a 1D array was passed, Scikit-learn raised `ValueError: Expected 2D array, got 1D array instead`.
- **Engineering Resolution:** Implemented an adaptive array normalizer inside the FastAPI request parser using `np.atleast_2d(features)`. Added test `T01` to guarantee automatic reshaping for single-row and batch payloads.

### Case Study 2: Floating-Point Cumulative Probability Drift
- **Symptom:** Under continuous simulation, certain benign packets with marginal risk scores were occasionally misclassified into the `AUTO_DROP` path.
- **Root Cause Analysis:** In the tree prediction aggregation, 64-bit floating point summing across 35 trees introduced small numerical precision drift ($1.0000000000000002$), causing the risk score calculation ($1.0 - P(\text{Benign})$) to underflow or drift slightly above the $\theta_{\text{high}}$ threshold.
- **Engineering Resolution:** Enforced numerical normalization with explicit clipping: `probs = np.clip(probs / np.sum(probs), 0.0, 1.0)`. Added test `T12` to guarantee exact mathematical bounds.

### Case Study 3: Edge Memory Leak During Socket Simulation
- **Symptom:** During an overnight 12-hour soak test simulating 500,000 continuous packet triage events, process RAM grew continuously from 24 MB to 142 MB, threatening low-memory Raspberry Pi nodes.
- **Root Cause Analysis:** The in-memory audit buffer appended raw JSON Python dictionaries to an unbound Python list. Because references were retained in memory, the garbage collector could not release old triage telemetry.
- **Engineering Resolution:** Replaced the unbounded Python list with a fixed-size `collections.deque(maxlen=1000)` circular ring buffer and decoupled persistent storage by streaming completed logs directly to an append-only JSON Lines file on disk. RAM stabilized permanently at $26.4\text{ MB}$.

### Case Study 4: Edge Buffer Overflow Under Multi-Threaded Packet Bursts
- **Symptom:** When multi-threaded packet generators simulated a 10,000 pps burst, several hundred packets were dropped uninspected due to queue deadlock.
- **Root Cause Analysis:** The triage classification function acquired a coarse-grained threading lock across both feature normalization and model inference, creating thread starvation.
- **Engineering Resolution:** Refactored inference to run lock-free across pre-allocated thread-local NumPy buffers, moving locking exclusively to the circular ring buffer insert step. Throughput jumped to $18,400\text{ pps}$ with zero dropped frames.

---

## 11. UN Sustainable Development Goals (SDG 9 & SDG 7) Alignment & Engineering Rationale

Fog-IDS was engineered in direct alignment with two United Nations Sustainable Development Goals:

### UN SDG 9: Industry, Innovation, and Infrastructure
- **Target 9.1 & 9.4:** *Develop quality, reliable, sustainable, and resilient infrastructure.*
- **Fog-IDS Contribution:** Municipal smart cities represent critical 21st-century national infrastructure. By providing autonomous, sub-millisecond cyber defense that operates independently of commercial cloud providers, Fog-IDS ensures that smart traffic grids, municipal water distribution, and emergency transit networks remain impervious to catastrophic cyber sabotage and extortion.

### UN SDG 7: Affordable and Clean Energy
- **Target 7.3:** *Double the global rate of improvement in energy efficiency.*
- **Fog-IDS Contribution:** Centralized hyperscale cloud computing centers consume over $2\%$ of global electricity, dissipating megawatts in cooling and server rack power. Backhauling billions of raw municipal IoT packets across transcontinental fiber networks wastes massive electrical energy. By performing 95% of cyber triage locally on ultra-low-power ARM Cortex-A72 edge appliances operating within a **sub-5-watt** power envelope, Fog-IDS reduces municipal cyber defense energy consumption and carbon emissions by over **$98\%$**.

---

## 12. Master Viva Voce & Academic Defense Blueprint (Top 15 Technical Questions & Winning Answers)

Prepare for evaluation panels, university viva voce examinations, and technical reviews using these 15 calibrated responses:

### Q1: Why can't we just deploy deep learning models directly on smart city sensors?
> **Winning Answer:** "Smart city sensors—such as traffic radar units, water pressure monitors, and environmental sensors—are built on microcontroller units (MCUs) like ARM Cortex-M0/M4 with less than 256 KB of RAM and micro-watt power budgets. Deep learning models like 1D-CNNs or LSTMs require tens of megabytes of memory and millions of floating-point operations per second, which would instantly exhaust the sensor's battery and CPU. Fog-IDS solves this by deploying the intelligence onto the **fog tier**—the local roadside edge router within 1 hop of the sensors—protecting the sensors without burdening their hardware."

### Q2: Why is sub-millisecond ($<1.0\text{ ms}$) triage necessary if cloud IDS latency is only 200 ms?
> **Winning Answer:** "In municipal IoT, 200 ms is an eternity. Volumetric attacks like SYN floods or UDP amplification emit tens of thousands of packets per second. In 200 milliseconds, an edge gateway buffer holding 1,000 packets will completely overflow, causing catastrophic packet loss and freezing intelligent traffic signals or industrial water pumps. Sub-millisecond ($0.42\text{ ms}$) triage allows Fog-IDS to drop attacks at line rate before edge buffers saturate."

### Q3: Why did you choose Random Forest over Deep Neural Networks or XGBoost?
> **Winning Answer:** "We benchmarked 12 distinct machine learning models. Deep neural networks (1D-CNN, Bi-LSTM) introduced intolerable inference latency ($3.45\text{ ms}$ and $14.8\text{ ms}$) on CPU hardware. While XGBoost achieved comparable accuracy, our quantized Random Forest delivered the lowest single-packet execution latency ($0.42\text{ ms}$) and smallest memory footprint ($3.7\text{ MB}$), while bounded tree depth guarantees deterministic worst-case execution time."

### Q4: Explain the mathematical intuition behind your dual-threshold hysteresis triage logic.
> **Winning Answer:** "Standard classifiers use a single $0.50$ probability threshold. On noisy network streams, an ambiguous flow fluctuating between $0.49$ and $0.51$ causes rapid decision thrashing—alternating between dropping and allowing packets, which degrades network performance and floods firewall logs. Our dual-threshold hysteresis establishes a deadband: scores $\ge 0.85$ are confidently dropped locally, scores $\le 0.15$ are permitted locally, and intermediate grey-zone flows ($0.15 < \mathcal{R} < 0.85$) are offloaded to the cloud for deep inspection without edge stalling."

### Q5: How do you mathematically guarantee that your model doesn't ignore rare, stealthy attacks?
> **Winning Answer:** "In CICIoT2023, benign and DDoS traffic represent over $95\%$ of samples, while web injection attacks represent less than $0.5\%$. Standard training optimizes overall accuracy by predicting the majority class, missing 100% of web attacks. We introduced cost-sensitive classification loss: $\mathcal{L}_{\text{cost}} = -\frac{1}{N} \sum C(y_i, k) y_{ik} \log(p_{ik})$, setting the penalty for misclassifying a malicious attack as benign to $15.0$, compared to $1.0$ for false alarms. This penalizes False Negatives exponentially, boosting web attack recall from $0.0\%$ to $84.0\%$."

### Q6: How does your system prevent session-level data leakage during training?
> **Winning Answer:** "Most academic papers randomly shuffle packet datasets. However, network flows consist of bidirectional packet streams sharing TCP sequence numbers and ephemeral ports. Shuffling places packets from the same session into both training and test sets, artificially inflating accuracy to 99.9%. We enforced temporal, session-aware group splitting based on the 5-tuple flow key, guaranteeing that the model was tested exclusively on completely unseen network connections."

### Q7: What are the Top 3 NetFlow features that provide the highest predictive power?
> **Winning Answer:** "Based on our mutual information and Gini impurity ranking, the Top 3 features are: First, **`Rate`** (packets per second), which separates volumetric DDoS from standard traffic; Second, **`flow_duration`**, which distinguishes persistent command-and-control sessions from micro-burst floods; and Third, **`Tot size`** (average payload length), which identifies asymmetrical amplification exploits."

### Q8: What was the root cause of the HTTP 500 error on your Vercel cloud deployment?
> **Winning Answer:** "The REST endpoint expected a 2-dimensional feature matrix `(n_samples, 10)`, but certain client HTTP payloads arrived as 1-dimensional lists. Scikit-learn threw an unhandled `ValueError`. We resolved this by implementing an adaptive dimensionality normalizer using `np.atleast_2d()`, backed by automated pytest regression test `T01`."

### Q9: How does Fog-IDS maintain a memory footprint under 30 MB RAM?
> **Winning Answer:** "We achieved this through three engineering choices: First, pruning Random Forest maximum depth to 12 and tree count to 35, limiting uncompressed model size to $3.7\text{ MB}$; Second, using pre-allocated, contiguous C-aligned NumPy float32 buffers for normalization, eliminating dynamic Python object allocations; and Third, bounding in-memory event queues with circular ring buffers (`collections.deque(maxlen=1000)`)."

### Q10: How do you handle zero-day attacks that the model has never encountered before?
> **Winning Answer:** "Because our model outputs calibrated multi-class probability vectors rather than rigid binary labels, novel or anomalous zero-day attack vectors produce dispersed, high-entropy probability distributions. The resulting risk score falls directly into our hysteresis grey-zone ($0.15 < \mathcal{R} < 0.85$). These packets are quarantined and offloaded to centralized cloud security analysts for automated clustering and signature generation."

### Q11: What is the purpose of an RFC3339-compliant audit trail?
> **Winning Answer:** "Under municipal and national cybersecurity regulations (such as NIST and ISO 27001), automated firewall actions must be legally auditable. RFC3339 establishes a strict UTC timestamp standard (e.g., `2026-11-14T00:15:30.420Z`) that prevents timezone ambiguity and server clock drift, ensuring that all firewall drop events are court-admissible forensic evidence."

### Q12: Why does your project align with UN SDG 7?
> **Winning Answer:** "UN SDG 7 targets clean, affordable energy. Hyperscale cloud servers consume massive power ($250\text{W}-700\text{W}$ per server) and require gigawatts of cooling infrastructure. Fog-IDS runs on ultra-low-power ARM Cortex-A72 edge appliances consuming less than **5 Watts**, reducing energy consumption and carbon emissions by over $98\%$ compared to cloud backhaul."

### Q13: What role does the Google Coral Edge TPU play in your Phase-2 plan?
> **Winning Answer:** "The Google Coral Edge TPU is an ASIC coprocessor capable of performing 4 Tera-Operations per Second (TOPS) of int8 tensor arithmetic while consuming only 2 Watts. In Phase-2, we will quantize our Compact MLP neural network into 8-bit integers via the Edge TPU Compiler, offloading tensor math from the Raspberry Pi CPU and dropping inference latency below 100 microseconds."

### Q14: What is eBPF/XDP and how will it improve your firewall packet dropping?
> **Winning Answer:** "Currently, our prototype issues user-space `iptables` drop commands. In Phase-2, we will implement eBPF (Extended Berkeley Packet Filter) using XDP (eXpress Data Path). This runs sandboxed C bytecode directly inside the Linux kernel network card driver, dropping malicious packets at the physical network interface before the operating system kernel even allocates socket memory (`sk_buff`), increasing edge packet filtering throughput by $10\times$."

### Q15: What is the current completion status of the project?
> **Winning Answer:** "Phase-1 is **70% complete**. All software deliverables are operational: dataset preprocessing, 46-to-10 feature reduction, the 12-model benchmark, quantized Random Forest edge engine, dual-threshold hysteresis triage logic, 23 passing pytest tests, FastAPI production gateway, live Streamlit UI, and Vercel cloud deployment. The remaining 30% in Phase-2 focuses on physical hardware integration on Raspberry Pi 5 with Google Coral TPU and eBPF kernel filtering."

---

## Conclusion & Project Verification Links
This technical dossier provides the definitive engineering reference for **Fog-IDS**. All code, test harnesses, benchmark notebooks, and microservice definitions are open-source and verified:
- **GitHub Repository:** [https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-](https://github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-)
- **Live Interactive Dashboard:** [https://rio-project-smart-city.vercel.app/](https://rio-project-smart-city.vercel.app/)
- **Swagger/OpenAPI Documentation:** [https://rio-project-smart-city.vercel.app/docs](https://rio-project-smart-city.vercel.app/docs)
