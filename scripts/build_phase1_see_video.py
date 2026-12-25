"""
scripts/build_phase1_see_video.py
=================================
Generates a professional, captioned, narrated 1280x720 H.264 MP4 presentation
video for the Fog-IDS Phase-1 Semester-End Examination (SEE), including:
- Natural American English male neural narration via edge-tts (en-US-AndrewNeural)
- Burned-in exact sentence-synced captions + standalone .srt subtitle file
- Institutional editorial design (Georgia / Segoe UI / Consolas on crisp #FFFFFF / #F6F7F8)
- Animated live APNG playback of assets/architecture.png
- Real live screenshots of https://rio-project-smart-city.vercel.app
- Phase-2 next-semester agenda, early prototypes, and IEEE publication plan

Output:
  docs/Fog_IDS_Phase1_SEE_Demo_Video.mp4
  docs/Fog_IDS_Phase1_SEE_Demo_Video.srt
  (and copies both to C:\\Users\\raghu\\Downloads\\ if accessible)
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
    r"C:\Users\raghu\.gemini\antigravity\brain\e6c55a7f-d959-4479-8ecb-5735457cb430\scratch\video_build"
)
OUT_MP4 = ROOT / "docs" / "Fog_IDS_Phase1_SEE_Demo_Video.mp4"
OUT_SRT = ROOT / "docs" / "Fog_IDS_Phase1_SEE_Demo_Video.srt"
DOWNLOADS = Path(r"C:\Users\raghu\Downloads")

W, H = 1280, 720
FPS = 24
VOICE = "en-US-AndrewNeural"
RATE = "-3%"

FONT_DIR = r"C:\Windows\Fonts"


def _f(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


F_SERIF_XL = _f("georgiab.ttf", 40)
F_SERIF_LG = _f("georgiab.ttf", 30)
F_SERIF_MD = _f("georgiab.ttf", 22)
F_UI_B = _f("segoeuib.ttf", 18)
F_UI = _f("segoeui.ttf", 17)
F_UI_SM = _f("segoeui.ttf", 14)
F_UI_XS = _f("segoeui.ttf", 12)
F_MONO_B = _f("consolab.ttf", 15)
F_MONO = _f("consola.ttf", 14)
F_MONO_SM = _f("consola.ttf", 12)
F_CAP = _f("seguisb.ttf", 21)

# Institutional Editorial Palette (matches the live website)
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


# ---------------------------------------------------------------------------
# Slide / Scene Definitions
# ---------------------------------------------------------------------------
SCENES = [
    {
        "id": "01_title",
        "section": "Phase-1 SEE Presentation",
        "kind": "title",
        "narration": (
            "Hello everyone, and welcome to the Phase One Semester-End Examination presentation for Fog-IDS: "
            "a Resource-Aware, Multi-Class Intrusion Detection System designed for Smart City fog computing nodes. "
            "Presented by Raghunathareddy G R, SRN R23EA094, under the guidance of Dr. Supreeth S at the Center for "
            "Emerging Computing Technologies, REVA University. "
            "This work directly aligns with United Nations Sustainable Development Goal 9 for resilient infrastructure "
            "and Goal 7 for clean, energy-efficient computing. "
            "In the next few minutes, I will walk through Phase One completely, demonstrate the live production "
            "application, and close with our Phase Two agenda and publication roadmap."
        ),
    },
    {
        "id": "02_problem",
        "section": "01 · Problem Statement",
        "kind": "problem",
        "narration": (
            "Smart cities connect traffic cameras, water and power SCADA controllers, transit V2X hubs, and streetlight "
            "sensor meshes right at the network edge. "
            "Traditional cloud-only intrusion detection sends every flow across wide-area backhaul links, incurring "
            "over one hundred fifty milliseconds of round-trip latency and becoming a single point of failure during "
            "volumetric DDoS attacks. "
            "Conversely, running heavy machine learning models directly on constrained fog gateways saturates CPU and "
            "memory, while standard imbalanced datasets starve rare threats like web injection and brute-force logins. "
            "Fog-IDS solves all three bottlenecks locally at the edge."
        ),
    },
    {
        "id": "03_data",
        "section": "02 · Dataset & Methodology",
        "kind": "data",
        "narration": (
            "Phase One is built on genuine real-world network captures from the CICIoT2023 dataset: "
            "two hundred seventy-seven thousand, three hundred sixty-nine balanced flows across forty-six NetFlow features, "
            "covering eight macro categories and thirty-four fine-grained attack labels. "
            "To avoid artificial benchmark inflation, we eliminated packet leakage using session-aware burst partitioning: "
            "one hundred fifty-two thousand, five hundred twenty-five training flows and one hundred twenty-four thousand, "
            "eight hundred forty-four completely held-out test flows. "
            "We also applied inverse-frequency cost-sensitive loss weighting so rare web and brute-force attacks are "
            "actively detected rather than ignored."
        ),
    },
    {
        "id": "04_arch_apng",
        "section": "03 · System Architecture",
        "kind": "apng",
        "narration": (
            "Here is the live animated end-to-end architecture across five engineering planes. "
            "Incoming IoT telemetry passes through strict NaN and infinity sanitization and StandardScaler alignment, "
            "followed by a SHA-256 integrity gate covering twelve Phase One models and four Phase Two artifacts. "
            "At the center sits our FR5 Hysteresis Controller. Watch how it adapts automatically as CPU load changes: "
            "under twenty-eight percent it runs LightGBM in the FULL tier; at fifty-eight percent it shifts to CompactMLP; "
            "at eighty-eight percent it sheds load to Logistic Regression; and at seventy-two percent it holds inside the "
            "five percent deadband to prevent tier flapping. "
            "Downstream planes handle local explainability, policy gating, rotating SIEM logs, and exportable firewall rules."
        ),
    },
    {
        "id": "05_benchmarks",
        "section": "04 · Phase-1 Results",
        "kind": "benchmarks",
        "narration": (
            "Across our held-out test set, LightGBM achieved ninety-eight point zero three percent binary accuracy, "
            "ninety-six point seven four percent eight-class accuracy with zero point eight zero nine nine Macro-F1, "
            "and ninety-five point seven nine percent thirty-four-class accuracy. "
            "Cost-sensitive weighting lifted rare Web-Based attack recall to eighty-four percent and Brute Force recall "
            "to seventy-three point four percent. "
            "Equally important is our single-row streaming latency discovery. Random Forest appears fast in large batches, "
            "but row-by-row inference takes thirty-three point eight milliseconds, making it unviable at line rate. "
            "By contrast, CompactMLP executes in one hundred thirty-two microseconds in just one hundred thirty-five kilobytes, "
            "and Logistic Regression runs in seventy-eight point six microseconds in five point three kilobytes."
        ),
    },
    {
        "id": "06_fr5_ops",
        "section": "05 · FR5, XAI & Hardening",
        "kind": "fr5_ops",
        "narration": (
            "Phase One delivers far more than standalone model notebooks. "
            "The FR5 controller enforces asymmetric forty-five and seventy-five percent CPU thresholds with a five percent "
            "downward deadband and a one-second dwell lock. "
            "Every prediction can include top-five local feature attributions showing whether a signal supports an attack "
            "or benign traffic. "
            "Production hardening includes SHA-256 verification before deserialization, rotating RFC3339 JSONL audit logs, "
            "per-IP rate limiting with HTTP 429 protection, live Prometheus metrics, optional API key authentication, "
            "a live software firewall ACL API, and seventy-three passing automated pytest checks."
        ),
    },
    {
        "id": "07_demo_flow",
        "section": "06 · Live Demo — Working Flow",
        "kind": "capture_sequence",
        "captures": [("demo_01_working_flow.png", "Working Flow tab — 6-stage live API execution (FULL tier, LightGBM, XAI, Policy, Fog vs Cloud)")],
        "narration": (
            "Now let us walk through the live deployed production console at rio-project-smart-city dot vercel dot app. "
            "Starting on the Working Flow landing page, clicking Run End-to-End Flow executes six live HTTP calls in sequence: "
            "ingesting a real forty-six-feature CICIoT2023 vector, evaluating FR5 hysteresis, running real LightGBM inference "
            "with ninety-nine point eight nine percent confidence, computing top local XAI attribution, applying the Phase Two "
            "SOC threshold policy, and reporting the measured thirty-seven point five three times speedup over cloud WAN inspection."
        ),
    },
    {
        "id": "08_demo_fleet",
        "section": "06 · Live Demo — Fleet & MLOps",
        "kind": "capture_sequence",
        "captures": [("demo_02_fleet_mlops.png", "Fleet & MLOps tab — 4 Smart City fog gateways, live ACL blocking, PSI drift guard, stress benchmark")],
        "narration": (
            "In the Fleet and MLOps command center, four heterogeneous smart city gateways process real CICIoT2023 flows "
            "simultaneously with independent FR5 state machines: Traffic Cameras on LightGBM, Water and Power SCADA on CompactMLP, "
            "Transit V2X on Logistic Regression, and Streetlight Mesh holding in minimal mode. "
            "Right below, the live burst stress benchmark measures over two thousand two hundred flows per second on pure-Python "
            "serverless, while the rolling drift monitor tracks real p50, p95, and p99 tail latencies, entropy, and PSI shift."
        ),
    },
    {
        "id": "09_demo_core",
        "section": "06 · Live Demo — Monitor, FR5 & XAI",
        "kind": "capture_sequence",
        "captures": [
            ("demo_03_traffic_monitor.png", "Traffic Monitor — real CICIoT2023 test flow stream with ground-truth matching & live ACL badges"),
            ("demo_04_tier_fr5.png", "Tier Control (FR5) — Pareto frontier bubble chart, live 20→60→90→72→35% sweep & enclosure reference"),
            ("demo_05_inspector_xai.png", "Flow Inspector — custom JSON/CSV input, optional src_ip ACL check, Top-5 XAI & class probabilities"),
        ],
        "narration": (
            "Next are the three core Phase One operational views. "
            "Traffic Monitor replays real held-out CICIoT2023 rows against live models with exact ground-truth verification and "
            "active software ACL blocking badges; locally, Start Demo also scans live host OS sockets via psutil. "
            "Tier Control runs the full twenty, sixty, ninety, seventy-two, thirty-five percent hysteresis sweep showing zero flapping "
            "against the Pareto latency chart. "
            "And Flow Inspector supports presets, interactive sliders, or arbitrary pasted JSON and CSV rows with live "
            "feature attribution explanations."
        ),
    },
    {
        "id": "10_demo_ops",
        "section": "06 · Live Demo — Forensics, ACL & Architecture",
        "kind": "capture_sequence",
        "captures": [
            ("demo_06_csv_forensics.png", "CSV Forensics — real 200-flow CICIoT2023 batch scan, throughput & class distribution chart"),
            ("demo_07_firewall_siem.png", "Firewall & SIEM — enforced software ACL CRUD rules, iptables/Suricata exports & RFC3339 logs"),
            ("demo_08_architecture_svg.png", "Architecture — interactive 5-plane live flow tracer and embedded 1280x720 animated APNG"),
        ],
        "narration": (
            "Finally, CSV Forensics scans full forty-six-column capture files in one click and exports JSON or printable audit reports. "
            "Firewall and SIEM synchronizes live CIDR and threat-vector rules directly with the API and exports ready-to-use "
            "iptables and Suricata rulesets alongside rotating alert logs. "
            "And the Architecture tab combines an interactive five-plane SVG flow tracer with the full animated diagram."
        ),
    },
    {
        "id": "11_phase2_agenda",
        "section": "07 · Phase-2 Agenda & Early Progress",
        "kind": "phase2",
        "narration": (
            "Looking ahead to next semester, our Phase Two agenda focuses on cross-dataset generalization, aggressive model "
            "compression, federated edge privacy, and hardware-constrained benchmarking. "
            "We have already completed early working prototypes to de-risk Phase Two: cross-dataset validation on eighty-two "
            "thousand, three hundred thirty-two unseen UNSW-NB15 flows; feature ablation from forty-two down to fifteen features "
            "retaining zero point four eight one eight Macro-F1; thirty percent pruning plus INT8 quantization shrinking the MLP "
            "from one hundred sixty-four kilobytes down to eleven point one kilobytes; non-IID federated gradient boosting reaching "
            "zero point four three seven eight F1 versus zero point two two six five for linear FedAvg; and a two-hundred-fifty-six "
            "megabyte fog simulation demonstrating thirty-seven point five times faster mean latency and one hundred nineteen "
            "point seven times lower energy per thousand flows than a cloud baseline. "
            "Remaining Phase Two tasks include physical Raspberry Pi 4 thermal and power validation, live Npcap wire-level "
            "feature extraction, and multi-day adversarial soak testing."
        ),
    },
    {
        "id": "12_publication_closing",
        "section": "08 · Publication Plan & Closing",
        "kind": "closing",
        "narration": (
            "For our research publication milestone, a complete IEEE-format manuscript draft titled "
            "Fog-IDS Phase Two is already compiled and ready for refinement once physical Raspberry Pi 4 measurements are "
            "added next semester. "
            "Our target submission tracks are peer-reviewed IEEE and Scopus venues such as IEEE INDICON, ICACCS, and IEEE "
            "Internet of Things Journal, supported by open reproducible code, SHA-256 signed artifacts, and public live APIs. "
            "You can explore the live console right now at rio-project-smart-city dot vercel dot app, or inspect the source "
            "repository on GitHub. "
            "Thank you for your time and attention. I am happy to answer any questions."
        ),
    },
]


# ---------------------------------------------------------------------------
# Drawing Helpers
# ---------------------------------------------------------------------------
def _draw_chrome(d: ImageDraw.ImageDraw, section: str, progress: float):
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
    """Split long spoken sentences into timed 2-line caption chunks so zero words get clipped."""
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
    lines = textwrap.wrap(text, width=78)[:2]
    bar_h = 34 + len(lines) * 26
    y0 = H - bar_h
    d.rectangle([0, y0, W, H], fill=(23, 25, 28, 226))
    d.line([(0, y0), (W, y0)], fill=(0, 71, 179, 255), width=2)
    cy = y0 + 16
    for ln in lines:
        d.text((W // 2, cy + 12), ln, font=F_CAP, fill=(255, 255, 255, 255), anchor="mm")
        cy += 26
    return Image.alpha_composite(out, overlay).convert("RGB")


def _draw_wrapped(d, x, y, text, font, fill, width=52, line_gap=26):
    for ln in textwrap.wrap(text, width=width):
        d.text((x, y), ln, font=font, fill=fill)
        y += line_gap
    return y


def _render_static_slide(scene: dict, progress: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    kind = scene["kind"]
    _draw_chrome(d, scene["section"], progress)

    if kind == "title":
        # Left editorial text, right crisp photo
        d.text((48, 128), "PHASE-1 SEMESTER-END EXAMINATION  ·  2026–27", font=F_MONO_SM, fill=BLUE)
        y = _draw_wrapped(d, 48, 162, "Fog-IDS: Resource-Aware Multi-Class Intrusion Detection for Smart City Fog Nodes", F_SERIF_XL, INK, width=28, line_gap=48)
        d.line([(48, y + 18), (180, y + 18)], fill=BLUE, width=3)
        d.text((48, y + 38), "Raghunathareddy G R  (SRN: R23EA094)", font=F_UI_B, fill=INK)
        d.text((48, y + 66), "Guide: Dr. Supreeth S  ·  CECT, REVA University", font=F_UI, fill=INK2)
        d.text((48, y + 96), "Aligned with UN SDG 9 (Infrastructure) & SDG 7 (Clean Energy)", font=F_UI_SM, fill=MUTED)
        d.text((48, y + 128), "Live: rio-project-smart-city.vercel.app", font=F_MONO_B, fill=BLUE)

        ph = _fit_photo(ROOT / "assets/images/smart_city_traffic.jpg", 470, 264)
        img.paste(ph, (760, 146))
        d.rectangle([760, 146, 1230, 410], outline=BORDER_STRONG, width=1)
        d.text((760, 420), "Smart city intersection camera & IoT gantry (reference context)", font=F_UI_XS, fill=MUTED)

        # SDG badge strip
        sdg_p = ROOT / "assets/sdg9_and_sdg7.png"
        if sdg_p.exists():
            sdg = _fit_contain(sdg_p, 210, 90)
            img.paste(sdg, (760, 456))
        d.text((990, 476), "Phase-1 Complete  +  Live Demo", font=F_MONO_B, fill=GREEN)
        d.text((990, 502), "Phase-2 Agenda & IEEE Draft", font=F_MONO_SM, fill=MUTED)

    elif kind == "problem":
        d.text((48, 78), "Why Cloud-Only IoT Security Fails at the Urban Edge", font=F_SERIF_LG, fill=INK)
        cards = [
            ("1. Cloud Backhaul Latency", "> 150 ms RTT", "Sending raw smart-city flows to remote data centers misses real-time attack windows and breaks during DDoS congestion.", RED),
            ("2. Fog Node Exhaustion", "256 MB – 1 GB RAM", "Running heavy ensembles like Random Forest saturates single-core ARM gateways under bursty IoT traffic spikes.", AMBER),
            ("3. Rare-Class Starvation", "< 0.5% Flow Share", "Standard imbalanced accuracy hides stealthy Web-Based injections and credential Brute-Force attacks behind DDoS floods.", BLUE),
        ]
        cy = 148
        for title, metric, body, col in cards:
            d.rectangle([48, cy, 742, cy + 124], fill=SUBTLE, outline=BORDER, width=1)
            d.rectangle([48, cy, 53, cy + 124], fill=col)
            d.text((72, cy + 16), title, font=F_UI_B, fill=INK)
            d.text((722, cy + 18), metric, font=F_MONO_B, fill=col, anchor="ra")
            _draw_wrapped(d, 72, cy + 50, body, F_UI_SM, INK2, width=70, line_gap=21)
            cy += 142
        ph = _fit_photo(ROOT / "assets/images/fog_edge_gateway.jpg", 456, 256)
        img.paste(ph, (776, 152))
        d.rectangle([776, 152, 1232, 408], outline=BORDER_STRONG, width=1)
        d.text((776, 418), "DIN-rail industrial edge fog gateway enclosure & PoE switch", font=F_UI_XS, fill=MUTED)
        d.rectangle([776, 448, 1232, 574], fill=BLUE_BG, outline="#AEC5E8", width=1)
        d.text((796, 466), "Fog-IDS Design Goal", font=F_MONO_B, fill=BLUE)
        _draw_wrapped(d, 796, 496, "Detect attacks locally in < 1 ms, adapt models automatically to CPU load, and restore rare-class recall.", F_UI_SM, INK, width=48, line_gap=22)

    elif kind == "data":
        d.text((48, 78), "Real CICIoT2023 Dataset & Leakage-Free Pipeline", font=F_SERIF_LG, fill=INK)
        stats = [
            ("277,369", "Balanced real flows"),
            ("152,525", "Train split (disjoint)"),
            ("124,844", "Held-out test split"),
            ("46 Features", "21 flags · 25 cont."),
        ]
        sx = 48
        for val, lbl in stats:
            d.rectangle([sx, 134, sx + 280, 212], fill=SUBTLE, outline=BORDER, width=1)
            d.text((sx + 18, 150), val, font=F_SERIF_MD, fill=BLUE)
            d.text((sx + 18, 182), lbl, font=F_UI_SM, fill=MUTED)
            sx += 296
        leak_p = ROOT / "results/figures/leakage_effect.png"
        if leak_p.exists():
            lc = _fit_contain(leak_p, 620, 326)
            img.paste(lc, (48, 240))
            d.rectangle([48, 240, 668, 566], outline=BORDER, width=1)
        d.rectangle([700, 240, 1232, 566], fill=SUBTLE, outline=BORDER, width=1)
        d.text((726, 260), "Pipeline Safeguards", font=F_SERIF_MD, fill=INK)
        pts = [
            "1. Session-Aware Burst Split (RQ1)\n    Zero cross-split packet leakage from identical attack bursts.",
            "2. Strict Sanitization (src/schema.py)\n    NaN / +Inf / -Inf clamped to 0.0 prior to StandardScaler.",
            "3. Cost-Sensitive Loss Weighting (RQ2)\n    w_c = N / (K · N_c) restores Web & Brute-Force recall.",
            "4. Multi-Granularity Scope\n    Binary (2-cls), Macro (8-cls), Fine-Grained (34-cls).",
            "5. Verified Real Replay Sample\n    200 stratified test rows bundled (0/200 parity mismatch).",
        ]
        py = 304
        for pt in pts:
            for j, ln in enumerate(pt.split("\n")):
                d.text((726, py), ln, font=F_UI_B if j == 0 else F_UI_SM, fill=INK if j == 0 else INK2)
                py += 22
            py += 8

    elif kind == "benchmarks":
        d.text((48, 78), "Phase-1 Benchmarks & Single-Row Latency Discovery", font=F_SERIF_LG, fill=INK)
        # Compact crisp benchmark table on left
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
        ry = 136
        for ri, row in enumerate(rows):
            rh = 36
            fill = "#EAECEF" if ri == 0 else (GREEN_BG if ri == 2 else (BLUE_BG if ri == 3 else (AMBER_BG if ri == 4 else BG)))
            d.rectangle([48, ry, 672, ry + rh], fill=fill, outline=BORDER, width=1)
            for ci, val in enumerate(row):
                fnt = F_UI_SM if ri == 0 else F_MONO_SM
                col = INK if ri == 0 else (RED if ri == 5 and ci == 4 else INK2)
                d.text((col_x[ci] + 8, ry + rh // 2), val, font=fnt, fill=col, anchor="lm")
            ry += rh

        # Rare class callout box
        d.rectangle([48, 412, 672, 558], fill=SUBTLE, outline=BORDER, width=1)
        d.text((68, 428), "Minority Class Recall Restored (LightGBM 8-Class)", font=F_UI_B, fill=INK)
        d.text((68, 464), "Web-Based (Rare):     84.0% Recall  (626 test flows)", font=F_MONO_B, fill=GREEN)
        d.text((68, 494), "Brute Force (Rare):   73.4% Recall  (319 test flows)", font=F_MONO_B, fill=GREEN)
        d.text((68, 524), "RandomForest N=1:     33.8 ms  (256× slower than CompactMLP!)", font=F_MONO_SM, fill=RED)

        lat_p = ROOT / "docs/figures/see_size_vs_latency_clean.png"
        if lat_p.exists():
            lp = _fit_contain(lat_p, 534, 422)
            img.paste(lp, (698, 136))
            d.rectangle([698, 136, 1232, 558], outline=BORDER, width=1)

    elif kind == "fr5_ops":
        d.text((48, 78), "FR5 Hysteresis Control, Local XAI & Security Hardening", font=F_SERIF_LG, fill=INK)
        blocks = [
            ("FR5 Asymmetric Hysteresis", [
                "FULL (LightGBM): CPU < 45%",
                "REDUCED (CompactMLP): 45% – 75%",
                "MINIMAL (LogReg): CPU ≥ 75%",
                "Deadband ΔH = 5% (down ≤ 40 / 70%)",
                "Dwell lock τ = 1.0 s prevents flapping",
            ], BLUE, 48, 144),
            ("Explainable AI (Local XAI)", [
                "Top-5 per-flow feature attributions",
                "Zero external SaaS calls",
                "Attack → 'Attack Support' labels",
                "Benign → 'Benign Support' labels",
                "Exact parity: local API & Vercel",
            ], GREEN, 452, 144),
            ("Production Security & Ops", [
                "SHA-256 gate: 12 + 4 signed models",
                "Rotating RFC3339 JSONL SIEM logs",
                "Rate limiting (429), HSTS, X-Request-ID",
                "Live software ACL API (/firewall/rules)",
                "Prometheus 0.0.4 + 73/73 pytest green",
            ], AMBER, 856, 144),
        ]
        for title, items, col, bx, by in blocks:
            d.rectangle([bx, by, bx + 376, by + 270], fill=SUBTLE, outline=BORDER, width=1)
            d.rectangle([bx, by, bx + 376, by + 4], fill=col)
            d.text((bx + 20, by + 24), title, font=F_UI_B, fill=INK)
            iy = by + 64
            for ln in items:
                d.ellipse([bx + 22, iy + 6, bx + 28, iy + 12], fill=col)
                d.text((bx + 38, iy), ln, font=F_UI_SM, fill=INK2)
                iy += 36

        d.rectangle([48, 444, 1232, 558], fill=BG, outline=BORDER_STRONG, width=1)
        d.text((70, 464), "Dual Runtime Deployment", font=F_SERIF_MD, fill=INK)
        d.text((70, 502), "Cloud (Vercel v2.1.0):   https://rio-project-smart-city.vercel.app   (6 pure-Python ML models, 10 tabs, zero cold-fail)", font=F_MONO_SM, fill=BLUE)
        d.text((70, 526), "Local (START_DEMO.bat):  http://127.0.0.1:8000   (All 12 models, 34-class, RandomForest, live psutil OS sockets & fog sim)", font=F_MONO_SM, fill=INK2)

    elif kind == "phase2":
        d.text((48, 78), "Next Semester / Phase-2 Agenda & Completed Early Prototypes", font=F_SERIF_LG, fill=INK)
        p2_rows = [
            ("Workstream", "Verified Early Result", "Next-Sem Task"),
            ("UNSW-NB15 Generalization", "82,332 unseen flows", "Live campus PCAP test"),
            ("Feature Selection Ablation", "42→15 feats (0.4818 F1)", "Hardware-cost weighting"),
            ("INT8 + 30% Pruning", "164.4→11.1 KB (178 µs)", "Deploy on Cortex-A72"),
            ("Non-IID Federated Fog", "GBDT 0.438 vs Avg 0.227", "Secure agg & DP noise"),
            ("256 MB Fog vs Cloud Sim", "37.5× lat · 119.7× energy", "Pi 4 wattmeter study"),
            ("SOC Threshold Policies", "τ=0.35 / 0.70 / 0.80 API", "Adversarial soak test"),
        ]
        cx = [48, 252, 488, 690]
        ry = 136
        for ri, row in enumerate(p2_rows):
            rh = 40
            fill = "#EAECEF" if ri == 0 else (GREEN_BG if ri == 5 else BG)
            d.rectangle([48, ry, 690, ry + rh], fill=fill, outline=BORDER, width=1)
            for ci, val in enumerate(row):
                fnt = F_UI_SM if ri == 0 else (F_MONO_SM if ci == 1 else F_UI_XS)
                d.text((cx[ci] + 8, ry + rh // 2), val, font=fnt, fill=INK if ri == 0 else INK2, anchor="lm")
            ry += rh

        d.rectangle([48, 434, 690, 558], fill=AMBER_BG, outline="#E4D2AD", width=1)
        d.text((68, 452), "Remaining Hardware Tasks for Phase-2 Sign-Off", font=F_UI_B, fill=AMBER)
        d.text((68, 484), "• Flash INT8 models to physical Raspberry Pi 4 (1.5 GHz, thermal log)", font=F_UI_SM, fill=INK2)
        d.text((68, 509), "• Enable Npcap + scapy for wire-level L2 TCP-flag / IAT extraction", font=F_UI_SM, fill=INK2)
        d.text((68, 534), "• Benchmark live power draw (USB meter) vs. Cloud WAN baseline", font=F_UI_SM, fill=INK2)

        cf_p = ROOT / "results/figures/phase2_cloud_vs_fog.png"
        if cf_p.exists():
            cp = _fit_contain(cf_p, 520, 206)
            img.paste(cp, (712, 136))
            d.rectangle([712, 136, 1232, 342], outline=BORDER, width=1)
        qp_p = ROOT / "results/figures/phase2_quantization_pareto.png"
        if qp_p.exists():
            qp = _fit_contain(qp_p, 520, 206)
            img.paste(qp, (712, 352))
            d.rectangle([712, 352, 1232, 558], outline=BORDER, width=1)

    elif kind == "closing":
        d.text((48, 86), "Publication Roadmap & Live Project Resources", font=F_SERIF_LG, fill=INK)
        d.rectangle([48, 148, 636, 378], fill=SUBTLE, outline=BORDER, width=1)
        d.rectangle([48, 148, 636, 152], fill=BLUE)
        d.text((70, 174), "IEEE Manuscript Draft Ready", font=F_SERIF_MD, fill=INK)
        d.text((70, 212), "File:  docs/IEEE_Paper_FogIDS_Phase2.pdf", font=F_MONO_SM, fill=BLUE)
        _draw_wrapped(d, 70, 242, "Target venues: IEEE INDICON, ICACCS, and IEEE Internet of Things Journal (Scopus / IEEE Xplore).", F_UI_SM, INK2, width=60, line_gap=22)
        d.text((70, 304), "• Finalize physical ARM Pi 4 measurements", font=F_UI_SM, fill=INK2)
        d.text((70, 330), "• Submit camera-ready draft with reproducible artifacts", font=F_UI_SM, fill=INK2)

        d.rectangle([668, 148, 1232, 378], fill=SUBTLE, outline=BORDER, width=1)
        d.rectangle([668, 148, 1232, 152], fill=GREEN)
        d.text((690, 174), "Verify Live Right Now", font=F_SERIF_MD, fill=INK)
        d.text((690, 214), "Web Console:  rio-project-smart-city.vercel.app", font=F_MONO_SM, fill=BLUE)
        d.text((690, 244), "OpenAPI Docs: /docs   |   Prometheus: /api/v1/metrics/prometheus", font=F_MONO_SM, fill=INK2)
        d.text((690, 274), "GitHub Repo:  github.com/Raghunath2604/RIO_PROJECT-SMART_CITY-", font=F_MONO_SM, fill=INK2)
        d.text((690, 304), "Local Mode:   START_DEMO.bat  (12 models + psutil sockets)", font=F_MONO_SM, fill=INK2)
        d.text((690, 334), "Tests & Hash: 73/73 pytest  |  12+4 SHA-256 valid", font=F_MONO_SM, fill=GREEN)

        d.rectangle([48, 412, 1232, 558], fill=BLUE_BG, outline="#AEC5E8", width=1)
        d.text((640, 458), "Thank You — Questions & Live Q&A", font=F_SERIF_XL, fill=INK, anchor="mm")
        d.text((640, 514), "Raghunathareddy G R (R23EA094)  ·  Guide: Dr. Supreeth S  ·  REVA University, Bengaluru", font=F_UI, fill=INK2, anchor="mm")

    return img


def _render_capture_slide(cap_name: str, banner: str, section: str, progress: float) -> Image.Image:
    img = Image.new("RGB", (W, H), "#EAECEF")
    d = ImageDraw.Draw(img)
    _draw_chrome(d, section, progress)
    p = CAP_DIR / cap_name
    if p.exists():
        shot = _fit_contain(p, 1184, 520, bg_color=(255, 255, 255))
        img.paste(shot, (48, 60))
        d.rectangle([48, 60, 1232, 580], outline=BORDER_STRONG, width=1)
    d.text((48, 594), banner, font=F_UI_XS, fill=INK2)
    return img


# ---------------------------------------------------------------------------
# Edge-TTS Synthesis with SentenceBoundary Timestamps
# ---------------------------------------------------------------------------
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


async def build():
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

    # Pre-extract all 20 frames of animated architecture APNG for live playback in Scene 4!
    apng_frames: List[Image.Image] = []
    apng_path = ROOT / "assets/architecture.png"
    with Image.open(apng_path) as im:
        n_f = getattr(im, "n_frames", 1)
        for fi in range(n_f):
            im.seek(fi)
            apng_frames.append(im.convert("RGB").resize((1184, 520), Image.Resampling.LANCZOS))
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
        # Small breath padding after narration ends
        scene_dur = audio_dur + 0.65

        # Fallback if a voice omits SentenceBoundary
        if not bounds:
            sents = [x.strip() for x in scene["narration"].replace(". ", ".|").split("|") if x.strip()]
            step = audio_dur / max(1, len(sents))
            for k, txt in enumerate(sents):
                bounds.append((k * step, (k + 1) * step, txt))

        display_bounds = _split_caption_chunks(bounds, max_chars=128)
        for s, e, txt in display_bounds:
            srt_entries.append(f"{srt_idx}\n{_fmt_srt_ts(global_t + s)} --> {_fmt_srt_ts(global_t + e)}\n{txt}\n")
            srt_idx += 1

        progress = (si + 1) / float(n_scenes)
        kind = scene["kind"]
        seg_mp4 = WORK_DIR / f"{scene['id']}.mp4"

        # Pre-render base image(s) for speed
        base_img = None
        cap_imgs: List[Tuple[Image.Image, str]] = []
        if kind == "capture_sequence":
            for cname, banner in scene["captures"]:
                cap_imgs.append((_render_capture_slide(cname, banner, scene["section"], progress), banner))
        elif kind != "apng":
            base_img = _render_static_slide(scene, progress)

        # Pipe raw RGB24 frames directly into ffmpeg with synced AAC audio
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
                # Cycle full 20-frame APNG smoothly ~ every 5.6s
                ap_idx = int((t / 0.28)) % len(apng_frames)
                if ap_idx != cached_apng_idx or cap != last_cap:
                    canvas = Image.new("RGB", (W, H), BG)
                    cd = ImageDraw.Draw(canvas)
                    _draw_chrome(cd, scene["section"], progress)
                    canvas.paste(apng_frames[ap_idx], (48, 60))
                    cd.rectangle([48, 60, 1232, 580], outline=BORDER_STRONG, width=1)
                    cd.text((48, 594), "Live animated 20-frame APNG cycling FR5 states: 28% FULL → 58% REDUCED → 88% MINIMAL → 72% HOLD", font=F_UI_XS, fill=MUTED)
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

    # Concatenate all scenes cleanly
    concat_file = WORK_DIR / "concat.txt"
    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-c", "copy", "-movflags", "+faststart", str(OUT_MP4)],
        check=True,
    )
    OUT_SRT.write_text("\n".join(srt_entries), encoding="utf-8")

    # Also copy to Downloads for easy presentation access
    if DOWNLOADS.exists():
        shutil.copy2(OUT_MP4, DOWNLOADS / OUT_MP4.name)
        shutil.copy2(OUT_SRT, DOWNLOADS / OUT_SRT.name)

    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"\n[DONE] Video: {OUT_MP4} ({size_mb:.2f} MB, {global_t:.1f}s / {global_t/60:.2f} min)")
    print(f"[DONE] Captions: {OUT_SRT} ({srt_idx - 1} subtitle cues)")
    print(f"[DONE] Copied to: {DOWNLOADS / OUT_MP4.name}")


if __name__ == "__main__":
    asyncio.run(build())
