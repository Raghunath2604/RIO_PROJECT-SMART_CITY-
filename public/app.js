// Fog-IDS Console Controller
// Restrained engineering UI connected to live FastAPI / pure-Python ML endpoints.

const API_BASE = "";
let isApiOnline = false;
let isServerlessRuntime = false;
let lastObservedTier = "FULL";
let streamInterval = null;
let isStreaming = false;
let streamRate = 2;
let totalThreatsBlocked = 0;
let lastFleetBlocked = 0;
let realSampleFlows = [];
let sampleFlowCursor = 0;
let streamTotal = 0;
let streamMatched = 0;
let fwRuleCounter = 2001;
let telemetryTimer = null;

let liveThroughputChart = null;
let tierBubbleChart = null;
let inspProbabilityChart = null;
let batchDonutChart = null;
let phase2CompareChart = null;

let activeBaseFeatures = null;
let sliderTouched = {};
let lastInspection = { category: "DDoS", severity: "Critical", preset: "DDoS-SYN_Flood" };
let phase2Cache = null;

const TAB_TITLES = {
    flow: "Working Flow",
    fleet: "Fleet & MLOps",
    stream: "Traffic Monitor",
    tier: "Tier Control (FR5)",
    inspector: "Flow Inspector & XAI",
    firewall: "Firewall & SIEM Log",
    batch: "Batch CSV Forensics",
    benchmark: "Phase-2 Lab & Results",
    api: "API Console",
    architecture: "Architecture"
};

const ARCH_NODE_INFO = {
    iot: {
        title: "Plane 1 · IoT Fleet & Real Datasets",
        module: "datasets/sample_test.csv · src/load_data.py",
        runtime: "Offline + Live Replay",
        detail: "Ingests 46 CICIoT2023 NetFlow features (277,369 balanced flows; 200 real stratified test rows bundled for live replay) and cross-dataset UNSW-NB15 validation (82,332 unseen flows)."
    },
    fr5: {
        title: "Plane 2 · Security Gate & FR5 Hysteresis",
        module: "src/schema.py · src/tier_switcher.py · models/manifest.json",
        runtime: "FastAPI / Pure Python",
        detail: "Validates SHA-256 checksums (12/12 Phase-1 + 4/4 Phase-2), clamps NaN/Inf to 0.0, and switches tiers asymmetrically (45%/75% CPU up, 40%/70% down, dH=5%, tau=1.0 s dwell lock)."
    },
    tier_full: {
        title: "FULL Tier · LightGBM (150 trees)",
        module: "models/8class/lightgbm.joblib · api/models_lite/",
        runtime: "CPU < 45%",
        detail: "8-Class Accuracy 96.74%, Macro-F1 0.8099, Web-Based recall 84.0%, Brute Force recall 73.4%. Streaming 1.88 ms, footprint 4.1 MB (0/200 parity mismatch on Vercel)."
    },
    tier_reduced: {
        title: "REDUCED Tier · CompactMLP (64, 32)",
        module: "models/8class/compact_mlp.joblib · api/models_lite/",
        runtime: "45% <= CPU < 75%",
        detail: "8-Class Accuracy 83.38%, Macro-F1 0.6432. Streaming 132.1 us (256x faster than RandomForest), footprint 135.4 KB."
    },
    tier_minimal: {
        title: "MINIMAL Tier · LogReg (L2 Linear)",
        module: "models/8class/logreg.joblib · api/models_lite/",
        runtime: "CPU >= 75%",
        detail: "8-Class Accuracy 76.99%, Macro-F1 0.5480. Streaming 78.6 us (429x faster emergency shedding), footprint 5.3 KB."
    },
    phase2: {
        title: "Plane 4 · Phase-2 Optimization & Fog Simulation",
        module: "src/quantize_prune.py · src/federated_phase2.py · src/hardware_sim.py",
        runtime: "UNSW-NB15 + CICIoT2023",
        detail: "Top-15 ablation (0.4818 F1), 30% pruning + INT8 (164.4 -> 11.1 KB, 177.9 us), Non-IID Fed-GBDT (0.4378 vs FedAvg 0.2265), 256 MB Fog-Pi4 Sim (37.53x mean / 45.13x p50 faster, 119.7x less energy vs Cloud WAN)."
    },
    ops: {
        title: "Plane 5 · Local XAI, SOC Policy & SIEM",
        module: "src/explain.py · src/security_logger.py · api/index.py",
        runtime: "RFC3339 Rotating JSONL",
        detail: "Per-flow Top-5 perturbation attribution (Attack/Benign Support), validation-tuned SOC thresholds (tau=0.35 / 0.70 / 0.80), X-Request-ID, rate limiting (429), and iptables/Suricata export."
    }
};

const CHART_PALETTE = [
    "#0a6c52", "#1d5a96", "#c97a1d", "#b83232",
    "#0f8a8a", "#5b5f97", "#6f8a3c", "#475569"
];

const CATEGORY_COLORS = {
    "Benign": "#117049",
    "BenignTraffic": "#117049",
    "DDoS": "#b83232",
    "Mirai": "#6d285c",
    "DoS": "#c97a1d",
    "Brute Force": "#0f8a8a",
    "Web-Based": "#8f4f12",
    "Spoofing": "#1d5a96",
    "Recon": "#5b5f97",
    "Attack": "#b83232"
};

const BASE_SLIDER_BOUNDS = {
    "feat-rate": { min: 0, max: 1500 },
    "feat-syn": { min: 0, max: 50 },
    "feat-ack": { min: 0, max: 50 },
    "feat-size": { min: 0, max: 1500 },
    "feat-iat": { min: 0, max: 500 },
    "feat-hdr": { min: 0, max: 65535 }
};

const FW_STORAGE_KEY = "fogids_fw_rules_v1";
const DEFAULT_FIREWALL_RULES = [
    { id: "FW-1092", ip: "198.51.100.44/32", vector: "DDoS-SYN_Flood", sev: "Critical", action: "IPTABLES_DROP", node: "Policy Template", time: "template" },
    { id: "FW-1093", ip: "203.0.113.89/32", vector: "Mirai-greip_flood", sev: "Critical", action: "PORT_ISOLATE", node: "Policy Template", time: "template" },
    { id: "FW-1094", ip: "192.0.2.112/32", vector: "DictionaryBruteForce", sev: "High", action: "RATE_LIMIT_10", node: "Policy Template", time: "template" },
    { id: "FW-1095", ip: "198.51.100.18/32", vector: "SqlInjection", sev: "High", action: "WAF_BLOCK", node: "Policy Template", time: "template" },
    { id: "FW-1096", ip: "203.0.113.14/32", vector: "Recon-PortScan", sev: "Low", action: "ALERT_LOG", node: "Policy Template", time: "template" }
];
function loadSavedFirewallRules() {
    try {
        const raw = localStorage.getItem(FW_STORAGE_KEY);
        if (raw) {
            const parsed = JSON.parse(raw);
            if (Array.isArray(parsed)) return parsed;
        }
    } catch {
        // Fallback to defaults if storage unavailable
    }
    return DEFAULT_FIREWALL_RULES.map(r => Object.assign({}, r));
}
function saveFirewallRules() {
    try { localStorage.setItem(FW_STORAGE_KEY, JSON.stringify(firewallRules)); } catch {}
}
let firewallRules = loadSavedFirewallRules();

// Replaced on startup with exact calibrated 46-D CICIoT2023 vectors from GET /api/v1/presets
const ATTACK_PRESETS = {
    "DDoS-SYN_Flood": { name: "DDoS-SYN_Flood", category: "DDoS", severity: "Critical", action: "Firewall Auto-Drop", features: { Rate: 117003.989, syn_flag_number: 1, TCP: 1 } },
    "Mirai-greip_flood": { name: "Mirai-greip_flood", category: "Mirai", severity: "Critical", action: "Isolate Edge Port", features: { Rate: 29306.239, UDP: 1 } },
    "DictionaryBruteForce": { name: "DictionaryBruteForce", category: "Brute Force", severity: "High", action: "Ban Source IP", features: { Rate: 0, SSH: 1, TCP: 1 } },
    "SqlInjection": { name: "SqlInjection", category: "Web-Based", severity: "High", action: "WAF Rule Trigger", features: { Rate: 0, HTTP: 1, TCP: 1 } },
    "Recon-PortScan": { name: "Recon-PortScan", category: "Recon", severity: "Low", action: "Monitor & Log", features: { Rate: 0, syn_flag_number: 1, rst_flag_number: 1 } },
    "BenignTraffic": { name: "BenignTraffic", category: "Benign", severity: "Normal", action: "Forward Packet", features: { Rate: 76864.365, TCP: 1 } }
};

