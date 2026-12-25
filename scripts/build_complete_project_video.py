"""
scripts/build_complete_project_video.py
=======================================
Generates the single complete end-to-end narrated, captioned 1280x720 H.264 MP4
explainer video covering BOTH Phase-1 and Phase-2 of Fog-IDS (v2.1.0, commit 2eadb38):
- Natural American English male voice via edge-tts (en-US-AndrewNeural)
- Sentence-synced burned-in 2-line captions + standalone .srt file
- Institutional editorial design (Georgia / Segoe UI / Consolas on #FFFFFF / #F6F7F8)
- Live 20-frame animated APNG playback of assets/architecture.png
- Real live screenshots of https://rio-project-smart-city.vercel.app
- Full Phase-2 empirical figures: Fog vs Cloud, INT8 Pareto, DP-FedAvg/SecAgg,
  Adversarial Robustness, 10k-Flow Soak Endurance, HW-Cost Features & C99 TinyML
- Verified end-to-end audit proof (28/28 live audit, 80/80 pytest)

Output:
  docs/Fog_IDS_Complete_Project_Video.mp4
  docs/Fog_IDS_Complete_Project_Video.srt
  (also copied to C:\\Users\\raghu\\Downloads\\ when accessible)
"""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import textwrap
from pathlib import Path
from typing import List, Tuple

import edge_tts
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CAP_DIR = Path(
    r"C:\Users\raghu\.gemini\antigravity\brain\e6c55a7f-d959-4479-8ecb-5735457cb430\scratch\video_captures"
)
WORK_DIR = Path(
    r"C:\Users\raghu\.gemini\antigravity\brain\e6c55a7f-d959-4479-8ecb-5735457cb430\scratch\complete_video_build"
)
OUT_MP4 = ROOT / "docs" / "Fog_IDS_Complete_Project_Video.mp4"
OUT_SRT = ROOT / "docs" / "Fog_IDS_Complete_Project_Video.srt"
DOWNLOADS = Path(r"C:\Users\raghu\Downloads")

W, H = 1280, 720
FPS = 24
VOICE = "en-US-AndrewNeural"
RATE = "-2%"

FONT_DIR = r"C:\Windows\Fonts"