function esc(val) {
    return String(val ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function sevTagClass(sev) {
    const s = String(sev || "").toLowerCase();
    if (s === "critical") return "tag-red";
    if (s === "high") return "tag-orange";
    if (s === "medium") return "tag-blue";
    if (s === "normal") return "tag-green";
    return "tag-neutral";
}

function fmtNum(v, decimals = 1) {
    const n = Number(v);
    if (!Number.isFinite(n)) return String(v ?? "");
    return Math.abs(n) >= 1000 ? n.toLocaleString(undefined, { maximumFractionDigits: 1 }) : n.toFixed(decimals);
}

// -----------------------------------------------------------------------------
// Clock, Health & Preset Hydration
// -----------------------------------------------------------------------------
function updateLiveClock() {
    const el = document.getElementById("header-utc-clock");
    if (el) el.innerText = new Date().toUTCString().split(" ")[4];
}

async function checkApiHealth() {
    const dot = document.getElementById("sidebar-api-dot");
    const text = document.getElementById("sidebar-api-text");
    try {
        const res = await fetch(`${API_BASE}/health`);
        if (!res.ok) throw new Error("non-200");
        const data = await res.json();
        isApiOnline = true;
        if (dot) dot.className = "status-dot green-dot";
        const mdlVal = document.getElementById("kpi-models-val");
        const mdlSub = document.getElementById("kpi-models-sub");
        if (typeof data.ml_models_loaded === "number") {
            isServerlessRuntime = true;
            if (text) text.innerText = `Online · ${data.ml_models_loaded} live ML${data.instance_id ? ` · ${data.instance_id}` : ""}`;
            if (mdlVal) mdlVal.innerText = `${data.ml_models_loaded} / ${data.available_models_count || 12}`;
            if (mdlSub) mdlSub.innerText = "Pure-Python live (12 local)";
        } else {
            isServerlessRuntime = false;
            if (text) text.innerText = `Online · ${data.available_models_count || 12} models (${Math.round(data.cpu_usage_pct || 0)}% CPU)`;
            if (mdlVal) mdlVal.innerText = `${data.available_models_count || 12} / 12`;
            if (mdlSub) mdlSub.innerText = "SHA-256 verified (local)";
        }
        if (data.active_fr5_tier) lastObservedTier = data.active_fr5_tier;
    } catch {
        isApiOnline = false;
        if (dot) dot.className = "status-dot red-dot";
        if (text) text.innerText = "API unreachable";
    }
}

async function refreshAllLivePanels() {
    await checkApiHealth();
    await Promise.allSettled([
        refreshSystemTelemetry(),
        refreshOpsDrift(),
        loadFleetStatus(),
        loadFirewallRules(),
        refreshSiemAlerts(),
    ]);
}

async function loadRealPresets() {
    try {
        const res = await fetch(`${API_BASE}/api/v1/presets`);
        if (!res.ok) return;
        const data = await res.json();
        const presets = data.presets || {};
        Object.keys(presets).forEach(k => {
            ATTACK_PRESETS[k] = presets[k];
        });
    } catch {
        // Keep minimal defaults when offline
    }
}

// -----------------------------------------------------------------------------
// Navigation
// -----------------------------------------------------------------------------
function toggleMobileNav() {
    const sb = document.querySelector(".sidebar");
    const btn = document.getElementById("mobile-menu-btn");
    if (!sb) return;
    const isOpen = sb.classList.toggle("mobile-open");
    if (btn) {
        btn.innerText = isOpen ? "Close" : "Menu";
        btn.setAttribute("aria-expanded", String(isOpen));
    }
}

function switchTab(tabId) {
    document.querySelectorAll(".nav-item").forEach(btn => btn.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(panel => panel.classList.remove("active"));

    const activeBtn = Array.from(document.querySelectorAll(".nav-item")).find(b => b.getAttribute("onclick")?.includes(`'${tabId}'`));
    if (activeBtn) activeBtn.classList.add("active");

    const sb = document.querySelector(".sidebar");
    const menuBtn = document.getElementById("mobile-menu-btn");
    if (sb && sb.classList.contains("mobile-open")) {
        sb.classList.remove("mobile-open");
        if (menuBtn) { menuBtn.innerText = "Menu"; menuBtn.setAttribute("aria-expanded", "false"); }
    }

    const target = document.getElementById(`tab-${tabId}`);
    if (target) target.classList.add("active");

    const titleEl = document.getElementById("current-view-title");
    if (titleEl) titleEl.innerText = TAB_TITLES[tabId] || "Fog-IDS";

    if (tabId === "flow" || tabId === "architecture") {
        // lightweight tabs
    }
    if (tabId === "fleet") {
        loadFleetStatus();
        refreshOpsDrift();
    }
    if (tabId === "stream") {
        if (!liveThroughputChart) initLiveThroughputChart();
        if (streamTotal === 0) {
            for (let i = 0; i < 4; i++) generateStreamRow();
        }
    }
    if (tabId === "tier" && !tierBubbleChart) initTierBubbleChart();
    if (tabId === "inspector") {
        if (!inspProbabilityChart) initInspProbabilityChart();
        if (!activeBaseFeatures) loadPresetFeatures("DDoS-SYN_Flood");
    }
    if (tabId === "firewall") {
        loadFirewallRules();
        refreshSiemAlerts();
    }
    if (tabId === "benchmark" && !phase2Cache) {
        loadPhase2Summary();
    }
    if (tabId === "api") {
        updateApiConsolePayload(document.getElementById("api-test-endpoint")?.value || "/health");
    }
}

// -----------------------------------------------------------------------------
// Tab 1: Traffic Monitor
// -----------------------------------------------------------------------------
function initLiveThroughputChart() {
    const ctx = document.getElementById("liveThroughputChart")?.getContext("2d");
    if (!ctx) return;

    liveThroughputChart = new Chart(ctx, {
        type: "line",
        data: {
            labels: [],
            datasets: [{
                label: "Measured API Latency (µs)",
                data: [],
                borderColor: "#0a6c52",
                backgroundColor: "rgba(29, 90, 150, 0.06)",
                borderWidth: 1.75,
                tension: 0.2,
                fill: true,
                pointRadius: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            layout: { padding: { left: 10, right: 8, top: 6, bottom: 2 } },
            scales: {
                x: { display: false },
                y: {
                    beginAtZero: true,
                    afterFit(axis) { axis.width = Math.max(axis.width, 58); },
                    grid: { color: "#e5e7eb" },
                    ticks: {
                        color: "#667085",
                        padding: 6,
                        maxTicksLimit: 5,
                        font: { family: "IBM Plex Mono", size: 10 }
                    }
                }
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: "#101815",
                    titleFont: { family: "IBM Plex Mono", size: 11 },
                    bodyFont: { family: "IBM Plex Mono", size: 11 }
                }
            }
        }
    });
}

async function loadRealSampleFlows() {
    try {
        const res = await fetch(`${API_BASE}/api/v1/sample-flows?limit=200`);
        if (!res.ok) return;
        const data = await res.json();
        if (Array.isArray(data.flows)) {
            realSampleFlows = data.flows;
            sampleFlowCursor = 0;
        }
    } catch {
        realSampleFlows = [];
    }
}

async function refreshSystemTelemetry() {
    const body = document.getElementById("host-telemetry-body");
    const sub = document.getElementById("telemetry-panel-sub");
    if (!body) return;
    try {
        const res = await fetch(`${API_BASE}/api/v1/system/live`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const d = await res.json();
        if (d.mode === "real_host_telemetry") {
            if (sub) sub.innerText = "Real host OS metrics via psutil (CPU, RAM, NIC I/O, live sockets)";
            const nicRows = (d.net_io?.active_nics || []).map(n =>
                `<div class="cluster-row"><span>${esc(n.name)}</span><b>${esc(n.packets_recv)} rx / ${esc(n.packets_sent)} tx</b></div>`
            ).join("") || `<div class="cluster-row"><span>Active NICs</span><b>None reporting</b></div>`;
            const sockRows = (d.connections?.sample || []).map(s =>
                `<div style="font-size:0.68rem;font-family:var(--font-mono);color:var(--ink-secondary);padding:3px 0;border-bottom:1px solid var(--border);">${esc(s.proto)} ${esc(s.local)} → ${esc(s.remote)}</div>`
            ).join("") || `<div style="font-size:0.72rem;color:var(--ink-muted);">No active outbound sockets sampled</div>`;
            body.innerHTML = `
                <div class="node-card">
                    <div class="node-title-row"><b>Host CPU &amp; Memory</b><span class="status-tag tag-green">REAL HOST</span></div>
                    <div class="node-stats">
                        <div><span>CPU </span><b>${Number(d.cpu_pct || 0).toFixed(1)}%</b></div>
                        <div><span>RAM </span><b>${Number(d.ram_pct || 0).toFixed(1)}%</b></div>
                        <div><span>Used </span><b>${esc(d.ram_used_gb)} GB</b></div>
                        <div><span>Total </span><b>${esc(d.ram_total_gb)} GB</b></div>
                    </div>
                </div>
                <div class="node-card">
                    <div class="node-title-row"><b>NIC Throughput (psutil)</b><span class="status-tag tag-blue">LIVE I/O</span></div>
                    <div class="node-stats" style="margin-bottom:6px;">
                        <div><span>Rate </span><b>${Number(d.net_io?.packets_per_sec || 0).toFixed(1)} p/s</b></div>
                        <div><span>Bandw. </span><b>${Number(d.net_io?.kb_per_sec || 0).toFixed(1)} KB/s</b></div>
                    </div>
                    <div class="cluster-summary-box">${nicRows}</div>
                </div>
                <div class="node-card">
                    <div class="node-title-row"><b>Active Sockets</b><span class="status-tag tag-neutral">${esc(d.connections?.established || 0)} ESTAB</span></div>
                    <div class="node-stats" style="margin-bottom:6px;">
                        <div><span>Total </span><b>${esc(d.connections?.total || 0)}</b></div>
                        <div><span>Listen </span><b>${esc(d.connections?.listen || 0)}</b></div>
                    </div>
                    ${sockRows}
                </div>
                <div class="node-card">
                    <div class="node-title-row"><b>Wire Sniffing Status</b><span class="status-tag tag-orange">DATASET</span></div>
                    <p style="font-size:0.72rem;color:var(--ink-secondary);">${esc(d.raw_packet_note)}</p>
                </div>`;
        } else {
            isServerlessRuntime = true;
            if (sub) sub.innerText = "Live Vercel serverless runtime telemetry (real process, API & drift counters)";
            const sockBtn = document.getElementById("live-sockets-btn");
            if (sockBtn) sockBtn.title = "Requires local START_DEMO.bat (localhost:8000) for OS socket access";
            const rssStr = d.process_rss_mb != null ? `${Number(d.process_rss_mb).toFixed(1)} MB` : "n/a";
            const driftCls = d.drift_status === "NOMINAL" ? "tag-green" : (d.drift_status === "DRIFT_ALERT" ? "tag-red" : (d.drift_status === "WATCH" ? "tag-orange" : "tag-neutral"));
            body.innerHTML = `
                <div class="node-card">
                    <div class="node-title-row"><b>Live Serverless Runtime</b><span class="status-tag tag-green">REAL-TIME</span></div>
                    <div class="node-stats">
                        <div><span>Instance </span><b>${esc(d.instance_id || "—")} (${esc(d.region || "edge")})</b></div>
                        <div><span>FR5 Tier </span><b>${esc(d.active_fr5_tier)}</b></div>
                        <div><span>Process RSS </span><b>${esc(rssStr)}</b></div>
                        <div><span>CPU Time </span><b>${Number(d.cpu_time_s || 0).toFixed(3)} s</b></div>
                        <div><span>Uptime </span><b>${esc(d.uptime_s)} s</b></div>
                        <div><span>ML Loaded </span><b>${esc(d.ml_models_loaded)} models</b></div>
                    </div>
                </div>
                <div class="node-card">
                    <div class="node-title-row"><b>Live API &amp; ML Counters</b><span class="status-tag ${driftCls}">${esc(d.drift_status || "WARMING_UP")}</span></div>
                    <div class="node-stats">
                        <div><span>Requests </span><b>${esc(d.requests_total ?? 0)}</b></div>
                        <div><span>Predictions </span><b>${esc(d.predictions_total ?? 0)}</b></div>
                        <div><span>Attacks </span><b>${esc(d.attacks_detected_total ?? 0)}</b></div>
                        <div><span>ACL Blocks </span><b>${esc(d.blocked_by_firewall_total ?? 0)}</b></div>
                        <div><span>Avg API </span><b>${Number(d.avg_latency_ms || 0).toFixed(2)} ms</b></div>
                        <div><span>p50 / p95 </span><b>${fmtNum(d.p50_latency_us || 0, 0)} / ${fmtNum(d.p95_latency_us || 0, 0)} µs</b></div>
                    </div>
                </div>
                <div class="node-card">
                    <div class="node-title-row"><b>Host NIC / OS Sockets</b><span class="status-tag tag-orange">LOCAL ONLY</span></div>
                    <p style="font-size:0.73rem;color:var(--ink-secondary);">${esc(d.note)}</p>
                </div>`;
        }
        // Sync top live KPI counters cleanly
        const kp = document.getElementById("kpi-live-preds");
        if (kp && typeof d.predictions_total === "number") kp.innerText = Math.max(d.predictions_total, streamTotal);
        const kb = document.getElementById("kpi-blocked-total");
        if (kb && typeof d.blocked_by_firewall_total === "number") {
            const best = Math.max(totalThreatsBlocked, d.blocked_by_firewall_total);
            kb.innerText = best;
        }
    } catch (e) {
        body.innerHTML = `<div class="node-card"><p style="font-size:0.74rem;color:var(--crit);">Telemetry unavailable: ${esc(e.message)}</p></div>`;
    }
}

function updateStreamRate(val) {
    streamRate = parseInt(val, 10);
    document.getElementById("stream-rate-display").innerText = val;
    if (isStreaming) {
        clearInterval(streamInterval);
        streamInterval = setInterval(generateStreamRow, 1000 / streamRate);
    }
}

async function runRealSampleBurst(count = 10) {
    if (!realSampleFlows.length) await loadRealSampleFlows();
    const accEl = document.getElementById("stream-accuracy-note");
    if (accEl) accEl.innerText = `Running ${count} real CICIoT2023 flows sequentially...`;
    for (let i = 0; i < count; i++) {
        await generateStreamRow();
    }
    refreshSystemTelemetry();
}

function injectAttackSurge(attackKey) {
    const p = ATTACK_PRESETS[attackKey] || ATTACK_PRESETS["DDoS-SYN_Flood"];
    for (let i = 0; i < 3; i++) {
        generateStreamRowWithPreset(p, `preset:${attackKey}`, p.category);
    }
}

function generateStreamRow() {
    if (realSampleFlows.length > 0) {
        const f = realSampleFlows[sampleFlowCursor % realSampleFlows.length];
        sampleFlowCursor += 1;
        generateStreamRowWithPreset(f, `CICIoT #${f.index}`, f.ground_truth_8 || "");
        return;
    }
    const keys = Object.keys(ATTACK_PRESETS);
    const k = keys[sampleFlowCursor % keys.length];
    sampleFlowCursor += 1;
    const p = ATTACK_PRESETS[k];
    generateStreamRowWithPreset(p, `preset:${k}`, p.category);
}

async function generateStreamRowWithPreset(p, sourceLabel, groundTruth) {
    const timeStr = new Date().toISOString().split("T")[1].slice(0, 8);
    let predCat = "-";
    let tierLabel = "-";
    let predConf = 0.0;
    let latencyUs = 0.0;
    let predSev = "Low";
    let fwAct = "ALLOW";
    let matchedRuleId = "";
    let obsCpu = null;

    if (isApiOnline) {
        try {
            const res = await fetch(`${API_BASE}/api/v1/predict/adaptive`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ features: p.features, task: "8class", prev_tier: lastObservedTier })
            });
            if (!res.ok) return;
            const data = await res.json();
            predCat = data.category || data.prediction;
            predSev = data.threat_severity;
            fwAct = data.firewall_action || "ALLOW";
            matchedRuleId = data.matched_rule_id || "";
            obsCpu = data.system_cpu_observed_pct;
            latencyUs = Number(data.latency_us || 0);
            predConf = typeof data.confidence === "number" ? data.confidence : 0.0;
            if (data.active_tier && data.model_selected) {
                lastObservedTier = data.active_tier;
                const cpuTag = obsCpu != null ? ` (${Math.round(obsCpu)}%)` : "";
                tierLabel = `${data.active_tier}${cpuTag} / ${data.model_selected}`;
                const sb = document.getElementById("sidebar-tier-label");
                if (sb) sb.innerText = `${data.active_tier} (${data.model_selected})`;
            }
        } catch {
            return;
        }
    } else {
        const text = document.getElementById("sidebar-api-text");
        if (text) text.innerText = "API unreachable — retry Refresh";
        if (isStreaming) toggleStream();
        return;
    }

    const gtNorm = String(groundTruth || "").trim();
    let gtHtml = `<span class="status-tag tag-neutral">—</span>`;
    if (gtNorm) {
        const isMatch = gtNorm.toLowerCase() === String(predCat).toLowerCase();
        streamTotal += 1;
        if (isMatch) streamMatched += 1;
        gtHtml = `<span class="status-tag ${isMatch ? "tag-green" : "tag-orange"}">${esc(gtNorm)} ${isMatch ? "OK" : "DIFF"}</span>`;
        const accEl = document.getElementById("stream-accuracy-note");
        if (accEl) {
            accEl.innerText = `Real CICIoT2023 stream · ${streamMatched}/${streamTotal} matched (${((100.0 * streamMatched) / streamTotal).toFixed(1)}%)`;
        }
    }

    const tbody = document.getElementById("stream-table-body");
    if (tbody) {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td class="mono" style="color: var(--ink-muted);">${esc(timeStr)}</td>
            <td class="mono" style="font-size: 0.72rem;"><b>${esc(sourceLabel || "flow")}</b></td>
            <td><b>${esc(predCat)}</b></td>
            <td>${gtHtml}</td>
            <td class="mono" style="font-size: 0.72rem;">${esc(tierLabel)}</td>
            <td class="num">${(predConf * 100).toFixed(1)}%</td>
            <td class="num">${fmtNum(latencyUs, 0)} µs</td>
            <td><span class="status-tag ${fwAct === "BLOCKED" ? "tag-red" : sevTagClass(predSev)}">${esc(fwAct === "BLOCKED" ? `BLOCKED ${matchedRuleId}` : predSev)}</span></td>
        `;
        tbody.insertBefore(tr, tbody.firstChild);
        if (tbody.children.length > 14) tbody.removeChild(tbody.lastChild);
    }

    if (predSev !== "Normal") {
        totalThreatsBlocked += 1;
        const el = document.getElementById("kpi-blocked-total");
        if (el) el.innerText = totalThreatsBlocked;
    }
    const kpEl = document.getElementById("kpi-live-preds");
    if (kpEl) {
        const cur = parseInt(kpEl.innerText.replace(/,/g, ""), 10) || 0;
        kpEl.innerText = Math.max(cur + 1, streamTotal);
    }

    if (liveThroughputChart) {
        liveThroughputChart.data.labels.push(timeStr);
        liveThroughputChart.data.datasets[0].data.push(Math.round(latencyUs));
        if (liveThroughputChart.data.labels.length > 24) {
            liveThroughputChart.data.labels.shift();
            liveThroughputChart.data.datasets[0].data.shift();
        }
        liveThroughputChart.update();
    }
}

function toggleStream() {
    const btn = document.getElementById("stream-toggle-btn");
    isStreaming = !isStreaming;
    if (isStreaming) {
        btn.innerText = "Stop Stream";
        btn.className = "btn btn-danger";
        streamInterval = setInterval(generateStreamRow, 1000 / streamRate);
    } else {
        btn.innerText = "Start Stream";
        btn.className = "btn btn-primary";
        clearInterval(streamInterval);
    }
}

function clearStreamTable() {
    const tbody = document.getElementById("stream-table-body");
    if (tbody) tbody.innerHTML = "";
    streamTotal = 0;
    streamMatched = 0;
    if (liveThroughputChart) {
        liveThroughputChart.data.labels = [];
        liveThroughputChart.data.datasets[0].data = [];
        liveThroughputChart.update();
    }
    const accEl = document.getElementById("stream-accuracy-note");
    if (accEl) accEl.innerText = "Replays real 46-feature flows from sample_test.csv to POST /api/v1/predict/adaptive";
}

async function scanLiveHostSockets() {
    const accEl = document.getElementById("stream-accuracy-note");
    const tbody = document.getElementById("stream-table-body");
    if (accEl) accEl.innerText = "Inspecting live host OS sockets via GET /api/v1/system/live-flows...";
    try {
        const res = await fetch(`${API_BASE}/api/v1/system/live-flows?limit=10`);
        const d = await res.json();
        if (!d.available) {
            if (accEl) accEl.innerText = d.caveat || "Live OS sockets require local START_DEMO.bat (localhost:8000).";
            return;
        }
        if (accEl) {
            accEl.innerText = `Live OS sockets (${d.count}) · Host ${Number(d.host_packets_per_sec || 0).toFixed(1)} p/s · avg ${Number(d.host_avg_pkt_bytes || 0).toFixed(0)} B (no Npcap)`;
        }
        if (tbody && Array.isArray(d.flows)) {
            const timeStr = new Date().toISOString().split("T")[1].slice(0, 8);
            d.flows.slice().reverse().forEach(f => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td class="mono" style="color: var(--ink-muted);">${esc(timeStr)}</td>
                    <td class="mono" style="font-size: 0.70rem;"><b>${esc(f.proto)} ${esc(f.remote)}</b></td>
                    <td><b>${esc(f.prediction)}</b></td>
                    <td><span class="status-tag tag-blue">OS ${esc(f.status)}</span></td>
                    <td class="mono" style="font-size: 0.72rem;">psutil / LightGBM</td>
                    <td class="num">${(Number(f.confidence || 0) * 100).toFixed(1)}%</td>
                    <td class="num">${fmtNum(f.latency_us, 0)} µs</td>
                    <td><span class="status-tag ${f.firewall_action === "BLOCKED" ? "tag-red" : sevTagClass(f.severity)}">${esc(f.firewall_action === "BLOCKED" ? `BLOCKED ${f.matched_rule_id || ""}` : f.severity)}</span></td>
                `;
                tbody.insertBefore(tr, tbody.firstChild);
                if (tbody.children.length > 14) tbody.removeChild(tbody.lastChild);
            });
        }
    } catch (e) {
        if (accEl) accEl.innerText = `Live socket scan failed: ${e.message}`;
    }
}

// -----------------------------------------------------------------------------
// Tab 2: Tier Control (FR5)
// -----------------------------------------------------------------------------
let tierTimer = null;
function applyTierCardUI(tier, modelName, cpuNum, obsLat) {
    const card = document.getElementById("tier-display-card");
    const titleEl = document.getElementById("active-tier-title");
    const modelEl = document.getElementById("active-tier-model");
    const descEl = document.getElementById("active-tier-desc");
    const sb = document.getElementById("sidebar-tier-label");
    if (!card || !titleEl) return;

    const specs = {
        FULL: { color: "#117049", model: "LightGBM (150 trees)", desc: "Nominal load — 0.8099 Macro-F1 (1.88 ms benchmark)." },
        REDUCED: { color: "#1d5a96", model: "CompactMLP (64, 32)", desc: "Moderate pressure — 132.1 µs streaming, 135.4 KB footprint." },
        MINIMAL: { color: "#9f520c", model: "LogReg (L2)", desc: "High pressure — 78.6 µs emergency tier, 5.3 KB footprint." }
    };
    const sp = specs[tier] || specs.FULL;
    titleEl.innerText = `${tier} TIER`;
    card.style.borderColor = "#c2c8d1";
    modelEl.innerText = `Model: ${modelName || sp.model}`;
    descEl.innerText = `${sp.desc} Target CPU: ${cpuNum}%.${obsLat ? ` API call: ${fmtNum(obsLat, 1)} µs.` : ""}`;
    if (sb) sb.innerText = `${tier} (${modelName || sp.model.split(" ")[0]})`;
}

function updateTierSimulation(cpu) {
    const cpuNum = Number(cpu);
    document.getElementById("tier-cpu-val").innerText = `${cpuNum}%`;
    clearTimeout(tierTimer);
    tierTimer = setTimeout(async () => {
        if (!isApiOnline) {
            applyTierCardUI(cpuNum < 45 ? "FULL" : (cpuNum < 75 ? "REDUCED" : "MINIMAL"), null, cpuNum);
            return;
        }
        try {
            const res = await fetch(`${API_BASE}/api/v1/predict/adaptive`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ features: ATTACK_PRESETS["DDoS-SYN_Flood"].features, task: "8class", cpu_pct: cpuNum, prev_tier: lastObservedTier })
            });
            if (res.ok) {
                const d = await res.json();
                lastObservedTier = d.active_tier || lastObservedTier;
                applyTierCardUI(d.active_tier, d.model_selected, cpuNum, d.latency_us);
            }
        } catch {
            applyTierCardUI(cpuNum < 45 ? "FULL" : (cpuNum < 75 ? "REDUCED" : "MINIMAL"), null, cpuNum);
        }
    }, 90);
}