def _f(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_SERIF_XL = _f("georgiab.ttf", 38)
F_SERIF_LG = _f("georgiab.ttf", 28)
F_SERIF_MD = _f("georgiab.ttf", 21)
F_UI_B = _f("segoeuib.ttf", 17)
F_UI = _f("segoeui.ttf", 16)
F_UI_SM = _f("segoeui.ttf", 14)
F_UI_XS = _f("segoeui.ttf", 12)
F_MONO_B = _f("consolab.ttf", 14)
F_MONO = _f("consola.ttf", 13)
F_MONO_SM = _f("consola.ttf", 12)
F_CAP = _f("seguisb.ttf", 20)

BG = "#FFFFFF"
SUBTLE = "#F6F7F8"
BORDER = "#DCDFE4"
BORDER_STRONG = "#BEC4CD"
INK = "#17191C"
INK2 = "#3A404A"
MUTED = "#606772"
BLUE = "#0047B3"
BLUE_BG = "#EEF3FB"
GREEN = "#166534"
GREEN_BG = "#F4FAF5"
AMBER = "#8A4208"
AMBER_BG = "#FCF9F2"
RED = "#961B1B"


SCENES = [
    {
        "id": "01_title",
        "section": "Complete Project Walkthrough · Phase-1 & Phase-2",
        "kind": "title",
        "narration": (
            "Hello everyone, and welcome to the complete end-to-end walkthrough of Fog-IDS: a Resource-Aware, "
            "Multi-Class Intrusion Detection System built for Smart City fog computing nodes. "
            "Developed by Raghunathareddy G R, SRN R23EA094, under the guidance of Dr. Supreeth S at the Center "
            "for Emerging Computing Technologies, REVA University, Bengaluru. "
            "This work aligns with United Nations Sustainable Development Goal 9 for resilient infrastructure and "
            "Goal 7 for energy-efficient edge computing. "
            "Before recording this walkthrough, we verified that the entire stack passes eighty out of eighty automated "
            "pytest checks and twenty-eight out of twenty-eight live production checks. Let us dive right in."
        ),
    },
    {
        "id": "02_problem",
        "section": "01 · Problem Statement",
        "kind": "problem",
        "narration": (
            "Modern smart cities deploy traffic cameras, SCADA utility controllers, transit V2X links, and streetlight "
            "meshes directly at the network edge. "
            "Cloud-only intrusion detection ships every packet across wide-area links, suffering over one hundred fifty "
            "milliseconds of round-trip latency and collapsing under volumetric DDoS congestion. "
            "At the same time, heavy ensembles exhaust fog gateway CPU and memory budgets, while imbalanced benchmarks "
            "mask stealthy Web and Brute-Force intrusions behind dominant floods. "
            "Fog-IDS resolves all three bottlenecks directly at the edge gateway."
        ),
    },
    {
        "id": "03_data_pipeline",
        "section": "02 · Datasets & Leakage-Free Pipeline",
        "kind": "data",
        "narration": (
            "Fog-IDS is trained and evaluated on two real-world intrusion datasets. "
            "Phase One uses CICIoT2023: two hundred seventy-seven thousand, three hundred sixty-nine balanced flows "
            "across forty-six NetFlow features, spanning binary, eight-class, and thirty-four-class tasks with a strict "
            "session-aware split of one hundred fifty-two thousand, five hundred twenty-five training rows and "
            "one hundred twenty-four thousand, eight hundred forty-four held-out test rows. "
            "Phase Two adds cross-dataset generalization on UNSW-NB15, testing across eighty-two thousand, three hundred "
            "thirty-two unseen official test flows. "
            "Every flow passes NaN and infinity sanitization, StandardScaler alignment, and inverse-frequency class weighting "
            "so minority attacks remain highly visible."
        ),
    },
    {
        "id": "04_arch_apng",
        "section": "03 · Dynamic System Architecture",
        "kind": "apng",
        "narration": (
            "This animated twenty-frame diagram shows all five engineering planes working together in real time. "
            "Incoming telemetry is sanitized and checked against SHA-256 signed Phase One and Phase Two model manifests. "
            "At the center sits the FR5 Hysteresis Controller. Watch the active path shift automatically with CPU load: "
            "at twenty-eight percent it dispatches LightGBM in the FULL tier; at fifty-eight percent it drops to CompactMLP; "
            "at eighty-eight percent it sheds load to Logistic Regression; and at seventy-two percent it holds inside the "
            "five percent deadband to prevent tier flapping. "
            "Downstream stages deliver local explainability, threshold policy gating, rotating SIEM audit logs, and live ACL blocking."
        ),
    },
    {
        "id": "05_phase1_results",
        "section": "04 · Phase-1 Benchmarks & N=1 Latency",
        "kind": "benchmarks",
        "narration": (
            "On the held-out CICIoT2023 test split, LightGBM delivers ninety-eight point zero three percent binary accuracy, "
            "ninety-six point seven four percent eight-class accuracy with zero point eight zero nine nine Macro-F1, and "
            "ninety-five point seven nine percent thirty-four-class accuracy. "
            "Cost-sensitive weighting lifted rare Web-Based recall to eighty-four percent and Brute Force recall to "
            "seventy-three point four percent. "
            "Crucially, row-by-row streaming profiling exposes why Random Forest fails at line rate: it takes thirty-three point "
            "eight milliseconds per flow, two hundred fifty-six times slower than CompactMLP at one hundred thirty-two point one "
            "microseconds in just one hundred thirty-five kilobytes. Logistic Regression finishes in seventy-eight point six "
            "microseconds in five point three kilobytes."
        ),
    },
    {
        "id": "06_fr5_hardening",
        "section": "05 · FR5 Control, XAI & Security Hardening",
        "kind": "fr5_ops",
        "narration": (
            "Beyond raw accuracy, Fog-IDS is engineered as a hardened dual-runtime appliance. "
            "FR5 enforces asymmetric forty-five and seventy-five percent CPU thresholds, a five percent downward deadband, "
            "and a one-second dwell lock. "
            "Every prediction optionally includes top-five local feature attributions with zero external SaaS calls. "
            "Production safeguards cover SHA-256 artifact gating across twelve Phase One models, four Phase Two bundles, "
            "and our C99 TinyML header, rotating RFC3339 JSONL SIEM logs, per-IP rate limiting, Prometheus scraping, "
            "optional API key authentication, and an enforced software firewall ACL API."
        ),
    },
    {
        "id": "07_demo_flow_fleet",
        "section": "06 · Live Production Demo — Flow & Fleet",
        "kind": "capture_sequence",
        "captures": [
            ("demo_01_working_flow.png", "Working Flow — 6 sequential live API calls: Ingest → FR5 → LightGBM (99.89%) → XAI → Policy → Fog vs Cloud"),
            ("demo_02_fleet_mlops.png", "Fleet & MLOps — 4 smart city gateways with independent FR5 state, live ACL blocking, PSI drift & stress test"),
        ],
        "narration": (
            "Now let us inspect the live production web console deployed on Vercel at rio-project-smart-city dot vercel dot app. "
            "The Working Flow landing page executes six sequential HTTP calls live: ingesting a real forty-six-feature "
            "DDoS SYN-flood flow, evaluating FR5 hysteresis, classifying with LightGBM at ninety-nine point eight nine percent "
            "confidence, generating local feature attribution, checking Phase Two SOC policy gating, and displaying the "
            "thirty-seven point five three times speedup versus cloud inspection. "
            "In Fleet and MLOps, four heterogeneous smart city gateways process real CICIoT2023 flows simultaneously with "
            "independent FR5 state machines, live ACL enforcement, rolling drift and p50 to p99 latency tracking, and a "
            "burst benchmark measuring over two thousand two hundred forty-four flows per second."
        ),
    },
    {
        "id": "08_demo_core",
        "section": "06 · Live Production Demo — Monitor, FR5 & XAI",
        "kind": "capture_sequence",
        "captures": [
            ("demo_03_traffic_monitor.png", "Traffic Monitor — real CICIoT2023 replay with ground-truth comparison and active ACL badges"),
            ("demo_04_tier_fr5.png", "Tier Control (FR5) — Pareto frontier chart and live 20→60→90→72→35% hysteresis sweep"),
            ("demo_05_inspector_xai.png", "Flow Inspector — presets, sliders, custom JSON/CSV input, optional src_ip ACL check & Top-5 XAI"),
        ],
        "narration": (
            "Across the core operational tabs, Traffic Monitor streams real held-out CICIoT2023 flows against live models "
            "with ground-truth verification and active ACL block badges; locally, Start Demo also reads active OS sockets "
            "through psutil. "
            "Tier Control visualizes the latency-versus-F1 Pareto frontier and runs the full twenty, sixty, ninety, seventy-two, "
            "thirty-five percent hysteresis sweep proving zero flapping. "
            "Flow Inspector supports calibrated presets, interactive sliders, and arbitrary pasted JSON or forty-six-value "
            "CSV rows with instant class probabilities and feature attributions."
        ),
    },
    {
        "id": "09_demo_ops",
        "section": "06 · Live Production Demo — Forensics, ACL & Arch",
        "kind": "capture_sequence",
        "captures": [
            ("demo_06_csv_forensics.png", "CSV Forensics — real 200-flow multipart upload scan with throughput metrics and donut breakdown"),
            ("demo_07_firewall_siem.png", "Firewall & SIEM — live CIDR/vector ACL CRUD rules, iptables/Suricata export & RFC3339 logs"),
            ("demo_08_architecture_svg.png", "Architecture — interactive 5-plane SVG tracer paired with the animated 1280x720 APNG"),
        ],
        "narration": (
            "CSV Forensics accepts full forty-six-column capture files over multipart upload, returning real class breakdowns "
            "plus downloadable JSON and printable audit reports. "
            "Firewall and SIEM synchronizes live IP, CIDR, and threat-vector rules directly inside the prediction endpoints "
            "and exports ready-to-deploy iptables and Suricata snippets alongside structured alert logs. "
            "And the Architecture tab pairs an interactive five-plane SVG flow tracer with the live animated diagram."
        ),
    },
    {
        "id": "10_phase2_core",
        "section": "07 · Phase-2 Core — Fog Sim, Ablation & INT8",
        "kind": "phase2_core",
        "narration": (
            "Moving into Phase Two, we built and executed a complete cross-dataset compression, federated learning, and "
            "constrained-hardware simulation suite. "
            "Inside the OS-isolated two-hundred-fifty-six megabyte fog simulation, CompactMLP-INT8 achieves thirty-seven point "
            "five three times faster mean latency and one hundred nineteen point seven three times lower energy per thousand "
            "flows than the wide-area cloud baseline. "
            "On UNSW-NB15, hybrid feature selection cuts forty-two features down to fifteen while preserving zero point four "
            "eight one eight Macro-F1. "
            "Thirty percent magnitude pruning combined with symmetric INT8 quantization compresses the tuned MLP from one "
            "hundred sixty-four point four kilobytes down to eleven point one kilobytes at one hundred seventy-eight microseconds "
            "per flow, while Non-IID federated gradient boosting reaches zero point four three seven eight F1 versus zero point "
            "two two six five for linear FedAvg."
        ),
    },
    {
        "id": "11_phase2_dp_adv",
        "section": "08 · Phase-2 Privacy & Adversarial Robustness",
        "kind": "phase2_dp_adv",
        "narration": (
            "To complete Phase Two security rigor, we evaluated differential privacy with secure aggregation and bounded "
            "adversarial evasion. "
            "Left: across six Non-IID rounds on UNSW-NB15, Bonawitz-style pairwise masking reconstructs the exact mean "
            "within two times ten to the minus fifteen. Adding Gaussian DP noise at epsilon equals ten retains ninety-eight "
            "point six percent of baseline accuracy, whereas tighter budgets of two or one degrade utility sharply as noise "
            "dominates clipped updates. "
            "Right: under L-infinity jitter applied strictly to continuous flow features with binary flags intact, LightGBM "
            "drops from zero point nine six zero to zero point three eight five at epsilon equals zero point two due to sharp "
            "axis-aligned splits, even though evasion-to-benign stays under zero point six percent. "
            "CompactMLP and its INT8 pruned variant remain far smoother, holding zero point seven zero zero and zero point "
            "six eight five. Honestly, coarse zero-point-two-five feature squeezing harms clean LightGBM accuracy, so we "
            "recommend enabling it only on neural tiers if evasion mitigation outweighs a slight clean-accuracy drop."
        ),
    },
    {
        "id": "12_phase2_soak_hwcost",
        "section": "09 · Phase-2 Soak, HW-Cost & 5-Seed Stats",
        "kind": "phase2_soak_hwcost",
        "narration": (
            "Next we tested long-duration stability, feature extraction cost, and statistical repeatability. "
            "Left: a ten-thousand-flow endurance soak across ten windows traverses nominal load, ramp-up, DDoS saturation, "
            "deadband hold at seventy-two and seventy-one percent, and recovery. Steady-state memory grows by just zero point "
            "zero five megabytes from window one to window ten with exactly three FR5 tier switches, confirming zero memory leak "
            "and zero flapping. "
            "Right: hardware-cost weighted feature selection on UNSW-NB15 drops extraction cost by thirty-nine point nine "
            "percent at alpha equals zero point five and boosts F1 per cost unit by fifty-three point seven percent; at zero "
            "point seven five, only zero-overhead L3 and L4 header fields remain. "
            "Across five random seeds, CompactMLP averages zero point seven two four two accuracy with a ninety-five percent "
            "confidence interval of plus or minus zero point zero one four three, while convex Logistic Regression is deterministic "
            "at zero point six eight four three."
        ),
    },
    {
        "id": "13_tinyml_boundary",
        "section": "10 · TinyML C99 Export & Hardware Scope",
        "kind": "tinyml",
        "narration": (
            "For microcontroller and embedded deployment, we exported the thirty-percent pruned INT8 CICIoT2023 MLP into "
            "a zero-dependency C99 header file, ciciot_mlp_int8 dot h. "
            "The generated source is twenty-six point eight kilobytes with only five thousand, six hundred sixty-four bytes of "
            "raw quantized weights and biases across a forty-six, sixty-four, thirty-two, eight topology, signed by SHA-256 "
            "in our manifest and verified in pytest by re-parsing the C arrays directly against the Python model. "
            "We also keep our engineering boundary completely honest: physical Raspberry Pi 4 USB-C wattmeter power logs, "
            "wire-level Npcap Layer-2 packet sniffing, and on-target ARM GCC cycle counts remain physical-hardware follow-ups "
            "once bench equipment and a C cross-compiler are attached."
        ),
    },
    {
        "id": "14_verification_closing",
        "section": "11 · Full Verification, IEEE Paper & Closing",
        "kind": "closing",
        "narration": (
            "To summarize, every software layer in Fog-IDS is verified and live right now: eighty out of eighty automated "
            "pytest checks pass, twenty-eight out of twenty-eight end-to-end live API, CSV upload, CLI, and Streamlit checks "
            "pass, and Chrome QA reports zero console errors and zero mobile overflow across all eleven Phase Two tables and "
            "six empirical figures. "
            "Our IEEE manuscript draft is ready in docs slash IEEE_Paper_FogIDS_Phase2 dot pdf, targeting IEEE INDICON, "
            "ICACCS, and IEEE Internet of Things Journal after physical Pi 4 bench measurements. "
            "You can explore the live console at rio-project-smart-city dot vercel dot app or inspect commit two-e-a-d-b-three-eight "
            "on GitHub. Thank you for watching, and I welcome your questions."
        ),
    },
]


# ---------------------------------------------------------------------------
# Drawing Helpers
# ---------------------------------------------------------------------------
def _draw_chrome(d: ImageDraw.ImageDraw, section: str, progress: float) -> None:
    d.rectangle([0, 0, W, 50], fill=BG)
    d.line([(0, 50), (W, 50)], fill=BORDER, width=1)
    d.rectangle([0, 48, int(W * max(0.02, min(1.0, progress))), 50], fill=BLUE)
    d.text((34, 25), "Fog-IDS  ·  REVA University (CECT)", font=F_MONO_B, fill=INK, anchor="lm")
    d.text((W - 34, 25), section, font=F_UI_SM, fill=BLUE, anchor="rm")


def _fit_photo(path: Path, box_w: int, box_h: int) -> Image.Image:
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    target_r = box_w / float(box_h)
    cur_r = iw / float(ih)
    if cur_r > target_r:
        nw = int(ih * target_r)
        left = (iw - nw) // 2
        im = im.crop((left, 0, left + nw, ih))
    else:
        nh = int(iw / target_r)
        top = (ih - nh) // 2
        im = im.crop((0, top, iw, top + nh))
    return im.resize((box_w, box_h), Image.Resampling.LANCZOS)


def _fit_contain(path: Path, box_w: int, box_h: int, bg_color=(255, 255, 255)) -> Image.Image:
    im = Image.open(path).convert("RGB")
    im.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (box_w, box_h), bg_color)
    canvas.paste(im, ((box_w - im.width) // 2, (box_h - im.height) // 2))
    return canvas


def _split_caption_chunks(bounds: List[Tuple[float, float, str]], max_chars: int = 128) -> List[Tuple[float, float, str]]:
    out: List[Tuple[float, float, str]] = []
    for s, e, txt in bounds:
        txt = " ".join(txt.split())
        if len(txt) <= max_chars:
            out.append((s, e, txt))
            continue
        words = txt.split(" ")
        chunks = []
        cur = ""
        for w in words:
            cand = (cur + " " + w).strip()
            if len(cand) <= max_chars:
                cur = cand
            else:
                if cur:
                    chunks.append(cur)
                cur = w
        if cur:
            chunks.append(cur)
        total_len = sum(len(c) for c in chunks) or 1
        t_cur = s
        dur = max(0.2, e - s)
        for ci, ch in enumerate(chunks):
            cd = dur * (len(ch) / total_len)
            t_end = e if ci == len(chunks) - 1 else (t_cur + cd)
            out.append((t_cur, t_end, ch))
            t_cur = t_end
    return out


def _overlay_caption(img: Image.Image, text: str) -> Image.Image:
    if not text:
        return img
    out = img.convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    lines = textwrap.wrap(text, width=82)[:2]
    bar_h = 30 + len(lines) * 25
    y0 = H - bar_h
    d.rectangle([0, y0, W, H], fill=(23, 25, 28, 228))
    d.line([(0, y0), (W, y0)], fill=(0, 71, 179, 255), width=2)
    cy = y0 + 14
    for ln in lines:
        d.text((W // 2, cy + 12), ln, font=F_CAP, fill=(255, 255, 255, 255), anchor="mm")
        cy += 25
    return Image.alpha_composite(out, overlay).convert("RGB")


def _draw_wrapped(d, x: int, y: int, text: str, font, fill, width: int = 52, line_gap: int = 24) -> int:
    for ln in textwrap.wrap(text, width=width):
        d.text((x, y), ln, font=font, fill=fill)
        y += line_gap
    return y


def _kpi_card(d, x: int, y: int, w: int, h: int, label: str, val: str, sub: str, accent: str = BLUE) -> None:
    d.rectangle([x, y, x + w, y + h], fill=SUBTLE, outline=BORDER, width=1)
    d.rectangle([x, y, x + w, y + 3], fill=accent)
    d.text((x + 14, y + 14), label.upper(), font=F_UI_XS, fill=MUTED)
    d.text((x + 14, y + 36), val, font=F_SERIF_MD, fill=INK)
    d.text((x + 14, y + h - 22), sub, font=F_MONO_SM, fill=MUTED)


def _render_static_slide(scene: dict, progress: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    kind = scene["kind"]
    _draw_chrome(d, scene["section"], progress)

    if kind == "title":
        d.text((48, 114), "COMPLETE PROJECT EXPLAINER  ·  PHASE-1 & PHASE-2  ·  v2.1.0", font=F_MONO_SM, fill=BLUE)
        y = _draw_wrapped(
            d, 48, 148,
            "Fog-IDS: Resource-Aware Multi-Class Intrusion Detection for Smart City Fog Nodes",
            F_SERIF_XL, INK, width=29, line_gap=46,
        )
        d.line([(48, y + 16), (186, y + 16)], fill=BLUE, width=3)
        d.text((48, y + 34), "Raghunathareddy G R  (SRN: R23EA094)", font=F_UI_B, fill=INK)
        d.text((48, y + 60), "Guide: Dr. Supreeth S  ·  CECT, REVA University, Bengaluru", font=F_UI, fill=INK2)
        d.text((48, y + 88), "UN SDG 9 (Resilient Infrastructure) & SDG 7 (Clean Energy)", font=F_UI_SM, fill=MUTED)
        d.text((48, y + 120), "Live: https://rio-project-smart-city.vercel.app", font=F_MONO_B, fill=BLUE)

        ph = _fit_photo(ROOT / "assets/images/smart_city_traffic.jpg", 472, 266)
        img.paste(ph, (760, 126))
        d.rectangle([760, 126, 1232, 392], outline=BORDER_STRONG, width=1)
        d.text((760, 400), "Smart city intersection camera & IoT gantry (field reference)", font=F_UI_XS, fill=MUTED)

        sdg_p = ROOT / "assets/sdg9_and_sdg7.png"
        if sdg_p.exists():
            sdg = _fit_contain(sdg_p, 196, 86)
            img.paste(sdg, (760, 438))

        d.rectangle([972, 438, 1232, 524], fill=GREEN_BG, outline="#B5DEC0", width=1)
        d.text((990, 456), "80 / 80 pytest PASS", font=F_MONO_B, fill=GREEN)
        d.text((990, 480), "28 / 28 Live Audit PASS", font=F_MONO_B, fill=GREEN)
        d.text((990, 502), "Commit 2eadb38 · Live", font=F_MONO_SM, fill=INK2)

    elif kind == "problem":
        d.text((48, 72), "Why Cloud-Only IoT Security Fails at the Urban Edge", font=F_SERIF_LG, fill=INK)
        cards = [
            ("1. Cloud Backhaul Latency", "> 150 ms RTT", "Routing every flow across WAN links misses real-time attack windows and collapses under volumetric DDoS floods.", RED),
            ("2. Fog Node Exhaustion", "256 MB – 1 GB RAM", "Heavy tree ensembles saturate single-board ARM gateways under bursty smart-city sensor traffic.", AMBER),
            ("3. Rare-Class Starvation", "< 0.5% Flow Share", "Accuracy-driven imbalanced training hides Web injections and Brute-Force logins behind dominant DDoS traffic.", BLUE),
        ]
        cy = 134
        for title, metric, body, col in cards:
            d.rectangle([48, cy, 742, cy + 126], fill=SUBTLE, outline=BORDER, width=1)
            d.rectangle([48, cy, 53, cy + 126], fill=col)
            d.text((72, cy + 18), title, font=F_UI_B, fill=INK)
            d.text((722, cy + 18), metric, font=F_MONO_B, fill=col, anchor="ra")
            _draw_wrapped(d, 72, cy + 52, body, F_UI_SM, INK2, width=72, line_gap=21)
            cy += 144

        ph = _fit_photo(ROOT / "assets/images/fog_edge_gateway.jpg", 456, 256)
        img.paste(ph, (776, 134))
        d.rectangle([776, 134, 1232, 390], outline=BORDER_STRONG, width=1)
        d.text((776, 398), "DIN-rail industrial edge fog gateway enclosure & PoE switch", font=F_UI_XS, fill=MUTED)
        d.rectangle([776, 434, 1232, 574], fill=BLUE_BG, outline="#AEC5E8", width=1)
        d.text((796, 452), "Fog-IDS Design Goal", font=F_MONO_B, fill=BLUE)
        _draw_wrapped(
            d, 796, 482,
            "Detect attacks locally in < 1 ms, adapt models automatically to CPU load, compress for 256 MB / TinyML nodes, and restore rare-class recall.",
            F_UI_SM, INK, width=48, line_gap=21,
        )

    elif kind == "data":
        d.text((48, 72), "Two Real Datasets & Leakage-Free Preprocessing Pipeline", font=F_SERIF_LG, fill=INK)
        _kpi_card(d, 48, 124, 282, 86, "CICIoT2023 (Phase-1)", "277,369", "152,525 tr · 124,844 te", BLUE)
        _kpi_card(d, 344, 124, 282, 86, "UNSW-NB15 (Phase-2)", "82,332", "Official unseen test split", GREEN)
        _kpi_card(d, 640, 124, 282, 86, "Schema & Tasks", "46 / 42 Feats", "2, 8, 34 & 10 classes", AMBER)
        _kpi_card(d, 936, 124, 296, 86, "Parity Check", "200 / 200", "Bundled real test sample", BLUE)

        leak_p = ROOT / "results/figures/leakage_effect.png"
        if leak_p.exists():
            lc = _fit_contain(leak_p, 620, 340)
            img.paste(lc, (48, 234))
            d.rectangle([48, 234, 668, 574], outline=BORDER, width=1)

        d.rectangle([698, 234, 1232, 574], fill=SUBTLE, outline=BORDER, width=1)
        d.text((724, 254), "Integrity & Anti-Leakage Safeguards", font=F_SERIF_MD, fill=INK)
        pts = [
            ("1. Session-Aware Burst Splits (RQ1)", "Prevents packets from identical attack bursts crossing splits."),
            ("2. Strict Sanitization (src/schema.py)", "Clamps NaN / +Inf / -Inf to 0.0 before StandardScaler."),
            ("3. Cost-Sensitive Loss Weighting (RQ2)", "w_c = N / (K · N_c) restores Web & Brute-Force recall."),
            ("4. Leak-Free Categorical Maps (UNSW)", "Ordinal encoders fit on training split only (unseen -> -1)."),
            ("5. Dual-Track Reproducibility", "Phase-1 CICIoT2023 + Phase-2 UNSW-NB15 live in web API."),
        ]
        py = 298
        for head, desc in pts:
            d.text((724, py), head, font=F_UI_B, fill=INK)
            d.text((724, py + 22), desc, font=F_UI_SM, fill=INK2)
            py += 54

    elif kind == "benchmarks":
        d.text((48, 72), "Phase-1 Benchmarks & Single-Row (N=1) Latency Discovery", font=F_SERIF_LG, fill=INK)
        rows = [
            ("Task", "Model", "Acc.", "Macro-F1", "N=1 Lat.", "Size"),
            ("Binary", "LightGBM", "98.03%", "0.9060", "1.88 ms", "4.1 MB"),
            ("8-Class", "LightGBM (FULL)", "96.74%", "0.8099", "1.88 ms", "4.1 MB"),
            ("8-Class", "CompactMLP (RED.)", "83.38%", "0.6432", "132.1 µs", "135.4 KB"),
            ("8-Class", "LogReg (MINIMAL)", "76.99%", "0.5480", "78.6 µs", "5.3 KB"),
            ("8-Class", "RandomForest (Ref)", "95.24%", "0.7660", "33.8 ms", "48.5 MB"),
            ("34-Class", "LightGBM", "95.79%", "0.8064", "—", "—"),
        ]
        col_x = [48, 134, 326, 408, 498, 590, 672]
        ry = 130
        for ri, row in enumerate(rows):
            rh = 38
            fill = "#EAECEF" if ri == 0 else (GREEN_BG if ri == 2 else (BLUE_BG if ri == 3 else (AMBER_BG if ri == 4 else BG)))
            d.rectangle([48, ry, 672, ry + rh], fill=fill, outline=BORDER, width=1)
            for ci, val in enumerate(row):
                fnt = F_UI_SM if ri == 0 else F_MONO_SM
                col = INK if ri == 0 else (RED if ri == 5 and ci == 4 else INK2)
                d.text((col_x[ci] + 8, ry + rh // 2), val, font=fnt, fill=col, anchor="lm")
            ry += rh

        d.rectangle([48, 414, 672, 570], fill=SUBTLE, outline=BORDER, width=1)
        d.text((68, 434), "Minority Recall Restored (LightGBM 8-Class)", font=F_UI_B, fill=INK)
        d.text((68, 470), "Web-Based (Rare):     84.0% Recall  (626 test flows)", font=F_MONO_B, fill=GREEN)
        d.text((68, 500), "Brute Force (Rare):   73.4% Recall  (319 test flows)", font=F_MONO_B, fill=GREEN)
        d.text((68, 530), "RandomForest N=1:     33.8 ms  (256× slower than CompactMLP!)", font=F_MONO_SM, fill=RED)

        lat_p = ROOT / "docs/figures/see_size_vs_latency_clean.png"
        if lat_p.exists():
            lp = _fit_contain(lat_p, 534, 440)
            img.paste(lp, (698, 130))
            d.rectangle([698, 130, 1232, 570], outline=BORDER, width=1)

    elif kind == "fr5_ops":
        d.text((48, 72), "FR5 Hysteresis Control, Local XAI & Security Hardening", font=F_SERIF_LG, fill=INK)
        blocks = [
            ("FR5 Asymmetric Hysteresis", [
                "FULL (LightGBM): CPU < 45%",
                "REDUCED (CompactMLP): 45% – 75%",
                "MINIMAL (LogReg): CPU ≥ 75%",
                "Deadband ΔH = 5% (≤ 40 / 70%)",
                "Dwell lock τ = 1.0 s (0 flapping)",
            ], BLUE, 48, 134),
            ("Explainable AI (Local XAI)", [
                "Top-5 per-flow attributions",
                "Zero external SaaS calls",
                "Attack → 'Attack Support'",
                "Benign → 'Benign Support'",
                "Exact local & Vercel parity",
            ], GREEN, 452, 134),
            ("Production Security & Ops", [
                "SHA-256: 12 + 4 + C99 header",
                "Rotating RFC3339 JSONL SIEM",
                "HTTP 429 limits & HSTS headers",
                "Live ACL CRUD (/firewall/rules)",
                "Prometheus + 80/80 pytest green",
            ], AMBER, 856, 134),
        ]
        for title, items, col, bx, by in blocks:
            d.rectangle([bx, by, bx + 376, by + 278], fill=SUBTLE, outline=BORDER, width=1)
            d.rectangle([bx, by, bx + 376, by + 4], fill=col)
            d.text((bx + 20, by + 24), title, font=F_UI_B, fill=INK)
            iy = by + 66
            for ln in items:
                d.ellipse([bx + 22, iy + 6, bx + 28, iy + 12], fill=col)
                d.text((bx + 38, iy), ln, font=F_UI_SM, fill=INK2)
                iy += 38

        d.rectangle([48, 440, 1232, 570], fill=BG, outline=BORDER_STRONG, width=1)
        d.text((70, 462), "Dual Runtime Production Topology", font=F_SERIF_MD, fill=INK)
        d.text((70, 502), "Cloud (Vercel v2.1.0):   https://rio-project-smart-city.vercel.app   (6 pure-Python ML models · 10 tabs · 11 Phase-2 tables)", font=F_MONO_SM, fill=BLUE)
        d.text((70, 530), "Local (START_DEMO.bat):  http://127.0.0.1:8000   (All 12 models · 34-class · RandomForest · live psutil OS sockets & Fog Sim)", font=F_MONO_SM, fill=INK2)

    elif kind == "phase2_core":
        d.text((48, 72), "Phase-2 Core: Fog vs. Cloud Sim, Feature Ablation & INT8 Pruning", font=F_SERIF_LG, fill=INK)
        _kpi_card(d, 48, 124, 224, 86, "Latency Speedup", "37.53×", "4.96 ms vs 186.1 ms WAN", GREEN)
        _kpi_card(d, 286, 124, 224, 86, "Energy Savings", "119.7×", "28.8 J vs 3443 J / 1k", GREEN)
        _kpi_card(d, 524, 124, 224, 86, "INT8 + 30% Prune", "11.1 KB", "164.4 KB → 178 µs/flow", BLUE)
        _kpi_card(d, 762, 124, 224, 86, "UNSW Ablation", "42 to 15", "0.4818 Macro-F1 kept", AMBER)
        _kpi_card(d, 1000, 124, 232, 86, "Non-IID Fed-GBDT", "0.4378 F1", "vs 0.2265 linear FedAvg", BLUE)

        cf_p = ROOT / "results/figures/phase2_cloud_vs_fog.png"
        if cf_p.exists():
            cp = _fit_contain(cf_p, 578, 300)
            img.paste(cp, (48, 234))
            d.rectangle([48, 234, 626, 534], outline=BORDER, width=1)
        qp_p = ROOT / "results/figures/phase2_quantization_pareto.png"
        if qp_p.exists():
            qp = _fit_contain(qp_p, 578, 300)
            img.paste(qp, (654, 234))
            d.rectangle([654, 234, 1232, 534], outline=BORDER, width=1)

        d.text((48, 548), "SOC Policies (firewall_policy.json):  zero_miss (τ=0.35 · 99.7% atk)  ·  balanced (τ=0.70)  ·  low_fpr (τ=0.80 · 20.2% FPR)", font=F_MONO_SM, fill=INK2)

    elif kind == "phase2_dp_adv":
        d.text((48, 72), "Phase-2 Privacy & Security: DP-FedAvg/SecAgg & Adversarial Evasion", font=F_SERIF_LG, fill=INK)
        fig_p = ROOT / "public/assets/phase2_dp_adversarial.png"
        if fig_p.exists():
            fp = _fit_contain(fig_p, 1184, 392)
            img.paste(fp, (48, 122))
            d.rectangle([48, 122, 1232, 514], outline=BORDER, width=1)

        d.rectangle([48, 526, 632, 586], fill=BLUE_BG, outline="#AEC5E8", width=1)
        d.text((66, 536), "SecAgg exact cancellation: max error ≤ 2.00e-15 (6 rounds, 4 Non-IID zones)", font=F_MONO_SM, fill=BLUE)
        d.text((66, 558), "ε = 10.0 retains 98.6% accuracy (0.5616 vs 0.5698); ε ≤ 2.0 noise-dominated", font=F_UI_XS, fill=INK)

        d.rectangle([648, 526, 1232, 586], fill=AMBER_BG, outline="#E4D2AD", width=1)
        d.text((666, 536), "ε = 0.20 jitter: LightGBM 0.960→0.385 vs CompactMLP 0.720→0.700", font=F_MONO_SM, fill=AMBER)
        d.text((666, 558), "Honest note: 0.25-step squeezing hurts LightGBM (0.96→0.54); neural tiers only", font=F_UI_XS, fill=INK)

    elif kind == "phase2_soak_hwcost":
        d.text((48, 72), "Phase-2 Endurance Soak, HW-Cost Selection & 5-Seed Stability", font=F_SERIF_LG, fill=INK)
        fig_p = ROOT / "public/assets/phase2_soak_hwcost.png"
        if fig_p.exists():
            fp = _fit_contain(fig_p, 1184, 396)
            img.paste(fp, (48, 122))
            d.rectangle([48, 122, 1232, 518], outline=BORDER, width=1)

        d.rectangle([48, 528, 434, 586], fill=GREEN_BG, outline="#B5DEC0", width=1)
        d.text((64, 538), "10k-Flow Soak Endurance", font=F_MONO_B, fill=GREEN)
        d.text((64, 560), "RSS Δ +0.05 MB · 3 switches · 72%/71% HOLD", font=F_UI_XS, fill=INK)

        d.rectangle([448, 528, 834, 586], fill=BLUE_BG, outline="#AEC5E8", width=1)
        d.text((464, 538), "HW-Cost Top-12 (UNSW-NB15)", font=F_MONO_B, fill=BLUE)
        d.text((464, 560), "α=0.50: −39.9% cost (+53.7% F1/cost)", font=F_UI_XS, fill=INK)

        d.rectangle([848, 528, 1232, 586], fill=SUBTLE, outline=BORDER_STRONG, width=1)
        d.text((864, 538), "5-Seed Stability (95% CI)", font=F_MONO_B, fill=INK)
        d.text((864, 560), "MLP 0.7242 ± 0.0143 · LogReg 0.6843 ± 0.000", font=F_UI_XS, fill=INK2)

    elif kind == "tinyml":
        d.text((48, 72), "Zero-Dependency C99 TinyML Export & Physical-Hardware Scope", font=F_SERIF_LG, fill=INK)
        d.rectangle([48, 130, 668, 378], fill=SUBTLE, outline=BORDER, width=1)
        d.rectangle([48, 130, 668, 134], fill=BLUE)
        d.text((70, 152), "models/phase2/ciciot_mlp_int8.h", font=F_MONO_B, fill=BLUE)
        lines = [
            "Topology:         46 → 64 → 32 → 8  (ReLU + Softmax)",
            "Quantization:     Symmetric INT8 weights + FP32 biases",
            "Magnitude Prune:  30.01% sparsity",
            "Raw Params:       5,664 bytes  (26,763 B C99 header)",
            "Entry Point:      fogids_predict_int8(raw_x, probs_out)",
            "SHA-256 Prefix:   df13ad2cb9fee92f… (manifest signed)",
            "Parity Check:     Re-parsed C arrays match Python (pytest)",
        ]
        ly = 186
        for ln in lines:
            d.text((70, ly), ln, font=F_MONO_SM, fill=INK)
            ly += 26

        d.rectangle([48, 396, 668, 574], fill=AMBER_BG, outline="#E4D2AD", width=1)
        d.text((70, 414), "Honest Physical-Hardware Follow-Ups (Outside Simulation)", font=F_UI_B, fill=AMBER)
        d.text((70, 450), "• Physical Raspberry Pi 4 USB-C wattmeter & thermal throttling curves", font=F_UI_SM, fill=INK2)
        d.text((70, 480), "• Wire-level L2 TCP-flag / IAT sniffing via Npcap + scapy", font=F_UI_SM, fill=INK2)
        d.text((70, 510), "• On-target C99 compilation (gcc / arm-none-eabi-gcc) MAC cycles", font=F_UI_SM, fill=INK2)
        d.text((70, 540), "• No C compiler or physical Pi 4 is attached to this build host", font=F_UI_XS, fill=MUTED)

        p2_cap = CAP_DIR / "demo_09_phase2_lab.png"
        if p2_cap.exists():
            shot = _fit_contain(p2_cap, 534, 300, bg_color=(255, 255, 255))
            img.paste(shot, (698, 130))
            d.rectangle([698, 130, 1232, 430], outline=BORDER_STRONG, width=1)
        d.rectangle([698, 444, 1232, 574], fill=GREEN_BG, outline="#B5DEC0", width=1)
        d.text((720, 464), "Live Web Lab Status (Vercel)", font=F_UI_B, fill=GREEN)
        d.text((720, 496), "11 empirical sub-tabs  ·  6 high-DPI figures", font=F_MONO_SM, fill=INK)
        d.text((720, 522), "C99 TinyML banner live  ·  Interactive simulator", font=F_MONO_SM, fill=INK)
        d.text((720, 546), "Zero console errors  ·  Mobile 390×844 verified", font=F_MONO_SM, fill=GREEN)

    elif kind == "closing":
        d.text((48, 78), "Verification Proof, IEEE Publication & Live Resources", font=F_SERIF_LG, fill=INK)
        _kpi_card(d, 48, 132, 282, 86, "Automated Pytest", "80 / 80 PASS", "27.47s · incl. C99 parity", GREEN)
        _kpi_card(d, 344, 132, 282, 86, "End-to-End Audit", "28 / 28 PASS", "API, CSV, CLI & Streamlit", GREEN)
        _kpi_card(d, 640, 132, 282, 86, "Chrome QA (v2.1)", "0 Errors", "1280×720 & 390×844 mobile", BLUE)
        _kpi_card(d, 936, 132, 296, 86, "Artifact Integrity", "12+4+C99", "SHA-256 manifest signed", AMBER)

        d.rectangle([48, 240, 628, 416], fill=SUBTLE, outline=BORDER, width=1)
        d.rectangle([48, 240, 628, 244], fill=BLUE)
        d.text((70, 264), "IEEE Manuscript Draft Ready", font=F_SERIF_MD, fill=INK)
        d.text((70, 300), "File:  docs/IEEE_Paper_FogIDS_Phase2.pdf", font=F_MONO_SM, fill=BLUE)
        _draw_wrapped(d, 70, 328, "Target venues: IEEE INDICON, ICACCS, and IEEE Internet of Things Journal (final revision after Pi 4 bench logs).", F_UI_SM, INK2, width=60, line_gap=21)
        d.text((70, 384), "Report: results/PHASE2_REPORT.md (Sections 1–11)", font=F_MONO_SM, fill=INK2)

        d.rectangle([652, 240, 1232, 416], fill=SUBTLE, outline=BORDER, width=1)
        d.rectangle([652, 240, 1232, 244], fill=GREEN)
        d.text((674, 264), "Verify Live Right Now", font=F_SERIF_MD, fill=INK)
        d.text((674, 300), "Web Console:  rio-project-smart-city.vercel.app", font=F_MONO_SM, fill=BLUE)
        d.text((674, 326), "OpenAPI: /docs  |  Prometheus: /api/v1/metrics/prometheus", font=F_MONO_SM, fill=INK2)
        d.text((674, 352), "GitHub:  github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-", font=F_MONO_SM, fill=INK2)
        d.text((674, 378), "Local:   START_DEMO.bat  (12 models + psutil sockets)", font=F_MONO_SM, fill=INK2)

        d.rectangle([48, 438, 1232, 574], fill=BLUE_BG, outline="#AEC5E8", width=1)
        d.text((640, 486), "Thank You — Questions & Live Q&A", font=F_SERIF_XL, fill=INK, anchor="mm")
        d.text((640, 538), "Raghunathareddy G R (R23EA094)  ·  Guide: Dr. Supreeth S  ·  REVA University, Bengaluru", font=F_UI, fill=INK2, anchor="mm")

    return img


def _render_capture_slide(cap_name: str, banner: str, section: str, progress: float) -> Image.Image:
    img = Image.new("RGB", (W, H), "#EAECEF")
    d = ImageDraw.Draw(img)
    _draw_chrome(d, section, progress)
    p = CAP_DIR / cap_name
    if p.exists():
        shot = _fit_contain(p, 1184, 514, bg_color=(255, 255, 255))
        img.paste(shot, (48, 58))
        d.rectangle([48, 58, 1232, 572], outline=BORDER_STRONG, width=1)
    d.text((48, 586), banner, font=F_UI_XS, fill=INK2)
    return img


async def _synth_scene(scene: dict) -> Tuple[Path, List[Tuple[float, float, str]]]:
    audio_path = WORK_DIR / f"{scene['id']}.mp3"
    comm = edge_tts.Communicate(scene["narration"], VOICE, rate=RATE)
    bounds: List[Tuple[float, float, str]] = []
    with open(audio_path, "wb") as fp:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                fp.write(chunk["data"])
            elif chunk["type"] == "SentenceBoundary":
                start_s = chunk["offset"] / 1e7
                dur_s = chunk["duration"] / 1e7
                bounds.append((start_s, start_s + dur_s, chunk["text"].strip()))
    return audio_path, bounds


def _probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def _fmt_srt_ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hh, rem = divmod(ms, 3600000)
    mm, rem = divmod(rem, 60000)
    ss, ms = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def _active_caption(bounds: List[Tuple[float, float, str]], t: float) -> str:
    for s, e, txt in bounds:
        if s <= t <= e + 0.15:
            return txt
    return ""


async def build() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

    apng_frames: List[Image.Image] = []
    with Image.open(ROOT / "assets/architecture.png") as im:
        n_f = getattr(im, "n_frames", 1)
        for fi in range(n_f):
            im.seek(fi)
            apng_frames.append(im.convert("RGB").resize((1184, 514), Image.Resampling.LANCZOS))
    print(f"Loaded {len(apng_frames)} APNG frames for Scene 4.")

    concat_lines: List[str] = []
    srt_entries: List[str] = []
    srt_idx = 1
    global_t = 0.0
    n_scenes = len(SCENES)

    for si, scene in enumerate(SCENES):
        print(f"[{si + 1}/{n_scenes}] Synthesizing {scene['id']} ({VOICE})...")
        audio_path, bounds = await _synth_scene(scene)
        audio_dur = _probe_duration(audio_path)
        scene_dur = audio_dur + 0.65

        if not bounds:
            sents = [x.strip() for x in scene["narration"].replace(". ", ".|").split("|") if x.strip()]
            step = audio_dur / max(1, len(sents))
            for k, txt in enumerate(sents):
                bounds.append((k * step, (k + 1) * step, txt))

        display_bounds = _split_caption_chunks(bounds, max_chars=132)
        for s, e, txt in display_bounds:
            srt_entries.append(f"{srt_idx}\n{_fmt_srt_ts(global_t + s)} --> {_fmt_srt_ts(global_t + e)}\n{txt}\n")
            srt_idx += 1

        progress = (si + 1) / float(n_scenes)
        kind = scene["kind"]
        seg_mp4 = WORK_DIR / f"{scene['id']}.mp4"

        base_img = None
        cap_imgs: List[Tuple[Image.Image, str]] = []
        if kind == "capture_sequence":
            for cname, banner in scene["captures"]:
                cap_imgs.append((_render_capture_slide(cname, banner, scene["section"], progress), banner))
        elif kind != "apng":
            base_img = _render_static_slide(scene, progress)

        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-i", str(audio_path),
            "-af", "volume=3dB,alimiter=limit=0.95,apad=pad_dur=0.65",
            "-t", f"{scene_dur:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(seg_mp4),
        ]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert ff.stdin is not None

        total_frames = int(round(scene_dur * FPS))
        last_cap = None
        cached_frame_bytes = None
        cached_apng_idx = -1
        cached_seq_idx = -1

        for fi in range(total_frames):
            t = fi / float(FPS)
            cap = _active_caption(display_bounds, t)
            if kind == "apng":
                ap_idx = int((t / 0.28)) % len(apng_frames)
                if ap_idx != cached_apng_idx or cap != last_cap:
                    canvas = Image.new("RGB", (W, H), BG)
                    cd = ImageDraw.Draw(canvas)
                    _draw_chrome(cd, scene["section"], progress)
                    canvas.paste(apng_frames[ap_idx], (48, 58))
                    cd.rectangle([48, 58, 1232, 572], outline=BORDER_STRONG, width=1)
                    cd.text((48, 586), "Live animated 20-frame APNG cycling FR5 states: 28% FULL → 58% REDUCED → 88% MINIMAL → 72% HOLD", font=F_UI_XS, fill=MUTED)
                    cached_frame_bytes = _overlay_caption(canvas, cap).tobytes()
                    cached_apng_idx = ap_idx
                    last_cap = cap
            elif kind == "capture_sequence":
                seq_idx = min(len(cap_imgs) - 1, int((t / max(0.01, scene_dur)) * len(cap_imgs)))
                if seq_idx != cached_seq_idx or cap != last_cap:
                    cached_frame_bytes = _overlay_caption(cap_imgs[seq_idx][0], cap).tobytes()
                    cached_seq_idx = seq_idx
                    last_cap = cap
            else:
                if cap != last_cap or cached_frame_bytes is None:
                    cached_frame_bytes = _overlay_caption(base_img, cap).tobytes()
                    last_cap = cap

            ff.stdin.write(cached_frame_bytes)

        ff.stdin.close()
        rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed on {scene['id']} (exit {rc})")
        print(f"    -> {seg_mp4.name} ({scene_dur:.1f}s, {seg_mp4.stat().st_size:,} B)")
        concat_lines.append(f"file '{seg_mp4.as_posix()}'")
        global_t += scene_dur

    concat_file = WORK_DIR / "concat.txt"
    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-c", "copy", "-movflags", "+faststart", str(OUT_MP4)],
        check=True,
    )
    OUT_SRT.write_text("\n".join(srt_entries), encoding="utf-8")

    if DOWNLOADS.exists():
        shutil.copy2(OUT_MP4, DOWNLOADS / OUT_MP4.name)
        shutil.copy2(OUT_SRT, DOWNLOADS / OUT_SRT.name)

    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"\n[DONE] Video: {OUT_MP4} ({size_mb:.2f} MB, {global_t:.1f}s / {global_t / 60:.2f} min)")
    print(f"[DONE] Captions: {OUT_SRT} ({srt_idx - 1} subtitle cues)")
    print(f"[DONE] Copied to: {DOWNLOADS / OUT_MP4.name}")


if __name__ == "__main__":
    asyncio.run(build())