let sweepRunning = false;
async function runHysteresisSweep() {
    if (sweepRunning) return;
    clearTimeout(tierTimer);
    sweepRunning = true;
    const btn = document.querySelector("#tab-tier .btn-primary");
    if (btn) btn.disabled = true;
    const tbody = document.getElementById("fr5-sweep-tbody");
    if (!tbody) { sweepRunning = false; if (btn) btn.disabled = false; return; }
    tbody.innerHTML = `<tr><td colspan="6" style="color: var(--ink-muted);">Running atomic FR5 hysteresis sweep via POST /api/v1/fr5/sweep...</td></tr>`;

    try {
        const res = await fetch(`${API_BASE}/api/v1/fr5/sweep`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                cpu_sequence: [20, 60, 90, 72, 35],
                features: ATTACK_PRESETS["DDoS-SYN_Flood"].features,
                task: "8class"
            })
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const payload = await res.json();
        const steps = Array.isArray(payload.steps) ? payload.steps : [];
        const rows = steps.map(st => {
            const tier = st.active_tier;
            document.getElementById("tier-cpu-slider").value = st.cpu_pct;
            document.getElementById("tier-cpu-val").innerText = `${st.cpu_pct}%`;
            lastObservedTier = tier;
            applyTierCardUI(tier, st.model_selected, st.cpu_pct, st.latency_us);
            return `
                <tr>
                    <td class="mono">${esc(st.step)}</td>
                    <td class="num">${esc(st.cpu_pct)}%</td>
                    <td><span class="status-tag ${tier === "FULL" ? "tag-green" : (tier === "REDUCED" ? "tag-blue" : "tag-orange")}">${esc(tier)}</span></td>
                    <td class="mono">${esc(st.model_selected)}</td>
                    <td class="num">${(Number(st.confidence || 0) * 100).toFixed(2)}%</td>
                    <td>${esc(st.behavior)}</td>
                </tr>
            `;
        });
        tbody.innerHTML = rows.join("");
        refreshSystemTelemetry();
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="6">Sweep error: ${esc(err.message)}</td></tr>`;
    } finally {
        sweepRunning = false;
        if (btn) btn.disabled = false;
    }
}

function initTierBubbleChart() {
    const ctx = document.getElementById("tierBubbleChart")?.getContext("2d");
    if (!ctx) return;

    tierBubbleChart = new Chart(ctx, {
        type: "bubble",
        data: {
            datasets: [
                { label: "LogReg (Minimal · 5.3 KB)", data: [{ x: 78.6, y: 0.5480, r: 7 }], backgroundColor: "rgba(146, 64, 14, 0.72)", borderColor: "#9f520c", borderWidth: 1.2 },
                { label: "CompactMLP (Reduced · 135.4 KB)", data: [{ x: 132.1, y: 0.6432, r: 13 }], backgroundColor: "rgba(29, 90, 150, 0.72)", borderColor: "#0a6c52", borderWidth: 1.2 },
                { label: "LightGBM (Full · 4.1 MB)", data: [{ x: 1876.0, y: 0.8099, r: 22 }], backgroundColor: "rgba(22, 101, 52, 0.72)", borderColor: "#117049", borderWidth: 1.2 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            layout: { padding: { right: 18, top: 8 } },
            scales: {
                x: {
                    type: "logarithmic",
                    min: 40,
                    max: 5000,
                    title: { display: true, text: "Single-Row Streaming Latency (µs, log scale)", color: "#3a404a", font: { family: "IBM Plex Mono", size: 10 } },
                    grid: { color: "#e5e7eb" },
                    ticks: { color: "#606772", font: { family: "IBM Plex Mono", size: 10 } }
                },
                y: {
                    title: { display: true, text: "Macro-F1 (8-Class)", color: "#3a404a", font: { family: "IBM Plex Mono", size: 10 } },
                    min: 0.5,
                    max: 0.88,
                    grid: { color: "#e5e7eb" },
                    ticks: { color: "#606772", font: { family: "IBM Plex Mono", size: 10 } }
                }
            },
            plugins: {
                legend: { labels: { color: "#101815", font: { family: "Manrope", size: 11 } } },
                tooltip: { backgroundColor: "#101815", titleFont: { family: "IBM Plex Mono" }, bodyFont: { family: "IBM Plex Mono" } }
            }
        }
    });
}

// -----------------------------------------------------------------------------
// Tab 3: Flow Vector Inspector & Live XAI
// -----------------------------------------------------------------------------
function loadPresetFeatures(presetKey) {
    const p = ATTACK_PRESETS[presetKey] || ATTACK_PRESETS["DDoS-SYN_Flood"];
    activeBaseFeatures = Object.assign({}, p.features);
    sliderTouched = {};

    const showVal = (v) => {
        const n = Number(v || 0);
        return Math.abs(n) > 100 ? n.toFixed(0) : n.toFixed(2);
    };
    const setSlider = (id, key) => {
        const val = Number(p.features[key] || 0);
        const input = document.getElementById(id);
        const label = document.getElementById(`${id}-val`);
        const base = BASE_SLIDER_BOUNDS[id] || { min: 0, max: 1500 };
        if (input) {
            input.min = Math.min(base.min, Math.floor(val));
            input.max = Math.max(base.max, Math.ceil(val * 1.15) || base.max);
            input.value = val;
        }
        if (label) label.innerText = showVal(val);
    };
    setSlider("feat-rate", "Rate");
    setSlider("feat-syn", "syn_count");
    setSlider("feat-ack", "ack_count");
    setSlider("feat-size", "Tot size");
    setSlider("feat-iat", "IAT");
    setSlider("feat-hdr", "Header_Length");

    executeInspection();
}

function initInspProbabilityChart() {
    const ctx = document.getElementById("inspProbabilityChart")?.getContext("2d");
    if (!ctx) return;

    inspProbabilityChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels: ["DDoS", "DoS", "Mirai", "Spoofing", "Recon", "Benign", "Brute Force", "Web-Based"],
            datasets: [{
                label: "Probability",
                data: [0, 0, 0, 0, 0, 0, 0, 0],
                backgroundColor: "#0a6c52",
                borderRadius: 2
            }]
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            scales: {
                x: { min: 0, max: 1, grid: { color: "#e5e7eb" }, ticks: { color: "#606772", font: { family: "IBM Plex Mono", size: 10 } } },
                y: { grid: { display: false }, ticks: { color: "#101815", font: { family: "IBM Plex Mono", size: 10 } } }
            },
            plugins: {
                legend: { display: false },
                tooltip: { backgroundColor: "#101815", titleFont: { family: "IBM Plex Mono" }, bodyFont: { family: "IBM Plex Mono" } }
            }
        }
    });
}

let inspectionSeq = 0;
async function executeInspection() {
    const seqId = ++inspectionSeq;
    const presetKey = document.getElementById("vector-preset")?.value || "DDoS-SYN_Flood";
    const model = document.getElementById("inspector-model")?.value || "LightGBM";
    const task = document.getElementById("inspector-task")?.value || "8class";
    const p = ATTACK_PRESETS[presetKey] || ATTACK_PRESETS["DDoS-SYN_Flood"];
    const noteEl = document.getElementById("inspector-runtime-note");

    const merged = Object.assign({}, activeBaseFeatures || p.features);
    if (sliderTouched["Rate"]) merged["Rate"] = parseFloat(document.getElementById("feat-rate").value);
    if (sliderTouched["syn_count"]) merged["syn_count"] = parseFloat(document.getElementById("feat-syn").value);
    if (sliderTouched["ack_count"]) merged["ack_count"] = parseFloat(document.getElementById("feat-ack").value);
    if (sliderTouched["Tot size"]) merged["Tot size"] = parseFloat(document.getElementById("feat-size").value);
    if (sliderTouched["IAT"]) merged["IAT"] = parseFloat(document.getElementById("feat-iat").value);
    if (sliderTouched["Header_Length"]) merged["Header_Length"] = parseFloat(document.getElementById("feat-hdr").value);

    const customSrcIp = document.getElementById("custom-src-ip")?.value?.trim() || null;
    try {
        const res = await fetch(`${API_BASE}/api/v1/predict`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ features: merged, model_name: model, task: task, include_explanation: true, src_ip: customSrcIp })
        });
        if (seqId !== inspectionSeq) return;
        if (!res.ok) {
            if (noteEl) {
                noteEl.style.display = "block";
                noteEl.innerText = `API error: HTTP ${res.status}`;
            }
            return;
        }
        const data = await res.json();
        if (seqId !== inspectionSeq) return;

        if (noteEl) {
            if (data.runtime_note) {
                noteEl.style.display = "block";
                noteEl.innerText = data.runtime_note;
            } else {
                noteEl.style.display = "none";
            }
        }

        lastInspection = { category: data.category, severity: data.threat_severity, preset: presetKey };

        document.getElementById("insp-prediction").innerText = data.category;
        document.getElementById("insp-category").innerText = `${data.model_used} · ${data.task}`;
        document.getElementById("insp-confidence").innerText = `${(data.confidence * 100).toFixed(2)}%`;
        document.getElementById("insp-latency").innerText = `${fmtNum(data.latency_us, 0)} µs`;
        document.getElementById("insp-action").innerText = data.firewall_action === "BLOCKED"
            ? `BLOCKED (${data.matched_rule_id || "ACL"})`
            : (data.threat_severity === "Normal" ? "Forward" : "Monitor / Alert");

        const sevEl = document.getElementById("insp-severity");
        sevEl.innerText = String(data.threat_severity).toUpperCase();
        sevEl.className = `status-tag ${sevTagClass(data.threat_severity)}`;

        const xaiTbody = document.getElementById("xai-table-body");
        if (xaiTbody) {
            const list = Array.isArray(data.feature_attributions) ? data.feature_attributions : [];
            xaiTbody.innerHTML = list.length
                ? list.map(item => {
                    const imp = Number(item.impact ?? item.impact_score ?? item.contribution ?? 0);
                    const rawVal = item.value ?? item.raw_value ?? 0;
                    const dir = String(item.direction || (data.category === "Benign" ? (imp >= 0 ? "Benign Support" : "Attack Signal") : (imp >= 0 ? "Attack Support" : "Normalizer")));
                    const cls = dir.toLowerCase().includes("benign")
                        ? "tag-green"
                        : (dir.toLowerCase().includes("attack") ? "tag-red" : "tag-blue");
                    return `
                        <tr>
                            <td><code>${esc(item.feature || "feature")}</code></td>
                            <td class="num">${fmtNum(rawVal, 2)}</td>
                            <td class="num" style="font-weight: 600;">${imp >= 0 ? "+" : ""}${imp.toFixed(4)}</td>
                            <td><span class="status-tag ${cls}">${esc(dir)}</span></td>
                        </tr>
                    `;
                }).join("")
                : `<tr><td colspan="4" style="color: var(--ink-muted);">No attributions returned.</td></tr>`;
        }

        if (!inspProbabilityChart) initInspProbabilityChart();
        if (inspProbabilityChart && data.probabilities) {
            const entries = Object.entries(data.probabilities).sort((a, b) => b[1] - a[1]);
            inspProbabilityChart.data.labels = entries.map(e => e[0]);
            inspProbabilityChart.data.datasets[0].data = entries.map(e => e[1]);
            inspProbabilityChart.data.datasets[0].backgroundColor = entries.map((_, i) => i === 0 ? "#0a6c52" : "#cbd5cf");
            inspProbabilityChart.update();
        }
    } catch (e) {
        if (noteEl) {
            noteEl.style.display = "block";
            noteEl.innerText = `Classification request failed: ${e.message}`;
        }
    }
}

// -----------------------------------------------------------------------------
// Tab 4: Firewall Rules (Backend ACL Sync) & Live SIEM Event Log
// -----------------------------------------------------------------------------
async function classifyCustomFlow() {
    const raw = (document.getElementById("custom-flow-input")?.value || "").trim();
    const noteEl = document.getElementById("inspector-runtime-note");
    if (!raw) {
        if (noteEl) { noteEl.style.display = "block"; noteEl.innerText = "Paste a JSON feature object or 46 comma-separated numeric values first."; }
        return;
    }
    try {
        let parsed;
        if (raw.startsWith("{") || raw.startsWith("[")) {
            parsed = JSON.parse(raw);
            if (parsed && typeof parsed === "object" && !Array.isArray(parsed) && parsed.features) {
                parsed = parsed.features;
            }
        } else {
            parsed = raw.split(/[\s,;]+/).filter(Boolean).map(Number);
            if (parsed.some(n => !Number.isFinite(n))) {
                throw new Error("CSV row must contain only numeric values.");
            }
        }
        activeBaseFeatures = Array.isArray(parsed) ? parsed : Object.assign({}, parsed);
        sliderTouched = {};
        if (Array.isArray(parsed)) {
            const model = document.getElementById("inspector-model")?.value || "LightGBM";
            const task = document.getElementById("inspector-task")?.value || "8class";
            const customSrcIp = document.getElementById("custom-src-ip")?.value?.trim() || null;
            const res = await fetch(`${API_BASE}/api/v1/predict`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ features: parsed, model_name: model, task: task, include_explanation: true, src_ip: customSrcIp })
            });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();
            document.getElementById("insp-prediction").innerText = data.category;
            document.getElementById("insp-category").innerText = `${data.model_used} · custom CSV`;
            document.getElementById("insp-confidence").innerText = `${(data.confidence * 100).toFixed(2)}%`;
            document.getElementById("insp-latency").innerText = `${fmtNum(data.latency_us, 0)} µs`;
            document.getElementById("insp-action").innerText = data.firewall_action === "BLOCKED" ? `BLOCKED (${data.matched_rule_id})` : data.firewall_action || "ALLOW";
            const sevEl = document.getElementById("insp-severity");
            sevEl.innerText = String(data.threat_severity).toUpperCase();
            sevEl.className = `status-tag ${sevTagClass(data.threat_severity)}`;
            const xaiTbody = document.getElementById("xai-table-body");
            if (xaiTbody) {
                const list = Array.isArray(data.feature_attributions) ? data.feature_attributions : [];
                xaiTbody.innerHTML = list.length
                    ? list.map(item => {
                        const imp = Number(item.impact ?? item.impact_score ?? item.contribution ?? 0);
                        const rawVal = item.value ?? item.raw_value ?? 0;
                        const dir = String(item.direction || (data.category === "Benign" ? (imp >= 0 ? "Benign Support" : "Attack Signal") : (imp >= 0 ? "Attack Support" : "Normalizer")));
                        const cls = dir.toLowerCase().includes("benign") ? "tag-green" : (dir.toLowerCase().includes("attack") ? "tag-red" : "tag-blue");
                        return `<tr><td><code>${esc(item.feature || "feature")}</code></td><td class="num">${fmtNum(rawVal, 2)}</td><td class="num" style="font-weight: 600;">${imp >= 0 ? "+" : ""}${imp.toFixed(4)}</td><td><span class="status-tag ${cls}">${esc(dir)}</span></td></tr>`;
                    }).join("")
                    : `<tr><td colspan="4" style="color: var(--ink-muted);">No attributions returned.</td></tr>`;
            }
            if (!inspProbabilityChart) initInspProbabilityChart();
            if (inspProbabilityChart && data.probabilities) {
                const entries = Object.entries(data.probabilities).sort((a, b) => b[1] - a[1]);
                inspProbabilityChart.data.labels = entries.map(e => e[0]);
                inspProbabilityChart.data.datasets[0].data = entries.map(e => e[1]);
                inspProbabilityChart.data.datasets[0].backgroundColor = entries.map((_, i) => i === 0 ? "#0a6c52" : "#cbd5cf");
                inspProbabilityChart.update();
            }
            if (noteEl) { noteEl.style.display = "block"; noteEl.innerText = `Classified ${parsed.length}-value custom CSV flow via ${data.model_used} (${data.firewall_action || "ALLOW"}).`; }
            return;
        }
        await executeInspection();
    } catch (e) {
        if (noteEl) { noteEl.style.display = "block"; noteEl.innerText = `Custom flow parse error: ${e.message}`; }
    }
}

async function loadFirewallRules() {
    const msgEl = document.getElementById("fw-status-msg");
    try {
        const localSaved = loadSavedFirewallRules();
        const res = await fetch(`${API_BASE}/api/v1/firewall/rules`);
        if (res.ok) {
            const d = await res.json();
            if (Array.isArray(d.rules)) {
                // Re-sync browser-created custom rules (FW-2xxx+) if Vercel hit a cold-started instance
                const serverIds = new Set(d.rules.map(r => r.id));
                const localCustom = localSaved.filter(r => /^FW-2\d{3,}$/.test(String(r.id)) && !serverIds.has(r.id));
                const merged = d.rules.slice();
                if (localCustom.length > 0 && isServerlessRuntime) {
                    for (const cr of localCustom.slice(0, 10)) {
                        try {
                            const sr = await fetch(`${API_BASE}/api/v1/firewall/rules`, {
                                method: "POST",
                                headers: { "Content-Type": "application/json" },
                                body: JSON.stringify({ ip: cr.ip, vector: cr.vector, sev: cr.sev, action: cr.action, node: cr.node })
                            });
                            if (sr.ok) {
                                const sd = await sr.json();
                                if (sd.rule && !merged.some(m => m.id === sd.rule.id)) merged.unshift(sd.rule);
                            }
                        } catch {}
                    }
                }
                firewallRules = merged;
                saveFirewallRules();
            }
            if (msgEl) msgEl.innerText = `Live ACL synced · ${firewallRules.length} active rule(s) enforced on /predict and /predict/adaptive`;
        }
    } catch {
        if (msgEl) msgEl.innerText = "Showing cached rules (API unreachable).";
    }
    renderFirewallTable();
}

function renderFirewallTable() {
    const tbody = document.getElementById("firewall-rules-tbody");
    const countEl = document.getElementById("fw-active-rules");
    if (countEl) countEl.innerText = firewallRules.length;
    if (!tbody) return;

    tbody.innerHTML = firewallRules.map(r => `
        <tr>
            <td class="mono"><b>${esc(r.id)}</b></td>
            <td><code>${esc(r.ip)}</code></td>
            <td>${esc(r.vector)}</td>
            <td><span class="status-tag ${sevTagClass(r.sev)}">${esc(r.sev)}</span></td>
            <td class="mono" style="font-size: 0.74rem;">${esc(r.action)}</td>
            <td>${esc(r.node)}</td>
            <td class="mono">${esc(r.time)}</td>
            <td><button class="btn btn-sm btn-outline" onclick="removeFirewallRule('${esc(r.id)}')">Remove</button></td>
        </tr>
    `).join("");
}

async function addFirewallRuleFromForm() {
    const ip = (document.getElementById("fw-add-ip")?.value || "").trim();
    const vector = document.getElementById("fw-add-vector")?.value || "DDoS";
    const sev = document.getElementById("fw-add-sev")?.value || "High";
    const action = document.getElementById("fw-add-action")?.value || "IPTABLES_DROP";
    const msgEl = document.getElementById("fw-status-msg");
    try {
        const res = await fetch(`${API_BASE}/api/v1/firewall/rules`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ip, vector, sev, action, node: "Console Rule" })
        });
        const d = await res.json();
        if (!res.ok) throw new Error(d.detail || `HTTP ${res.status}`);
        if (msgEl) msgEl.innerText = `Enforced ${d.rule.id}: ${d.rule.ip} (${d.rule.vector}) → ${d.rule.action}`;
        await loadFirewallRules();
    } catch (e) {
        if (msgEl) msgEl.innerText = `Rule error: ${e.message}`;
    }
}

async function triggerManualFirewallRule() {
    const customIp = (document.getElementById("custom-src-ip")?.value || "").trim();
    const ruleSeq = fwRuleCounter++;
    const targetIp = customIp ? (customIp.includes("/") ? customIp : `${customIp}/32`) : `192.0.2.${(ruleSeq % 200) + 1}/32`;
    const payload = {
        ip: targetIp,
        vector: lastInspection.category || lastInspection.preset || "DDoS",
        sev: lastInspection.severity || "High",
        action: lastInspection.severity === "Normal" ? "ALLOW_FLOW" : "IPTABLES_DROP",
        node: "Inspector Rule"
    };
    const msgEl = document.getElementById("fw-status-msg");
    try {
        const res = await fetch(`${API_BASE}/api/v1/firewall/rules`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const d = await res.json();
        if (!res.ok) throw new Error(d.detail || `HTTP ${res.status}`);
        firewallRules.unshift(d.rule);
        saveFirewallRules();
        if (msgEl) msgEl.innerText = `Added ${d.rule.id}: ${d.rule.ip} (${d.rule.vector}) → ${d.rule.action}`;
    } catch (e) {
        if (msgEl) msgEl.innerText = `Add rule failed: ${e.message}`;
    }
    switchTab("firewall");
}

async function removeFirewallRule(ruleId) {
    const msgEl = document.getElementById("fw-status-msg");
    try {
        const res = await fetch(`${API_BASE}/api/v1/firewall/rules/${encodeURIComponent(ruleId)}`, { method: "DELETE" });
        if (res.status === 401) {
            if (msgEl) msgEl.innerText = "Delete blocked: X-API-Key required by server (HTTP 401).";
            return;
        }
        if (!res.ok && res.status !== 404) {
            const d = await res.json().catch(() => ({}));
            if (msgEl) msgEl.innerText = `Delete failed: ${d.detail || `HTTP ${res.status}`}`;
            return;
        }
        firewallRules = firewallRules.filter(r => r.id !== ruleId);
        saveFirewallRules();
        renderFirewallTable();
        if (msgEl) msgEl.innerText = `Removed ${ruleId} · ${firewallRules.length} active rule(s).`;
    } catch (e) {
        if (msgEl) msgEl.innerText = `Delete error: ${e.message}`;
    }
}

async function resetFirewallRules() {
    const msgEl = document.getElementById("fw-status-msg");
    try {
        const res = await fetch(`${API_BASE}/api/v1/firewall/rules/reset`, { method: "POST" });
        if (res.status === 401) {
            if (msgEl) msgEl.innerText = "Reset blocked: X-API-Key required by server (HTTP 401).";
            return;
        }
        if (res.ok) {
            const d = await res.json();
            if (Array.isArray(d.rules)) firewallRules = d.rules;
            saveFirewallRules();
            renderFirewallTable();
            if (msgEl) msgEl.innerText = `Reset to ${firewallRules.length} baseline ACL rules.`;
            return;
        }
    } catch (e) {
        if (msgEl) msgEl.innerText = `Reset error: ${e.message}`;
        return;
    }
    firewallRules = DEFAULT_FIREWALL_RULES.map(r => Object.assign({}, r));
    saveFirewallRules();
    renderFirewallTable();
}

async function refreshSiemAlerts() {
    const tbody = document.getElementById("siem-alerts-tbody");
    const countEl = document.getElementById("siem-total-count");
    try {
        const res = await fetch(`${API_BASE}/api/v1/alerts?limit=30`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const d = await res.json();
        const alerts = d.alerts || [];
        if (countEl) countEl.innerText = d.total_count ?? d.count ?? alerts.length;
        if (!tbody) return;
        tbody.innerHTML = alerts.map(a => {
            const label = a.threat?.label || a.prediction || "-";
            const sev = a.threat?.severity || a.severity || "Low";
            const conf = Number(a.threat?.confidence ?? a.confidence ?? 0);
            const lat = Number(a.performance?.inference_latency_us ?? a.latency_us ?? 0);
            const model = a.performance?.model || a.model_used || "-";
            const src = a.source || "local_jsonl";
            return `
                <tr>
                    <td class="mono" style="font-size: 0.72rem;">${esc(a.timestamp || "-")}</td>
                    <td class="mono">${esc(a.node_id || "-")}</td>
                    <td><span class="status-tag ${src === "live_inference" ? "tag-blue" : "tag-neutral"}">${esc(src)}</span></td>
                    <td><b>${esc(label)}</b></td>
                    <td><span class="status-tag ${sevTagClass(sev)}">${esc(sev)}</span></td>
                    <td class="num">${(conf * 100).toFixed(1)}%</td>
                    <td class="mono" style="font-size: 0.74rem;">${esc(model)}</td>
                    <td class="num">${fmtNum(lat, 0)} µs</td>
                </tr>
            `;
        }).join("");
    } catch (e) {
        if (tbody) tbody.innerHTML = `<tr><td colspan="8">Failed to load alerts: ${esc(e.message)}</td></tr>`;
    }
}

function _downloadText(content, filename, mime = "text/plain") {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 500);
}

function exportIptablesRules() {
    const lines = ["#!/usr/bin/env bash", "# Generated by Fog-IDS Console (draft policy)", "set -e"];
    firewallRules.forEach(r => {
        if (r.action === "IPTABLES_DROP" || r.action === "WAF_BLOCK" || r.action === "PORT_ISOLATE") {
            lines.push(`# ${r.id} (${r.vector}, ${r.sev}, ${r.action})`);
            lines.push(`iptables -A INPUT -s ${r.ip} -j DROP`);
        } else if (r.action === "RATE_LIMIT_10") {
            lines.push(`# ${r.id} (${r.vector}, ${r.sev}, RATE_LIMIT_10)`);
            lines.push(`iptables -A INPUT -s ${r.ip} -m limit --limit 10/min --limit-burst 20 -j ACCEPT`);
            lines.push(`iptables -A INPUT -s ${r.ip} -j DROP`);
        } else if (r.action === "ALERT_LOG") {
            lines.push(`# ${r.id} (${r.vector}, ${r.sev}, ALERT_LOG)`);
            lines.push(`iptables -A INPUT -s ${r.ip} -j LOG --log-prefix "FOGIDS_${r.id}: "`);
        }
    });
    _downloadText(lines.join("\n") + "\n", "fogids_iptables_rules.sh");
}

function exportSnortRules() {
    const lines = ["# Generated by Fog-IDS Console (Suricata / Snort draft policy)"];
    firewallRules.forEach((r, idx) => {
        const sid = 900001 + idx;
        if (r.action === "ALERT_LOG") {
            lines.push(`alert ip ${r.ip} any -> any any (msg:"Fog-IDS ALERT ${r.vector} (${r.sev})"; sid:${sid}; rev:1;)`);
        } else if (r.action === "ALLOW_FLOW") {
            lines.push(`pass ip ${r.ip} any -> any any (msg:"Fog-IDS ALLOW ${r.vector}"; sid:${sid}; rev:1;)`);
        } else {
            lines.push(`drop ip ${r.ip} any -> any any (msg:"Fog-IDS ${r.action} ${r.vector} (${r.sev})"; sid:${sid}; rev:1;)`);
        }
    });
    _downloadText(lines.join("\n") + "\n", "fogids_suricata.rules");
}

let lastAuditReportHtml = "";

function _buildAuditReportInnerHtml(bundle) {
    const now = new Date().toISOString();
    const h = bundle.health || {};
    const m = bundle.metrics || {};
    const dr = bundle.drift || {};
    const fl = bundle.fleet || {};
    const rules = Array.isArray(bundle.rules?.rules) ? bundle.rules.rules : firewallRules;
    const alerts = Array.isArray(bundle.alerts?.alerts) ? bundle.alerts.alerts : [];
    const totalAlerts = bundle.alerts?.total_count ?? bundle.alerts?.count ?? alerts.length;
    const p2 = bundle.phase2 || {};
    const tm = p2.tinyml_export || null;
    const hwRows = Array.isArray(p2.tables?.hardware_simulation) ? p2.tables.hardware_simulation : [];
    const fogRow = hwRows.find(r => r.profile === "Fog-Pi4-Sim-256MB" && r.model_mode === "CompactMLP-INT8");
    const cldRow = hwRows.find(r => r.profile === "Cloud-Baseline-WAN");

    const rulesRows = rules.length
        ? rules.map(r => `<tr><td class="mono"><b>${esc(r.id)}</b></td><td class="mono">${esc(r.ip)}</td><td>${esc(r.vector)}</td><td>${esc(r.sev)}</td><td class="mono">${esc(r.action)}</td><td>${esc(r.node)}</td><td class="mono">${esc(r.time)}</td></tr>`).join("")
        : `<tr><td colspan="7">No active ACL rules found.</td></tr>`;

    const alertRows = alerts.length
        ? alerts.slice(0, 25).map(a => {
            const label = a.threat?.label || a.prediction || "-";
            const sev = a.threat?.severity || a.severity || "Low";
            const conf = Number(a.threat?.confidence ?? a.confidence ?? 0);
            const lat = Number(a.performance?.inference_latency_us ?? a.latency_us ?? 0);
            const model = a.performance?.model || a.model_used || "-";
            return `<tr><td class="mono">${esc(a.timestamp || "-")}</td><td class="mono">${esc(a.node_id || "-")}</td><td>${esc(a.source || "live")}</td><td><b>${esc(label)}</b></td><td>${esc(sev)}</td><td class="mono">${(conf * 100).toFixed(1)}%</td><td class="mono">${esc(model)}</td><td class="mono">${fmtNum(lat, 0)} µs</td></tr>`;
        }).join("")
        : `<tr><td colspan="8">No SIEM alerts recorded on this instance yet.</td></tr>`;

    const fleetNodes = Array.isArray(fl.nodes) ? fl.nodes : [];
    const fleetRows = fleetNodes.length
        ? fleetNodes.map(n => `<tr><td><b>${esc(n.name)}</b><br><span class="mono">${esc(n.node_id)}</span></td><td>${esc(n.zone)}</td><td class="mono">${Number(n.cpu_pct || 0).toFixed(0)}%</td><td><b>${esc(n.active_tier)}</b></td><td class="mono">${esc(n.model_selected)}</td><td class="mono">${esc(n.flows_seen)} / ${esc(n.attacks_blocked)}</td><td class="mono">${Number(n.sla_compliance_pct ?? 100).toFixed(1)}%</td></tr>`).join("")
        : `<tr><td colspan="7">Fleet telemetry unavailable.</td></tr>`;

    let batchSection = "";
    if (Array.isArray(currentBatchReportData) && currentBatchReportData.length > 0 && currentBatchMeta) {
        const bRows = currentBatchReportData.map(b => `<tr><td><b>${esc(b.cat)}</b></td><td class="mono">${esc(b.count)}</td><td class="mono">${esc(b.pct)}</td><td>${esc(b.sev)}</td></tr>`).join("");
        batchSection = `
            <div class="report-section">
                <h3>5. Latest CSV Forensics Batch Scan (Live Session)</h3>
                <p style="margin-bottom:6px;font-size:0.72rem;color:#3d4a44;">File: <b>${esc(currentBatchMeta.filename)}</b> · Flows: <b>${esc(currentBatchMeta.total_records_processed)}</b> · Model: <b>${esc(currentBatchMeta.model_used)}</b> · Processing time: <b>${(Number(currentBatchMeta.processing_time_s || 0) * 1000).toFixed(1)} ms</b> · Attacks: <b>${Number(currentBatchMeta.attack_percentage || 0).toFixed(1)}%</b></p>
                <div class="report-table-wrap"><table class="report-table">
                    <thead><tr><th>Category</th><th>Count</th><th>Share</th><th>Severity</th></tr></thead>
                    <tbody>${bRows}</tbody>
                </table></div>
            </div>`;
    } else {
        batchSection = `
            <div class="report-section">
                <h3>5. CSV Forensics Batch Scan</h3>
                <p style="font-size:0.72rem;color:#64726b;">No CSV file scanned in this browser session yet. Run <b>Load Real CICIoT2023 Sample (200 Flows)</b> in CSV Forensics to include live batch forensics here.</p>
            </div>`;
    }

    const speedupTxt = (fogRow && cldRow)
        ? `${(Number(cldRow.mean_latency_ms) / Math.max(1e-6, Number(fogRow.mean_latency_ms))).toFixed(2)}× mean speedup · ${(Number(cldRow.energy_j_per_1k_flows) / Math.max(1e-6, Number(fogRow.energy_j_per_1k_flows))).toFixed(1)}× modeled energy savings (Pi4 256 MB sim vs. Cloud WAN)`
        : "See Phase-2 Lab tab for measured benchmark comparisons.";

    return `
        <div class="report-head">
            <div>
                <h1>Fog-IDS Threat &amp; Policy Audit Report</h1>
                <div class="report-meta">Generated: ${esc(now)} · Origin: ${esc(window.location.origin || "local")} · Runtime: ${esc(h.mode || "Fog-IDS")}</div>
                <div class="report-meta">API v${esc(h.version || "2.1.0")} · Models Loaded: ${esc(h.ml_models_loaded ?? h.available_models_count ?? "—")} · Instance: ${esc(h.instance_id || "local")} · UN SDG 9 &amp; 7</div>
            </div>
            <div class="report-meta" style="text-align:right;">
                <b>Raghunatha Reddy G R (R23EA094)</b><br>
                Guide: Dr. Supreeth S<br>
                CECT, REVA University
            </div>
        </div>

        <div class="report-section">
            <h3>1. Live Operational Telemetry &amp; MLOps Drift Snapshot</h3>
            <div class="report-kpi-grid">
                <div class="report-kpi"><span>API Requests</span><b>${esc(m.requests_total ?? 0)}</b></div>
                <div class="report-kpi"><span>Live Predictions</span><b>${esc(m.predictions_total ?? 0)}</b></div>
                <div class="report-kpi"><span>Attacks / ACL Blocks</span><b>${esc(m.attacks_detected_total ?? 0)} / ${esc(m.blocked_by_firewall_total ?? 0)}</b></div>
                <div class="report-kpi"><span>Avg API Latency</span><b>${Number(m.avg_latency_ms || 0).toFixed(2)} ms</b></div>
                <div class="report-kpi"><span>Drift Status / PSI</span><b>${esc(dr.status || "WARMING_UP")} (${Number(dr.psi_drift_score || 0).toFixed(3)})</b></div>
                <div class="report-kpi"><span>Mean Confidence</span><b>${(Number(dr.mean_confidence || 0) * 100).toFixed(1)}%</b></div>
                <div class="report-kpi"><span>p50 / p95 Latency</span><b>${fmtNum(dr.p50_latency_us || 0, 0)} / ${fmtNum(dr.p95_latency_us || 0, 0)} µs</b></div>
                <div class="report-kpi"><span>SIEM Total Alerts</span><b>${esc(totalAlerts)}</b></div>
            </div>
            <p style="font-size:0.71rem;color:#3d4a44;">Drift Assessment: ${esc(dr.reason || "Collecting baseline samples.")}</p>
        </div>

        <div class="report-section">
            <h3>2. Active Enforced Firewall ACL Rules (${rules.length})</h3>
            <div class="report-table-wrap"><table class="report-table">
                <thead><tr><th>Rule ID</th><th>Target CIDR</th><th>Vector</th><th>Severity</th><th>Action</th><th>Origin</th><th>Time</th></tr></thead>
                <tbody>${rulesRows}</tbody>
            </table></div>
        </div>

        <div class="report-section">
            <h3>3. Recent Live SIEM Event Log (showing ${Math.min(25, alerts.length)} of ${totalAlerts})</h3>
            <div class="report-table-wrap"><table class="report-table">
                <thead><tr><th>Timestamp (UTC)</th><th>Node</th><th>Source</th><th>Threat</th><th>Severity</th><th>Conf.</th><th>Model</th><th>Latency</th></tr></thead>
                <tbody>${alertRows}</tbody>
            </table></div>
        </div>

        <div class="report-section">
            <h3>4. Smart City 4-Node Gateway Fleet State (Live)</h3>
            <div class="report-table-wrap"><table class="report-table">
                <thead><tr><th>Gateway Node</th><th>Zone</th><th>CPU</th><th>FR5 Tier</th><th>Active Model</th><th>Seen / Blk</th><th>SLA Pass</th></tr></thead>
                <tbody>${fleetRows}</tbody>
            </table></div>
        </div>

        ${batchSection}

        <div class="report-section">
            <h3>6. Verified FR5 Tier Profile &amp; Phase-2 Summary (Held-Out Benchmark)</h3>
            <div class="report-table-wrap"><table class="report-table">
                <thead><tr><th>Tier</th><th>Model</th><th>CPU Rule</th><th>Macro-F1</th><th>Streaming (N=1)</th><th>Artifact Size</th></tr></thead>
                <tbody>
                    <tr><td><b>FULL</b></td><td>LightGBM (150 trees)</td><td class="mono">&lt; 45%</td><td class="mono">0.8099</td><td class="mono">1.88 ms</td><td class="mono">4.1 MB</td></tr>
                    <tr><td><b>REDUCED</b></td><td>CompactMLP (64, 32)</td><td class="mono">45% – 75%</td><td class="mono">0.6432</td><td class="mono">132.1 µs</td><td class="mono">135.4 KB</td></tr>
                    <tr><td><b>MINIMAL</b></td><td>LogReg (L2)</td><td class="mono">≥ 75%</td><td class="mono">0.5480</td><td class="mono">78.6 µs</td><td class="mono">5.3 KB</td></tr>
                </tbody>
            </table></div>
            <p style="margin-top:6px;font-size:0.71rem;color:#3d4a44;">
                <b>Phase-2 Cloud Comparison:</b> ${esc(speedupTxt)}<br>
                <b>TinyML C99 Export:</b> <code>models/phase2/ciciot_mlp_int8.h</code>${tm ? ` (${Number(tm.file_bytes || 0).toLocaleString()} B · SHA-256 <code>${esc(String(tm.sha256 || "").slice(0, 16))}…</code>)` : ""}
            </p>
            <div class="report-note">
                <b>Scientific Honesty Disclosure:</b> All ML predictions, ACL checks, SIEM logs, drift scores, CSV scans, fleet ticks, and compression artifacts are real executed software. Raspberry Pi 4 wattage/thermal envelope, Cloud WAN RTT (~186 ms), and multi-gateway networking are simulated; Vercel serverless containers expose no host NIC/packet capture.
            </div>
        </div>
    `;
}

async function openAuditReportModal() {
    const modal = document.getElementById("audit-report-modal");
    if (!modal) return;
    modal.classList.add("open");
    document.body.classList.add("printing-audit-report");
    await refreshAuditReportData();
}

function closeAuditReportModal() {
    const modal = document.getElementById("audit-report-modal");
    if (modal) modal.classList.remove("open");
    document.body.classList.remove("printing-audit-report");
}

async function refreshAuditReportData() {
    const statusEl = document.getElementById("audit-modal-status");
    const contentEl = document.getElementById("audit-report-content");
    if (statusEl) statusEl.innerText = "Fetching live single-instance audit snapshot...";
    let bundle = null;
    try {
        const sr = await fetch(`${API_BASE}/api/v1/audit/snapshot?alert_limit=30`);
        if (sr.ok) bundle = await sr.json();
    } catch {}
    if (!bundle) {
        bundle = {};
        const specs = [
            ["health", "/health"],
            ["metrics", "/api/v1/metrics"],
            ["drift", "/api/v1/ops/drift"],
            ["fleet", "/api/v1/fleet/status"],
            ["rules", "/api/v1/firewall/rules"],
            ["alerts", "/api/v1/alerts?limit=30"],
            ["phase2", "/api/v1/phase2/summary"],
        ];
        await Promise.all(specs.map(async ([k, p]) => {
            try {
                const r = await fetch(`${API_BASE}${p}`);
                bundle[k] = r.ok ? await r.json() : null;
            } catch {
                bundle[k] = null;
            }
        }));
    }
    const html = _buildAuditReportInnerHtml(bundle);
    lastAuditReportHtml = html;
    if (contentEl) contentEl.innerHTML = html;
    if (statusEl) statusEl.innerText = `Live snapshot · ${new Date().toISOString().split("T")[1].slice(0, 8)} UTC · instance ${bundle.health?.instance_id || "local"}`;
}

function printAuditReportNow() {
    if (!lastAuditReportHtml) {
        refreshAuditReportData().then(() => setTimeout(() => window.print(), 150));
        return;
    }
    window.print();
}

function downloadAuditReportHtml() {
    const body = lastAuditReportHtml || document.getElementById("audit-report-content")?.innerHTML || "<p>No data loaded yet.</p>";
    const standalone = `<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>Fog-IDS Threat &amp; Policy Audit Report</title><style>
        body{font-family:'Segoe UI',Arial,sans-serif;color:#101815;margin:28px auto;max-width:920px;font-size:12px;line-height:1.45;padding:0 16px}
        .report-head{display:flex;justify-content:space-between;border-bottom:2px solid #0a6c52;padding-bottom:10px;margin-bottom:14px;gap:12px;flex-wrap:wrap}
        h1{font-size:20px;margin:0 0 4px} .report-meta{font-size:11px;color:#526059;font-family:Consolas,monospace}
        .report-section{margin-top:16px;page-break-inside:avoid}
        h3{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#0a6c52;border-bottom:1px solid #d5dcd5;padding-bottom:3px;margin:0 0 8px}
        .report-kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:8px}
        .report-kpi{border:1px solid #d5dcd5;border-radius:6px;padding:7px 9px;background:#f6f8f5}
        .report-kpi span{display:block;font-size:9px;text-transform:uppercase;color:#64726b;font-weight:600}
        .report-kpi b{display:block;font-family:Consolas,monospace;font-size:13px;margin-top:2px}
        .report-table-wrap{width:100%;overflow-x:auto}
        table{width:100%;border-collapse:collapse;font-size:10.5px}
        th,td{border:1px solid #d5dcd5;padding:5px 7px;text-align:left;vertical-align:top}
        th{background:#f2f5f2;font-size:9.5px;text-transform:uppercase}
        .mono{font-family:Consolas,monospace}
        .report-note{margin-top:8px;padding:8px 10px;border:1px solid #e8cfa4;background:#fcf6ec;color:#9f520c;border-radius:6px;font-size:10.5px}
        .no-print{float:right;padding:6px 12px;margin-bottom:12px}
        @media print{.no-print{display:none}}
    </style></head><body><button class="no-print" onclick="window.print()">Print / Save PDF</button>${body}</body></html>`;
    _downloadText(standalone, `fogids_audit_report_${Date.now()}.html`, "text/html");
}

function printSocAuditReport() {
    return openAuditReportModal();
}

// -----------------------------------------------------------------------------
// Tab 5: Batch CSV Forensics (Real Backend Upload)
// -----------------------------------------------------------------------------
let currentBatchReportData = null;
let currentBatchMeta = null;

function handleCsvDragOver(e) {
    e.preventDefault();
    const dz = document.getElementById("csv-drop-zone");
    if (dz) { dz.style.borderColor = "#0a6c52"; dz.style.background = "#eaf4f0"; }
}

function handleCsvDragLeave(e) {
    e.preventDefault();
    const dz = document.getElementById("csv-drop-zone");
    if (dz) { dz.style.borderColor = ""; dz.style.background = ""; }
}

async function handleCsvDrop(e) {
    e.preventDefault();
    handleCsvDragLeave(e);
    const files = e.dataTransfer?.files;
    if (files && files.length > 0) await handleFileSelected(files);
}

async function handleFileSelected(files) {
    if (!files || files.length === 0) return;
    const f = files[0];
    const statusEl = document.getElementById("batch-file-status");
    if (!f.name.toLowerCase().endsWith(".csv")) {
        statusEl.innerText = "Error: Please select a .csv file.";
        return;
    }
    if (f.size > 5 * 1024 * 1024) {
        statusEl.innerText = "Error: File exceeds 5 MB upload limit.";
        return;
    }
    await uploadCsvToApi(f);
}

async function generateDemoDataset() {
    const statusEl = document.getElementById("batch-file-status");
    statusEl.innerText = "Fetching 200-flow CICIoT2023 capture...";
    try {
        const res = await fetch(`${API_BASE}/api/v1/sample-csv`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const blob = await res.blob();
        await uploadCsvToApi(new File([blob], "cic_iot2023_sample_200.csv", { type: "text/csv" }));
    } catch (e) {
        statusEl.innerText = `Error fetching sample CSV: ${e.message}`;
    }
}

async function uploadCsvToApi(file) {
    const statusEl = document.getElementById("batch-file-status");
    const model = document.getElementById("batch-model-select")?.value || "CompactMLP";
    statusEl.innerText = `Scanning ${file.name} via ${model}...`;
    const fd = new FormData();
    fd.append("file", file);
    try {
        const res = await fetch(`${API_BASE}/api/v1/analyze/file?model_name=${encodeURIComponent(model)}&task=8class&max_rows=1000`, {
            method: "POST",
            body: fd
        });
        const rawText = await res.text();
        let data = {};
        try {
            data = rawText ? JSON.parse(rawText) : {};
        } catch {
            data = { detail: `HTTP ${res.status} ${res.statusText || "Unexpected response"}` };
        }
        if (!res.ok) {
            statusEl.innerText = `Error: ${data.detail || res.statusText || res.status}`;
            return;
        }
        statusEl.innerText = `Done: ${data.filename} · ${data.total_records_processed} flows · ${data.model_used}`;
        renderBatchResults(data);
    } catch (e) {
        statusEl.innerText = `Upload failed: ${e.message}`;
    }
}

function renderBatchResults(data) {
    document.getElementById("batch-results-section").style.display = "block";
    const total = Number(data.total_records_processed || 0);
    const secs = Number(data.processing_time_s || 0);
    const tput = Number(data.throughput_flows_per_sec || 0);
    const atkPct = Number(data.attack_percentage || 0);
    const atkCount = Math.round((atkPct / 100.0) * total);

    document.getElementById("batch-total-flows").innerText = total;
    document.getElementById("batch-time").innerText = `${(secs * 1000).toFixed(1)} ms`;
    document.getElementById("batch-throughput").innerText = `${tput.toFixed(0)} /s`;
    document.getElementById("batch-attacks").innerText = `${atkCount} (${atkPct.toFixed(1)}%)`;

    const dist = data.threat_distribution || {};
    const breakdown = Object.keys(dist).map(cat => ({
        cat,
        count: dist[cat].count,
        pct: `${Number(dist[cat].share_pct).toFixed(2)}%`,
        sev: dist[cat].severity
    }));
    currentBatchReportData = breakdown;
    currentBatchMeta = data;

    document.getElementById("batch-table-body").innerHTML = breakdown.map(b => `
        <tr>
            <td><b>${esc(b.cat)}</b></td>
            <td class="num">${b.count}</td>
            <td class="num">${esc(b.pct)}</td>
            <td><span class="status-tag ${sevTagClass(b.sev)}">${esc(b.sev)}</span></td>
        </tr>
    `).join("");

    const ctx = document.getElementById("batchDonutChart")?.getContext("2d");
    if (ctx) {
        if (batchDonutChart) batchDonutChart.destroy();
        batchDonutChart = new Chart(ctx, {
            type: "doughnut",
            data: {
                labels: breakdown.map(b => b.cat),
                datasets: [{
                    data: breakdown.map(b => b.count),
                    backgroundColor: breakdown.map((b, i) => CATEGORY_COLORS[b.cat] || CHART_PALETTE[i % CHART_PALETTE.length]),
                    borderWidth: 2,
                    borderColor: "#ffffff"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                cutout: "62%",
                plugins: {
                    legend: { position: window.innerWidth < 600 ? "bottom" : "right", labels: { color: "#101815", font: { family: "IBM Plex Mono", size: 10 } } },
                    tooltip: { backgroundColor: "#101815", titleFont: { family: "IBM Plex Mono" }, bodyFont: { family: "IBM Plex Mono" } }
                }
            }
        });
    }
}

function exportBatchReportJson() {
    if (!currentBatchReportData) {
        const statusEl = document.getElementById("batch-file-status");
        if (statusEl) statusEl.innerText = "Scan a CSV file first before exporting JSON.";
        return;
    }
    _downloadText(JSON.stringify({
        timestamp: new Date().toISOString(),
        dataset: currentBatchMeta?.filename || "capture.csv",
        model_used: currentBatchMeta?.model_used || "CompactMLP",
        total_flows_analyzed: currentBatchMeta?.total_records_processed || 0,
        processing_time_s: currentBatchMeta?.processing_time_s || 0,
        attack_percentage: currentBatchMeta?.attack_percentage || 0,
        benign_percentage: currentBatchMeta?.benign_percentage || 0,
        threat_breakdown: currentBatchReportData
    }, null, 2), `fogids_batch_${Date.now()}.json`, "application/json");
}

// -----------------------------------------------------------------------------
// Tab 6: Phase-2 Measured Data Tables
// -----------------------------------------------------------------------------
async function loadPhase2Summary() {
    const tbody = document.querySelector("#phase2-dynamic-table tbody");
    try {
        const res = await fetch(`${API_BASE}/api/v1/phase2/summary`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        phase2Cache = await res.json();
        const tm = phase2Cache.tinyml_export;
        const tmEl = document.getElementById("phase2-tinyml-banner");
        if (tmEl && tm) {
            const dims = Array.isArray(tm.layer_dims) ? tm.layer_dims.join("→") : "—";
            const sha = String(tm.sha256 || "").slice(0, 16);
            tmEl.style.display = "block";
            tmEl.innerHTML = `<strong>C99 TinyML Export Ready:</strong> <code>models/phase2/ciciot_mlp_int8.h</code> · topology <code>${esc(dims)}</code> · ${Number(tm.file_bytes || 0).toLocaleString()} bytes · SHA-256 <code>${esc(sha)}…</code>`;
        }
        showPhase2Table("hardware_simulation");
        syncPhase2ModelOptions();
        await runPhase2CloudCompare();
    } catch (e) {
        if (tbody) tbody.innerHTML = `<tr><td>Could not load Phase-2 summary: ${esc(e.message)}</td></tr>`;
    }
}

function syncPhase2ModelOptions() {
    const profSel = document.getElementById("p2-sim-profile");
    const modSel = document.getElementById("p2-sim-model");
    if (!profSel || !modSel || !phase2Cache) return;
    const rows = phase2Cache.tables?.hardware_simulation || [];
    const profile = profSel.value;
    const modes = Array.from(new Set(rows.filter(r => r.profile === profile).map(r => r.model_mode)));
    const prev = modSel.value;
    modSel.innerHTML = modes.map(m => `<option value="${esc(m)}">${esc(m)}</option>`).join("");
    if (modes.includes(prev)) modSel.value = prev;
    else if (modes.includes("CompactMLP-INT8")) modSel.value = "CompactMLP-INT8";
}

async function runPhase2CloudCompare() {
    const profile = document.getElementById("p2-sim-profile")?.value || "Fog-Pi4-Sim-256MB";
    const mode = document.getElementById("p2-sim-model")?.value || "CompactMLP-INT8";
    const simNote = document.getElementById("p2-sim-note");
    const spdEl = document.getElementById("p2-sim-speedup");
    if (spdEl) spdEl.innerText = "…";
    if (simNote) simNote.innerText = `Loading ${profile} (${mode}) vs. Cloud WAN...`;
    try {
        const res = await fetch(`${API_BASE}/api/v1/phase2/simulate-cloud-vs-fog`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ profile_name: profile, model_mode: mode })
        });
        const d = await res.json();
        if (!res.ok) {
            if (spdEl) spdEl.innerText = "Err";
            if (simNote) simNote.innerText = `Simulator error: ${d.detail || res.status}`;
            return;
        }
        const fog = d.fog || {};
        const cld = d.cloud_baseline || {};
        const fogLat = Number(fog.mean_latency_ms ?? fog.latency_p50_ms ?? 0);
        const cldLat = Number(cld.mean_latency_ms ?? cld.latency_p50_ms ?? 0);
        const fogRam = Number(fog.rss_peak_mb ?? 0);
        const ramBud = Number(fog.ram_budget_mb ?? 0);
        if (spdEl) spdEl.innerText = `${Number(d.speedup_vs_cloud || 0).toFixed(2)}×`;
        document.getElementById("p2-sim-p50").innerText = `p50: ${Number(d.p50_speedup_vs_cloud || 0).toFixed(2)}×`;
        document.getElementById("p2-sim-energy").innerText = `${Number(d.energy_reduction_vs_cloud || 0).toFixed(1)}×`;
        document.getElementById("p2-sim-foglat").innerText = `${fogLat.toFixed(2)} ms`;
        document.getElementById("p2-sim-cldlat").innerText = `Cloud: ${cldLat.toFixed(1)} ms`;
        document.getElementById("p2-sim-ram").innerText = `${fogRam.toFixed(0)} MB`;
        document.getElementById("p2-sim-sla").innerText = `SLA miss: ${Number(fog.sla_miss_pct ?? 0).toFixed(1)}% · ${ramBud}MB`;
        if (simNote) {
            const probe = d.live_probe;
            simNote.innerHTML = probe
                ? `<b>Measured 256 MB Benchmark</b> (${esc(d.execution_mode)}) + <b>Live Probe:</b> ${esc(probe.model_used)} predicted <b>${esc(probe.prediction)}</b> in <code>${fmtNum(probe.latency_us, 0)} µs</code> on instance <code>${esc(probe.instance_id || "local")}</code>.`
                : `Mode: <code>${esc(d.execution_mode || "measured_phase2_benchmark")}</code> (Pi 4 wattage &amp; WAN RTT modeled).`;
        }

        const ctx = document.getElementById("phase2CompareChart")?.getContext("2d");
        if (ctx) {
            if (phase2CompareChart) phase2CompareChart.destroy();
            phase2CompareChart = new Chart(ctx, {
                type: "bar",
                data: {
                    labels: ["Mean Latency (ms)", "Energy / 1k Flows (J)"],
                    datasets: [
                        { label: `${profile} (${mode})`, data: [fogLat, Number(fog.energy_j_per_1k_flows || 0)], backgroundColor: "#0a6c52", borderRadius: 2 },
                        { label: "Cloud-Baseline-WAN", data: [cldLat, Number(cld.energy_j_per_1k_flows || 0)], backgroundColor: "#9ca3af", borderRadius: 2 }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    animation: false,
                    scales: {
                        x: { grid: { display: false }, ticks: { color: "#101815", font: { family: "Manrope", size: 10 } } },
                        y: {
                            type: "logarithmic",
                            afterFit(axis) { axis.width = Math.max(axis.width, 50); },
                            grid: { color: "#e5e7eb" },
                            ticks: { color: "#606772", font: { family: "IBM Plex Mono", size: 10 } }
                        }
                    },
                    plugins: {
                        legend: { position: "bottom", labels: { color: "#101815", font: { family: "Manrope", size: 10 }, boxWidth: 12 } }
                    }
                }
            });
        }
    } catch {
        document.getElementById("p2-sim-speedup").innerText = "Err";
    }
}

async function runPhase2PolicyTest() {
    const presetKey = document.getElementById("p2-pol-preset")?.value || "BenignTraffic";
    const profile = document.getElementById("p2-pol-profile")?.value || "balanced_default";
    const preset = ATTACK_PRESETS[presetKey] || ATTACK_PRESETS["BenignTraffic"];
    const noteEl = document.getElementById("p2-pol-note");
    try {
        const res = await fetch(`${API_BASE}/api/v1/phase2/predict-policy`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ features: preset.features, policy_profile: profile, model_name: "LightGBM", task: "8class" })
        });
        const d = await res.json();
        if (!res.ok) {
            if (noteEl) noteEl.innerText = `Policy API error: ${d.detail || res.status}`;
            return;
        }
        const decEl = document.getElementById("p2-pol-decision");
        decEl.innerText = d.prediction;
        decEl.className = `kpi-val ${d.prediction === "Benign" ? "text-green" : "text-red"}`;
        document.getElementById("p2-pol-model").innerText = `${d.model_used} · ${profile}`;
        document.getElementById("p2-pol-tau").innerText = Number(d.attack_threshold_tau).toFixed(2);
        document.getElementById("p2-pol-prob").innerText = `${(Number(d.attack_probability ?? 0) * 100).toFixed(1)}%`;
        document.getElementById("p2-pol-lat").innerText = `${fmtNum(d.latency_us, 0)} µs`;
        if (noteEl) {
            const gated = Number(d.attack_probability ?? 0) >= Number(d.attack_threshold_tau) ? "EXCEEDS" : "BELOW";
            noteEl.innerText = `Flow ${presetKey}: attack probability ${(Number(d.attack_probability ?? 0) * 100).toFixed(2)}% ${gated} threshold τ=${Number(d.attack_threshold_tau).toFixed(2)} → classified as ${d.prediction}.`;
        }
    } catch (e) {
        if (noteEl) noteEl.innerText = `Policy evaluation failed: ${e.message}`;
    }
}

function showPhase2Table(key, btnEl) {
    if (btnEl) {
        document.querySelectorAll(".sub-tab-btn").forEach(b => b.classList.remove("active"));
        btnEl.classList.add("active");
    }
    const table = document.getElementById("phase2-dynamic-table");
    if (!table || !phase2Cache) return;
    const rows = phase2Cache.tables?.[key] || [];
    const thead = table.querySelector("thead");
    const tbody = table.querySelector("tbody");
    if (!rows.length) {
        thead.innerHTML = "";
        tbody.innerHTML = `<tr><td style="color: var(--ink-muted);">No rows available for ${esc(key)}.</td></tr>`;
        return;
    }
    const FIXED4_COLS = new Set([
        "accuracy", "macro_f1", "fpr", "rare_recall", "key_attack_mean_recall", "ddos_mirai_recall",
        "val_macro_f1", "val_fpr", "test_accuracy", "test_macro_f1", "test_fpr", "test_attack_recall", "test_rare_recall",
        "importance", "hybrid_score", "rf_importance", "mutual_info", "score",
        "acc_undefended", "macro_f1_undefended", "attack_evasion_rate",
        "acc_defended", "macro_f1_defended", "evasion_after_defense",
        "acc_mean", "acc_std", "acc_ci95_half", "macro_f1_mean", "macro_f1_std", "macro_f1_ci95_half",
        "noise_sigma"
    ]);
    const FIXED5_COLS = new Set(["f1_per_cost_unit"]);
    const SCI_COLS = new Set(["secagg_max_err", "delta"]);
    const FIXED2_COLS = new Set(["attack_threshold", "alpha_cost_weight", "epsilon", "rss_mb", "rss_drift_mb"]);
    const NA_ZERO_COLS = new Set(["batch_us", "model_kb"]);
    const cols = Object.keys(rows[0]).slice(0, 12);
    thead.innerHTML = `<tr>${cols.map(c => `<th>${esc(c.replace(/_/g, " "))}</th>`).join("")}</tr>`;
    tbody.innerHTML = rows.map(r => `<tr>${cols.map(c => {
        const v = r[c];
        if (typeof v === "number") {
            if (NA_ZERO_COLS.has(c) && v === 0) return `<td class="num" style="color: var(--ink-muted);">—</td>`;
            if (SCI_COLS.has(c)) return `<td class="num">${v === 0 ? "0" : v.toExponential(2)}</td>`;
            if (FIXED5_COLS.has(c)) return `<td class="num">${v.toFixed(5)}</td>`;
            if (FIXED2_COLS.has(c)) return `<td class="num">${v.toFixed(2)}</td>`;
            if (FIXED4_COLS.has(c)) return `<td class="num">${v.toFixed(4)}</td>`;
            return `<td class="num">${Number.isInteger(v) ? v : v.toFixed(4).replace(/\.?0+$/, "")}</td>`;
        }
        return `<td>${esc(v)}</td>`;
    }).join("")}</tr>`).join("");
}

// -----------------------------------------------------------------------------
// Tab 7: API Console
// -----------------------------------------------------------------------------
const ENDPOINT_PAYLOADS = {
    "/health": "",
    "/api/v1/metrics": "",
    "/api/v1/metrics/prometheus": "",
    "/api/v1/ops/drift": "",
    "/api/v1/fleet/status": "",
    "/api/v1/fleet/tick": () => JSON.stringify({ scenario: "mixed" }, null, 2),
    "/api/v1/benchmark/stress": () => JSON.stringify({ model_name: "CompactMLP", flows: 40 }, null, 2),
    "/api/v1/system/live": "",
    "/api/v1/system/live-flows": "",
    "/api/v1/firewall/rules": "",
    "/api/v1/sample-flows?limit=5": "",
    "/api/v1/models": "",
    "/api/v1/presets": "",
    "/api/v1/alerts": "",
    "/api/v1/phase2/summary": "",
    "/api/v1/predict": () => JSON.stringify({
        features: ATTACK_PRESETS["DDoS-SYN_Flood"].features,
        model_name: "LightGBM",
        task: "8class",
        include_explanation: true
    }, null, 2),
    "/api/v1/predict/adaptive": () => JSON.stringify({
        features: ATTACK_PRESETS["Mirai-greip_flood"].features,
        task: "8class",
        cpu_pct: 62.0
    }, null, 2),
    "/api/v1/fr5/sweep": () => JSON.stringify({
        cpu_sequence: [20, 60, 90, 72, 35],
        task: "8class"
    }, null, 2),
    "/api/v1/predict/batch": () => JSON.stringify({
        flows: [ATTACK_PRESETS["DDoS-SYN_Flood"].features, ATTACK_PRESETS["BenignTraffic"].features],
        model_name: "CompactMLP",
        task: "8class"
    }, null, 2),
    "/api/v1/phase2/predict-policy": () => JSON.stringify({
        features: ATTACK_PRESETS["SqlInjection"].features,
        policy_profile: "zero_miss_edge",
        model_name: "LightGBM",
        task: "8class"
    }, null, 2),
    "/api/v1/phase2/simulate-cloud-vs-fog": () => JSON.stringify({
        profile_name: "Fog-Pi4-Sim-256MB",
        model_mode: "CompactMLP-INT8"
    }, null, 2)
};

function updateApiConsolePayload(endpoint) {
    const ta = document.getElementById("api-test-payload");
    const entry = ENDPOINT_PAYLOADS[endpoint];
    if (ta) ta.value = typeof entry === "function" ? entry() : (entry || "");
}

async function sendConsoleApiRequest() {
    const endpoint = document.getElementById("api-test-endpoint")?.value || "/health";
    const payloadText = document.getElementById("api-test-payload")?.value || "";
    const viewer = document.getElementById("api-response-viewer");
    const statusEl = document.getElementById("api-response-status");
    const timeEl = document.getElementById("api-response-time");

    statusEl.innerText = "Sending…";
    statusEl.className = "status-tag tag-blue";
    const t0 = performance.now();
    try {
        const isPost = endpoint.includes("predict") || endpoint.includes("simulate-cloud-vs-fog") || endpoint.includes("/fleet/tick") || endpoint.includes("/benchmark/stress") || endpoint.includes("/fr5/sweep");
        const opts = isPost
            ? { method: "POST", headers: { "Content-Type": "application/json" }, body: payloadText }
            : { method: "GET" };
        const res = await fetch(`${API_BASE}${endpoint}`, opts);
        const ctype = (res.headers.get("Content-Type") || "").toLowerCase();
        const rawText = await res.text();
        const elapsed = (performance.now() - t0).toFixed(1);

        statusEl.innerText = `${res.status} ${res.statusText || (res.ok ? "OK" : "Error")}`;
        statusEl.className = res.ok ? "status-tag tag-green" : "status-tag tag-orange";
        timeEl.innerText = `${elapsed} ms`;
        timeEl.className = "status-tag tag-neutral";
        if (ctype.includes("text/plain")) {
            viewer.innerText = rawText;
        } else {
            try {
                viewer.innerText = JSON.stringify(rawText ? JSON.parse(rawText) : {}, null, 2);
            } catch {
                viewer.innerText = rawText;
            }
        }
    } catch (e) {
        statusEl.innerText = "Error";
        statusEl.className = "status-tag tag-red";
        timeEl.innerText = `${(performance.now() - t0).toFixed(1)} ms`;
        viewer.innerText = JSON.stringify({ error: e.message }, null, 2);
    }
}

// -----------------------------------------------------------------------------
// Tab 0: End-to-End Working Flow Runner & Tab 8 Interactive Architecture Map
// -----------------------------------------------------------------------------
function _setFlowStep(num, state, val, meta) {
    const card = document.getElementById(`flow-step-${num}`);
    const valEl = document.getElementById(`flow-s${num}-val`);
    const metaEl = document.getElementById(`flow-s${num}-meta`);
    if (card) {
        card.classList.remove("step-active", "step-done");
        if (state === "active") card.classList.add("step-active");
        if (state === "done") card.classList.add("step-done");
    }
    if (valEl && val !== undefined) valEl.innerText = val;
    if (metaEl && meta !== undefined) metaEl.innerText = meta;
}

function _pause(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function selectArchNode(nodeKey) {
    const info = ARCH_NODE_INFO[nodeKey];
    const box = document.getElementById("arch-node-inspector");
    if (!info || !box) return;
    box.style.background = "#eaf4f0";
    box.style.borderColor = "#b3cdef";
    box.style.color = "#18181b";
    box.innerHTML = `<b>${esc(info.title)}</b> · <code>${esc(info.module)}</code> <span class="status-tag tag-blue" style="margin-left:6px;">${esc(info.runtime)}</span><div style="margin-top:4px;font-size:0.75rem;color:#3f4652;">${esc(info.detail)}</div>`;
}

function highlightArchitecturePath(tier, details) {
    const tierKey = String(tier || "FULL").toUpperCase();
    const allWires = [
        "wire-iot-fr5", "wire-fr5-full", "wire-fr5-reduced", "wire-fr5-minimal",
        "wire-full-p2", "wire-reduced-p2", "wire-minimal-p2", "wire-p2-ops"
    ];
    allWires.forEach(id => {
        const el = document.getElementById(id);
        if (!el) return;
        el.classList.remove("arch-wire-active");
        el.setAttribute("stroke", "#94a3b8");
        el.setAttribute("stroke-width", "2");
        el.setAttribute("marker-end", "url(#arr-slate)");
    });
    const tierColors = { FULL: "#117049", REDUCED: "#1d5a96", MINIMAL: "#9f520c" };
    const color = tierColors[tierKey] || "#0a6c52";
    const activeWires = ["wire-iot-fr5", "wire-p2-ops"];
    if (tierKey === "FULL") activeWires.push("wire-fr5-full", "wire-full-p2");
    else if (tierKey === "REDUCED") activeWires.push("wire-fr5-reduced", "wire-reduced-p2");
    else activeWires.push("wire-fr5-minimal", "wire-minimal-p2");

    activeWires.forEach(id => {
        const el = document.getElementById(id);
        if (!el) return;
        el.classList.add("arch-wire-active");
        el.setAttribute("stroke", color);
        el.setAttribute("stroke-width", "2.2");
        el.setAttribute("marker-end", "url(#arr-active)");
    });

    ["node-tier-full", "node-tier-reduced", "node-tier-minimal"].forEach(id => {
        const rect = document.querySelector(`#${id} rect.node-box`);
        if (!rect) return;
        rect.setAttribute("fill", "#ffffff");
        rect.setAttribute("stroke-width", "1.2");
    });
    const activeNodeId = tierKey === "FULL" ? "node-tier-full" : (tierKey === "REDUCED" ? "node-tier-reduced" : "node-tier-minimal");
    const activeRect = document.querySelector(`#${activeNodeId} rect.node-box`);
    if (activeRect) {
        activeRect.setAttribute("fill", tierKey === "FULL" ? "#f6fbf7" : (tierKey === "REDUCED" ? "#eaf4f0" : "#fdfaf3"));
        activeRect.setAttribute("stroke-width", "1.8");
    }

    const stEl = document.getElementById("svg-fr5-status");
    if (stEl) {
        const shortDetail = details ? ` (${String(details).slice(0, 10)})` : "";
        stEl.textContent = `Active: ${tierKey}${shortDetail}`;
    }
}

let flowRunning = false;
async function runEndToEndPipelineFlow() {
    if (flowRunning) return;
    flowRunning = true;
    const btn = document.getElementById("run-flow-btn");
    const statusEl = document.getElementById("flow-run-status");
    const traceEl = document.getElementById("flow-trace-output");
    const scenario = document.getElementById("flow-scenario-select")?.value || "28";

    if (btn) btn.disabled = true;
    if (statusEl) { statusEl.innerText = "Running..."; statusEl.className = "status-tag tag-blue"; }
    for (let i = 1; i <= 6; i++) _setFlowStep(i, "", "Waiting...", "Queued");

    try {
        // Stage 1: Real Flow Selection
        _setFlowStep(1, "active", "Selecting...", "Loading 46-D vector");
        let flowLabel = "DDoS-SYN_Flood";
        let targetCpu = 28;
        let policyProfile = "balanced_default";
        let features = null;
        let groundTruth = "";

        if (scenario === "real") {
            if (!realSampleFlows.length) await loadRealSampleFlows();
            if (realSampleFlows.length) {
                const rf = realSampleFlows[sampleFlowCursor % realSampleFlows.length];
                sampleFlowCursor += 1;
                flowLabel = `CICIoT #${rf.index}`;
                groundTruth = rf.ground_truth_8 || "";
                features = rf.features;
                targetCpu = 28;
                policyProfile = "balanced_default";
            }
        } else {
            targetCpu = parseInt(scenario, 10);
            const map = {
                28: { key: "DDoS-SYN_Flood", pol: "balanced_default" },
                58: { key: "SqlInjection", pol: "zero_miss_edge" },
                88: { key: "Mirai-greip_flood", pol: "zero_miss_edge" },
                72: { key: "BenignTraffic", pol: "low_fpr_soc" }
            };
            const pick = map[targetCpu] || map[28];
            flowLabel = pick.key;
            policyProfile = pick.pol;
            const p = ATTACK_PRESETS[pick.key] || ATTACK_PRESETS["DDoS-SYN_Flood"];
            features = p.features;
            groundTruth = p.category || "";
        }
        _setFlowStep(1, "done", flowLabel, `46 features${groundTruth ? ` · GT: ${groundTruth}` : ""}`);
        await _pause(140);

        // Stage 2 + 3 + 4: FR5 Adaptive Prediction + Local XAI (deterministic prev_tier across stateless instances)
        let holdPrimed = false;
        let prevTierForReq = "FULL";
        if (targetCpu === 72) {
            _setFlowStep(2, "active", "Priming 88%", "Entering MINIMAL tier");
            prevTierForReq = "MINIMAL";
            holdPrimed = true;
        }
        _setFlowStep(2, "active", `CPU ${targetCpu}%`, holdPrimed ? "Verifying deadband hold" : "Evaluating FR5 rules");
        const predRes = await fetch(`${API_BASE}/api/v1/predict/adaptive`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ features, task: "8class", cpu_pct: targetCpu, prev_tier: prevTierForReq, force_step: true, include_explanation: true })
        });
        if (!predRes.ok) throw new Error(`predict/adaptive HTTP ${predRes.status}`);
        const pred = await predRes.json();

        const tier = pred.active_tier || "FULL";
        lastObservedTier = tier;
        const model = pred.model_selected || "LightGBM";
        const tierLabelText = holdPrimed && tier === "MINIMAL" ? "MINIMAL (HOLD)" : `${tier} (${targetCpu}%)`;
        _setFlowStep(2, "done", tierLabelText, holdPrimed ? `Primed 88%→72% · ${model}` : `Selected ${model}`);
        const sb = document.getElementById("sidebar-tier-label");
        if (sb) sb.innerText = `${tier} (${model})`;
        await _pause(140);

        _setFlowStep(3, "active", "Classifying...", model);
        const confPct = (Number(pred.confidence || 0) * 100).toFixed(2);
        const latUs = Number(pred.latency_us || 0);
        _setFlowStep(3, "done", `${pred.category} (${confPct}%)`, `${fmtNum(latUs, 0)} µs · ${pred.threat_severity}`);
        await _pause(140);

        _setFlowStep(4, "active", "Explaining...", "Local attribution");
        let topAttr = null;
        if (Array.isArray(pred.feature_attributions) && pred.feature_attributions.length) {
            topAttr = pred.feature_attributions[0];
        } else {
            const xaiRes = await fetch(`${API_BASE}/api/v1/predict`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ features, model_name: model, task: "8class", include_explanation: true })
            });
            if (xaiRes.ok) {
                const xd = await xaiRes.json();
                topAttr = (xd.feature_attributions || [])[0] || null;
            }
        }
        if (topAttr) {
            const imp = Number(topAttr.impact ?? topAttr.impact_score ?? 0);
            _setFlowStep(4, "done", `${topAttr.feature}`, `${imp >= 0 ? "+" : ""}${imp.toFixed(3)} · ${topAttr.direction || "Attribution"}`);
        } else {
            _setFlowStep(4, "done", "Computed", "See Flow Inspector");
        }
        await _pause(140);

        // Stage 5: Phase-2 SOC Threshold Policy
        _setFlowStep(5, "active", policyProfile, "Checking τ cutoff");
        const polRes = await fetch(`${API_BASE}/api/v1/phase2/predict-policy`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ features, policy_profile: policyProfile, model_name: "LightGBM", task: "8class" })
        });
        if (!polRes.ok) throw new Error(`predict-policy HTTP ${polRes.status}`);
        const pol = await polRes.json();
        _setFlowStep(
            5,
            "done",
            `${pol.prediction} (τ=${Number(pol.attack_threshold_tau).toFixed(2)})`,
            `P(atk)=${(Number(pol.attack_probability || 0) * 100).toFixed(1)}% · ${policyProfile.replace("_default", "").replace("_edge", "").replace("_soc", "")}`
        );
        await _pause(140);

        // Stage 6: Fog vs Cloud Simulation + SIEM Alert Count
        _setFlowStep(6, "active", "Comparing...", "256 MB Sim + SIEM");
        const [simRes, alertRes] = await Promise.all([
            fetch(`${API_BASE}/api/v1/phase2/simulate-cloud-vs-fog`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ profile_name: "Fog-Pi4-Sim-256MB", model_mode: "CompactMLP-INT8" })
            }),
            fetch(`${API_BASE}/api/v1/alerts?limit=5`)
        ]);
        const sim = simRes.ok ? await simRes.json() : {};
        const al = alertRes.ok ? await alertRes.json() : {};
        const speedup = Number(sim.speedup_vs_cloud || 0);
        const energyX = Number(sim.energy_reduction_vs_cloud || 0);
        const totalSiem = al.total_count ?? al.count ?? 0;
        _setFlowStep(
            6,
            "done",
            `${speedup.toFixed(2)}× faster`,
            `${energyX.toFixed(1)}× energy · ${totalSiem} SIEM`
        );

        highlightArchitecturePath(tier, `${targetCpu}% CPU`);
        if (pred.threat_severity !== "Normal") {
            totalThreatsBlocked += 1;
            const kpiEl = document.getElementById("kpi-blocked-total");
            if (kpiEl) kpiEl.innerText = totalThreatsBlocked;
        }
        refreshSystemTelemetry();

        if (traceEl) {
            traceEl.innerText = JSON.stringify({
                scenario: flowLabel,
                ground_truth_8: groundTruth || null,
                stage2_fr5: { cpu_pct: targetCpu, active_tier: tier, model_selected: model },
                stage3_prediction: { category: pred.category, severity: pred.threat_severity, confidence: pred.confidence, latency_us: latUs },
                stage4_top_xai: topAttr,
                stage5_phase2_policy: { profile: policyProfile, tau: pol.attack_threshold_tau, attack_probability: pol.attack_probability, decision: pol.prediction },
                stage6_fog_vs_cloud: { profile: "Fog-Pi4-Sim-256MB", speedup_vs_cloud: speedup, energy_reduction_vs_cloud: energyX, siem_alerts_logged: totalSiem }
            }, null, 2);
        }
        if (statusEl) { statusEl.innerText = `Complete · ${tier}`; statusEl.className = "status-tag tag-green"; }
    } catch (err) {
        if (statusEl) { statusEl.innerText = "Error"; statusEl.className = "status-tag tag-red"; }
        if (traceEl) traceEl.innerText = JSON.stringify({ error: err.message }, null, 2);
    } finally {
        flowRunning = false;
        if (btn) btn.disabled = false;
    }
}

let archTraceCursor = 0;
async function traceLiveArchFlow() {
    const btn = document.getElementById("arch-trace-btn");
    const box = document.getElementById("arch-node-inspector");
    if (btn) btn.disabled = true;
    try {
        const seq = [
            { cpu: 28, prev: "FULL", key: "DDoS-SYN_Flood", label: "28% CPU" },
            { cpu: 58, prev: "FULL", key: "SqlInjection", label: "58% CPU" },
            { cpu: 88, prev: "REDUCED", key: "Mirai-greip_flood", label: "88% CPU" },
            { cpu: 72, prev: "MINIMAL", key: "BenignTraffic", label: "72% HOLD" }
        ];
        const step = seq[archTraceCursor % seq.length];
        archTraceCursor += 1;
        const preset = ATTACK_PRESETS[step.key] || ATTACK_PRESETS["DDoS-SYN_Flood"];
        const res = await fetch(`${API_BASE}/api/v1/predict/adaptive`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ features: preset.features, task: "8class", cpu_pct: step.cpu, prev_tier: step.prev, force_step: true })
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const d = await res.json();
        lastObservedTier = d.active_tier || lastObservedTier;
        highlightArchitecturePath(d.active_tier, step.label);
        if (box) {
            box.style.background = "#f6fbf7";
            box.style.borderColor = "#c6dfc9";
            box.style.color = "#18181b";
            const holdTxt = step.cpu === 72 && d.active_tier === "MINIMAL" ? " [HOLD — prevented flapping]" : "";
            box.innerHTML = `<b>Live Trace Executed (${step.cpu}% CPU):</b> Routed <code>${esc(step.key)}</code> through <b>${esc(d.active_tier)}${holdTxt}</b> (<code>${esc(d.model_selected)}</code>) → predicted <b>${esc(d.category)}</b> (${(Number(d.confidence || 0) * 100).toFixed(2)}% confidence, <code>${fmtNum(d.latency_us, 0)} µs</code>). Press again to cycle FULL → REDUCED → MINIMAL → HOLD.`;
        }
    } catch (e) {
        if (box) box.innerText = `Trace error: ${e.message}`;
    } finally {
        if (btn) btn.disabled = false;
    }
}

// -----------------------------------------------------------------------------
// Tab 0B: Smart City 4-Node Fleet, MLOps Drift & Live Stress Benchmark
// -----------------------------------------------------------------------------
let fleetAutoTimer = null;

function _renderFleetSnapshot(d) {
    if (!d || !Array.isArray(d.nodes)) return;
    const tot = d.totals || {};
    const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.innerText = v; };
    setTxt("fleet-kpi-nodes", tot.nodes_online ?? d.nodes.length);
    setTxt("fleet-kpi-flows", tot.flows_seen ?? 0);
    setTxt("fleet-kpi-blocked", tot.attacks_blocked ?? 0);
    setTxt("fleet-kpi-sla", `${Number(tot.sla_compliance_pct ?? 100).toFixed(1)}%`);
    const fleetBlkNow = Number(tot.attacks_blocked ?? 0);
    if (fleetBlkNow > lastFleetBlocked) {
        totalThreatsBlocked += (fleetBlkNow - lastFleetBlocked);
        const topBlk = document.getElementById("kpi-blocked-total");
        if (topBlk) topBlk.innerText = totalThreatsBlocked;
    }
    lastFleetBlocked = fleetBlkNow;

    const FLEET_NODE_IMAGES = {
        "gw-traffic-01": { src: "/assets/images/smart_city_traffic.jpg", alt: "Smart city traffic camera intersection" },
        "gw-scada-02": { src: "/assets/images/smart_grid_scada.jpg", alt: "Municipal water and power SCADA control facility" },
        "gw-v2x-03": { src: "/assets/images/transit_v2x_corridor.jpg", alt: "Urban transit expressway V2X gantry" },
        "gw-mesh-04": { src: "/assets/images/smart_street_mesh.jpg", alt: "Municipal streetlight IoT mesh boulevard" }
    };

    const grid = document.getElementById("fleet-nodes-grid");
    if (!grid) return;
    grid.innerHTML = d.nodes.map(n => {
        const tier = String(n.active_tier || "FULL");
        const tierCls = tier === "FULL" ? "tag-green" : (tier === "REDUCED" ? "tag-blue" : "tag-orange");
        const fwAct = String(n.last_firewall_action || "ALLOW");
        const fwCls = fwAct === "BLOCKED" ? "tag-red" : (fwAct === "MONITOR" ? "tag-orange" : "tag-green");
        const cpuBarColor = tier === "FULL" ? "#117049" : (tier === "REDUCED" ? "#1d5a96" : "#9f520c");
        const imgMeta = FLEET_NODE_IMAGES[n.node_id];
        const imgHeader = imgMeta
            ? `<div class="fleet-media">
                   <img src="${imgMeta.src}" width="960" height="540" loading="lazy" alt="${esc(imgMeta.alt)}">
                   <div class="fleet-media-scrim"></div>
                   <span class="status-tag ${tierCls} fleet-float-badge">${esc(tier)} · ${esc(n.model_selected)}</span>
                   <div class="fleet-media-title">
                       <div class="card-title">${esc(n.name)}</div>
                       <span>${esc(n.node_id)} · ${esc(n.zone)}</span>
                   </div>
               </div>`
            : "";
        return `
            <div class="fleet-zone-card">
                ${imgHeader}
                <div class="fleet-body">
                    <div style="display:flex;align-items:center;gap:9px;margin-bottom:10px;">
                        <span style="font-size:0.69rem;font-family:var(--font-mono);color:var(--ink-secondary);min-width:62px;">CPU ${Number(n.cpu_pct || 0).toFixed(0)}%</span>
                        <div style="flex:1;height:7px;background:var(--bg-subtle);border-radius:999px;overflow:hidden;border:1px solid var(--border);">
                            <div style="height:100%;border-radius:999px;width:${Math.min(100, Math.max(0, Number(n.cpu_pct || 0)))}%;background:${cpuBarColor};transition:width 260ms ease;"></div>
                        </div>
                        <span style="font-size:0.66rem;font-family:var(--font-mono);color:var(--ink-muted);">SLA ≤${esc(n.sla_ms)} ms</span>
                    </div>
                    <div class="node-stats" style="margin-bottom:10px;">
                        <div><span>Last Flow </span><b>${esc(n.last_flow_label)}</b></div>
                        <div><span>Pred / GT </span><b>${esc(n.last_prediction)} / ${esc(n.last_ground_truth)}</b></div>
                        <div><span>Conf. </span><b>${(Number(n.last_confidence || 0) * 100).toFixed(1)}%</b></div>
                        <div><span>Latency </span><b>${fmtNum(n.last_latency_us, 0)} µs</b></div>
                        <div><span>Seen / Blk </span><b>${esc(n.flows_seen)} / ${esc(n.attacks_blocked)}</b></div>
                        <div><span>SLA Pass </span><b>${Number(n.sla_compliance_pct ?? 100).toFixed(1)}%</b></div>
                    </div>
                    <div style="display:flex;justify-content:space-between;align-items:center;padding-top:8px;border-top:1px solid var(--border);">
                        <span style="font-size:0.68rem;font-family:var(--font-mono);color:var(--ink-muted);">src: ${esc(n.src_ip)}</span>
                        <span class="status-tag ${fwCls}">${esc(fwAct === "BLOCKED" ? `BLOCKED ${n.last_matched_rule || ""}` : fwAct)}</span>
                    </div>
                </div>
            </div>
        `;
    }).join("");
}

async function loadFleetStatus() {
    try {
        const res = await fetch(`${API_BASE}/api/v1/fleet/status`);
        if (res.ok) _renderFleetSnapshot(await res.json());
    } catch {}
}

async function runFleetTick() {
    const scenario = document.getElementById("fleet-scenario-select")?.value || "mixed";
    const btn = document.getElementById("fleet-tick-btn");
    if (btn) btn.disabled = true;
    try {
        const res = await fetch(`${API_BASE}/api/v1/fleet/tick`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ scenario })
        });
        if (res.ok) {
            _renderFleetSnapshot(await res.json());
            refreshOpsDrift();
        }
    } finally {
        if (btn) btn.disabled = false;
    }
}

function toggleFleetAuto() {
    const btn = document.getElementById("fleet-auto-btn");
    if (fleetAutoTimer) {
        clearInterval(fleetAutoTimer);
        fleetAutoTimer = null;
        if (btn) { btn.innerText = "Start Auto (2.5s)"; btn.className = "btn btn-secondary"; }
    } else {
        runFleetTick();
        fleetAutoTimer = setInterval(runFleetTick, 2500);
        if (btn) { btn.innerText = "Stop Auto"; btn.className = "btn btn-danger"; }
    }
}

async function resetFleetState() {
    if (fleetAutoTimer) toggleFleetAuto();
    try {
        const res = await fetch(`${API_BASE}/api/v1/fleet/reset`, { method: "POST" });
        if (res.ok) {
            lastFleetBlocked = 0;
            _renderFleetSnapshot(await res.json());
            refreshOpsDrift();
        }
    } catch {}
}

async function refreshOpsDrift() {
    try {
        const res = await fetch(`${API_BASE}/api/v1/ops/drift`);
        if (!res.ok) return;
        const d = await res.json();
        const tag = document.getElementById("drift-status-tag");
        if (tag) {
            tag.innerText = d.status || "WARMING_UP";
            tag.className = `status-tag ${d.status === "NOMINAL" ? "tag-green" : (d.status === "DRIFT_ALERT" ? "tag-red" : (d.status === "WATCH" ? "tag-orange" : "tag-neutral"))}`;
        }
        const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.innerText = v; };
        setTxt("drift-psi", Number(d.psi_drift_score || 0).toFixed(3));
        setTxt("drift-entropy", `Entropy: ${Number(d.shannon_entropy_bits || 0).toFixed(3)} bits`);
        setTxt("drift-conf", `${(Number(d.mean_confidence || 0) * 100).toFixed(1)}%`);
        setTxt("drift-lowconf", `Low-conf (<60%): ${d.low_confidence_count || 0}`);
        setTxt("drift-lat-p5095", `${fmtNum(d.p50_latency_us, 0)} / ${fmtNum(d.p95_latency_us, 0)} µs`);
        setTxt("drift-lat-p99", `p99: ${fmtNum(d.p99_latency_us, 0)} µs`);
        setTxt("drift-samples", d.window_samples || 0);
        setTxt("drift-reason-box", d.reason || "No drift status reported.");
    } catch {}
}

async function runLiveStressBenchmark() {
    const model = document.getElementById("stress-model-select")?.value || "CompactMLP";
    const flows = parseInt(document.getElementById("stress-flows-select")?.value || "40", 10);
    const btn = document.getElementById("stress-run-btn");
    const note = document.getElementById("stress-note");
    if (btn) btn.disabled = true;
    if (note) note.innerText = `Running ${flows}-flow timed burst on ${model}...`;
    try {
        const res = await fetch(`${API_BASE}/api/v1/benchmark/stress`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ model_name: model, flows })
        });
        const d = await res.json();
        if (!res.ok) throw new Error(d.detail || `HTTP ${res.status}`);
        document.getElementById("stress-tput").innerText = `${fmtNum(d.throughput_flows_per_sec, 0)} /s`;
        document.getElementById("stress-wall").innerText = `Wall time: ${Number(d.wall_time_ms).toFixed(1)} ms`;
        document.getElementById("stress-acc").innerText = `${Number(d.accuracy_pct).toFixed(1)}%`;
        document.getElementById("stress-matched").innerText = `Matched: ${d.ground_truth_matched}/${d.flows_executed}`;
        document.getElementById("stress-mean").innerText = `${fmtNum(d.mean_latency_us, 0)} µs`;
        document.getElementById("stress-p50").innerText = `p50: ${fmtNum(d.p50_latency_us, 0)} µs`;
        document.getElementById("stress-p95").innerText = `${fmtNum(d.p95_latency_us, 0)} µs`;
        document.getElementById("stress-model-lbl").innerText = `Model: ${d.model_used}`;
        if (note) note.innerText = `Completed ${d.flows_executed} real CICIoT2023 flows on ${d.model_used} (${d.ground_truth_matched}/${d.flows_executed} matched, ${Number(d.throughput_flows_per_sec).toFixed(0)} flows/s).`;
        refreshOpsDrift();
    } catch (e) {
        if (note) note.innerText = `Stress benchmark failed: ${e.message}`;
    } finally {
        if (btn) btn.disabled = false;
    }
}

async function exportEvidenceBundle() {
    const paths = ["/health", "/api/v1/metrics", "/api/v1/ops/drift", "/api/v1/fleet/status", "/api/v1/firewall/rules", "/api/v1/alerts?limit=25"];
    const bundle = { generated_at: new Date().toISOString(), origin: window.location.origin || "local" };
    await Promise.all(paths.map(async p => {
        try {
            const r = await fetch(`${API_BASE}${p}`);
            bundle[p] = r.ok ? await r.json() : { error: r.status };
        } catch (e) {
            bundle[p] = { error: e.message };
        }
    }));
    _downloadText(JSON.stringify(bundle, null, 2), `fogids_evidence_bundle_${Date.now()}.json`, "application/json");
}

// -----------------------------------------------------------------------------
// Init
// -----------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", async () => {
    setInterval(updateLiveClock, 1000);
    updateLiveClock();

    const sliderFieldMap = {
        "feat-rate": "Rate", "feat-syn": "syn_count", "feat-ack": "ack_count",
        "feat-size": "Tot size", "feat-iat": "IAT", "feat-hdr": "Header_Length"
    };
    Object.keys(sliderFieldMap).forEach(id => {
        const el = document.getElementById(id);
        if (el) el.addEventListener("input", () => { sliderTouched[sliderFieldMap[id]] = true; });
    });

    await checkApiHealth();
    loadFirewallRules();
    await loadRealPresets();
    await loadRealSampleFlows();
    refreshSystemTelemetry();
    if (!telemetryTimer) telemetryTimer = setInterval(refreshSystemTelemetry, 4000);
    highlightArchitecturePath("FULL", "28% CPU");
    document.addEventListener("keydown", e => {
        if (e.key === "Escape") closeAuditReportModal();
    });
});
