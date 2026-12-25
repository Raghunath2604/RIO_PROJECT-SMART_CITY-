"""
scripts/generate_dynamic_architecture.py
========================================
Generates a crisp, publication-grade, TRUE ANIMATED PNG (APNG) architecture
diagram for Fog-IDS at `assets/architecture.png` and `public/assets/architecture.png`.

Features:
- Supersampled 3200x1800 -> 1600x900 LANCZOS rendering with Segoe UI & Consolas.
- Accurate Phase-1 (CICIoT2023 46-D, 8-class consistent metrics, FR5 hysteresis)
  AND Phase-2 (UNSW-NB15 82,332 flows, Feature Selection, INT8+30% Prune,
  Non-IID Fed-GBDT, SOC Policies, 256 MB Fog Sim vs Cloud WAN) architecture.
- Animated multi-state loop (4 states × 8 frames = 32 frames):
    1) CPU 28% -> FULL Tier (LightGBM, 96.74%, 1.88 ms)
    2) CPU 58% -> REDUCED Tier (CompactMLP, 83.38%, 132.1 µs)
    3) CPU 88% -> MINIMAL Tier (LogReg, 76.99%, 78.6 µs)
    4) CPU 72% -> HOLD MINIMAL (ΔH=5% deadband prevents flapping)
  with moving packet pulses traveling cleanly along orthogonal bus connectors.
- Frame 0 is a complete, static-readable PNG for Word/PDF/PPTX viewers.
"""

from __future__ import annotations

import os
from typing import Tuple

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
OUT_W, OUT_H = 1280, 720
SS = 2  # 2x supersampling for razor-sharp text and curves
CW, CH = W * SS, H * SS

FONT_DIR = r"C:\Windows\Fonts"


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size * SS)


F_BADGE = _font("segoeuib.ttf", 11)
F_TITLE = _font("segoeuib.ttf", 22)
F_SUB = _font("segoeui.ttf", 12)
F_META_B = _font("segoeuib.ttf", 11)
F_META = _font("consola.ttf", 10)
F_COL_TAG = _font("consolab.ttf", 10)
F_COL_H = _font("segoeuib.ttf", 13)
F_COL_S = _font("segoeui.ttf", 10)
F_CARD_T = _font("segoeuib.ttf", 12)
F_CARD_S = _font("segoeui.ttf", 10)
F_MONO = _font("consola.ttf", 10)
F_MONO_B = _font("consolab.ttf", 10)
F_PILL = _font("consolab.ttf", 9)
F_STATE = _font("consolab.ttf", 11)
F_FOOT = _font("segoeui.ttf", 10)

# Institutional IEEE / Enterprise Light Palette (Zero dark-navy/cyan clichés)
BG = "#F7F8FA"
HEADER_BG = "#FFFFFF"
HEADER_BORDER = "#DFE2E6"
PANEL_BG = "#FFFFFF"
PANEL_BORDER = "#D4D7DD"
CARD_BG = "#F9FAFB"
CARD_BORDER = "#DFE2E6"
INK = "#18181B"
INK2 = "#3F4652"
MUTED = "#656D78"

# Restrained Semantic Accents
COBALT = "#0052CC"
COBALT_BG = "#F0F5FF"
EMERALD = "#166534"
EMERALD_BG = "#F6FBF7"
AMBER = "#92400E"
AMBER_BG = "#FDFAF3"
CRIMSON = "#991B1B"
CRIMSON_BG = "#FDF6F6"
SLATE_LINE = "#656D78"
CYAN_ACCENT = "#3F4652"
CYAN_BG = "#F4F5F7"


def rbox(d: ImageDraw.ImageDraw, xy, r: int, fill, outline=None, width: int = 1):
    x1, y1, x2, y2 = [v * SS for v in xy]
    d.rounded_rectangle([x1, y1, x2, y2], radius=r * SS, fill=fill, outline=outline, width=width * SS)


def line(d: ImageDraw.ImageDraw, p1, p2, color, width: int = 2):
    d.line([p1[0] * SS, p1[1] * SS, p2[0] * SS, p2[1] * SS], fill=color, width=width * SS)


def text(d: ImageDraw.ImageDraw, xy, s: str, font, fill, anchor: str = "la"):
    d.text((xy[0] * SS, xy[1] * SS), s, font=font, fill=fill, anchor=anchor)


def arrow_head(d: ImageDraw.ImageDraw, tip, direction: str, color, size: int = 6):
    x, y = tip[0] * SS, tip[1] * SS
    s = size * SS
    if direction == "right":
        pts = [(x, y), (x - s * 1.4, y - s * 0.78), (x - s * 1.4, y + s * 0.78)]
    elif direction == "down":
        pts = [(x, y), (x - s * 0.78, y - s * 1.4), (x + s * 0.78, y - s * 1.4)]
    else:
        pts = [(x, y), (x + s * 1.4, y - s * 0.78), (x + s * 1.4, y + s * 0.78)]
    d.polygon(pts, fill=color)


def polyline_len(pts):
    total = 0.0
    segs = []
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        L = (dx * dx + dy * dy) ** 0.5
        segs.append((pts[i], pts[i + 1], L))
        total += L
    return segs, total


def point_on_path(pts, t: float) -> Tuple[float, float]:
    segs, total = polyline_len(pts)
    dist = max(0.0, min(1.0, t)) * total
    acc = 0.0
    for p1, p2, L in segs:
        if acc + L >= dist and L > 0:
            u = (dist - acc) / L
            return (p1[0] + (p2[0] - p1[0]) * u, p1[1] + (p2[1] - p1[1]) * u)
        acc += L
    return pts[-1]


def draw_panel(d: ImageDraw.ImageDraw, x, y, w, h, tag, title, subtitle, accent):
    rbox(d, (x, y, x + w, y + h), 8, PANEL_BG, PANEL_BORDER, 1)
    # Top accent bar
    d.rounded_rectangle([(x + 12) * SS, y * SS, (x + w - 12) * SS, (y + 4) * SS], radius=2 * SS, fill=accent)
    text(d, (x + 14, y + 14), tag, F_COL_TAG, accent)
    text(d, (x + 14, y + 29), title, F_COL_H, INK)
    text(d, (x + 14, y + 48), subtitle, F_COL_S, MUTED)
    line(d, (x + 12, y + 66), (x + w - 12, y + 66), "#E2E8F0", 1)


def draw_card(d: ImageDraw.ImageDraw, x, y, w, h, title, lines, accent=None, fill=CARD_BG, border=CARD_BORDER, badge=None, badge_bg=None):
    rbox(d, (x, y, x + w, y + h), 6, fill, border, 1)
    if accent:
        d.rounded_rectangle([(x + 1) * SS, (y + 8) * SS, (x + 4) * SS, (y + h - 8) * SS], radius=2 * SS, fill=accent)
    tx = x + 13
    text(d, (tx, y + 10), title, F_CARD_T, INK)
    if badge:
        bw = len(badge) * 6.3 + 14
        bx1 = x + w - bw - 8
        rbox(d, (bx1, y + 9, x + w - 8, y + 27), 4, badge_bg or "#E2E8F0", accent or CARD_BORDER, 1)
        text(d, (bx1 + bw / 2, y + 18), badge, F_PILL, accent or INK2, anchor="mm")
    ly = y + 32
    for ln, col, fnt in lines:
        text(d, (tx, ly), ln, fnt, col)
        ly += 17


# States for animated dynamic loop
STATES = [
    {
        "label": "STATE 1/4 · NOMINAL LOAD",
        "cpu": 28,
        "tier": "FULL",
        "model": "LightGBM (150 trees)",
        "reason": "CPU < 45%: Max accuracy (0.8099 F1)",
        "accent": EMERALD,
        "accent_bg": EMERALD_BG,
        "tier_idx": 0,
        "policy": "balanced_default (tau=0.70)",
        "flow": "DDoS-SYN_Flood -> DDoS (99.89%)",
    },
    {
        "label": "STATE 2/4 · MODERATE BURST",
        "cpu": 58,
        "tier": "REDUCED",
        "model": "CompactMLP (64, 32)",
        "reason": "CPU >= 45%: Sub-ms edge tier (132 us)",
        "accent": COBALT,
        "accent_bg": COBALT_BG,
        "tier_idx": 1,
        "policy": "zero_miss_edge (tau=0.35)",
        "flow": "SqlInjection -> Web-Based (99.97%)",
    },
    {
        "label": "STATE 3/4 · DDoS CPU SPIKE",
        "cpu": 88,
        "tier": "MINIMAL",
        "model": "LogReg (L2 Linear)",
        "reason": "CPU >= 75%: Load shed (78.6 us)",
        "accent": AMBER,
        "accent_bg": AMBER_BG,
        "tier_idx": 2,
        "policy": "zero_miss_edge (tau=0.35)",
        "flow": "Mirai-greip -> Mirai (98.92%)",
    },
    {
        "label": "STATE 4/4 · DEADBAND HOLD",
        "cpu": 72,
        "tier": "MINIMAL (HOLD)",
        "model": "LogReg (No Flapping)",
        "reason": "CPU > 70%: Deadband hold (no flap)",
        "accent": AMBER,
        "accent_bg": AMBER_BG,
        "tier_idx": 2,
        "policy": "low_fpr_soc (tau=0.80)",
        "flow": "BenignTraffic -> Benign (70.53%)",
    },
]


def draw_frame(state_idx: int, sub_t: float, cpu_display: float) -> Image.Image:
    st = STATES[state_idx]
    img = Image.new("RGBA", (CW, CH), BG)
    d = ImageDraw.Draw(img)

    # ------------------------------------------------------------------
    # TOP HEADER BAND (Crisp Institutional White + Steel Blue Rule)
    # ------------------------------------------------------------------
    d.rectangle([0, 0, CW, 76 * SS], fill=HEADER_BG)
    d.rectangle([0, 74 * SS, CW, 76 * SS], fill=COBALT)

    # Left technical figure tag (flat monochrome, zero neon pill)
    rbox(d, (28, 22, 184, 52), 3, "#F4F5F7", "#C2C8D1", 1)
    text(d, (106, 37), "SYSTEM ARCHITECTURE", F_PILL, INK, anchor="mm")

    text(d, (204, 27), "FOG-IDS: END-TO-END PHASE-1 & PHASE-2 ARCHITECTURE", F_TITLE, INK, anchor="lm")
    text(d, (204, 51), "Resource-Aware Multi-Class IoT Intrusion Detection  ·  CICIoT2023 + UNSW-NB15  ·  FR5 Hysteresis  ·  INT8 Fog Simulation", F_SUB, MUTED, anchor="lm")

    # Right university card (clean flat hairline)
    rbox(d, (1302, 16, 1572, 58), 3, "#F7F8FA", "#C2C8D1", 1)
    text(d, (1437, 29), "REVA UNIVERSITY · CECT", F_META_B, INK, anchor="mm")
    text(d, (1437, 46), "RAGHUNATHAREDDY GR (R23EA094)", F_META, COBALT, anchor="mm")

    # ------------------------------------------------------------------
    # 5 COLUMN LAYOUT (total width 1544 from x=28 to x=1572)
    # ------------------------------------------------------------------
    PY, PH = 96, 706

    # Column 1: Data & IoT Sources (x=28, w=264)
    draw_panel(d, 28, PY, 264, PH, "PLANE 1 · INGESTION", "IoT Fleet & Datasets", "46-D NetFlow + Cross-Dataset", CYAN_ACCENT)
    iot_items = [
        ("Smart Traffic & Cameras", [("RTSP / Video Streams", MUTED, F_CARD_S)], 182),
        ("Water & Power SCADA", [("Modbus-TCP / DNP3 Telemetry", MUTED, F_CARD_S)], 260),
        ("Transit & V2X Fleet", [("Cellular V2X / CAN-Bus", MUTED, F_CARD_S)], 338),
        ("Streetlight Sensor Mesh", [("MQTT / CoAP / 6LoWPAN", MUTED, F_CARD_S)], 416),
    ]
    for title, lns, iy in iot_items:
        draw_card(d, 44, iy, 232, 62, title, lns, CYAN_ACCENT)

    draw_card(d, 44, 502, 232, 134, "CICIoT2023 Real Data", [
        ("277,369 balanced flows", INK, F_MONO_B),
        ("152,525 train / 124,844 test", MUTED, F_MONO),
        ("46 features (21 flags, 25 cont.)", MUTED, F_CARD_S),
        ("8 macro / 34 fine attack classes", MUTED, F_CARD_S),
        ("Live replay: 200 real test rows", EMERALD, F_MONO_B),
    ], EMERALD, EMERALD_BG, "#6EE7B7", badge="P1", badge_bg="#D1FAE5")

    draw_card(d, 44, 654, 232, 126, "UNSW-NB15 Validation", [
        ("82,332 unseen real test flows", INK, F_MONO_B),
        ("42 raw features -> Top-15", MUTED, F_MONO),
        ("10 classes (Backdoor, Exploits,", MUTED, F_CARD_S),
        ("  DoS, Recon, Normal, etc.)", MUTED, F_CARD_S),
    ], COBALT, COBALT_BG, "#BFDBFE", badge="P2", badge_bg="#DBEAFE")

    # Column 2: Sanitization + FR5 Control Plane (x=326, w=292)
    draw_panel(d, 326, PY, 292, PH, "PLANE 2 · CONTROL", "Security & FR5 Manager", "Integrity Gate + Hysteresis Switch", AMBER)

    draw_card(d, 342, 182, 260, 126, "Ingestion Sanitizer", [
        ("src/schema.py · StandardScaler", MUTED, F_MONO),
        ("NaN / +Inf / -Inf -> 0.0 clamp", INK2, F_MONO),
        ("Calibrated 46-D vector alignment", MUTED, F_CARD_S),
        ("Input bounds + 5 MB CSV cap", EMERALD, F_MONO_B),
    ], CYAN_ACCENT)

    draw_card(d, 342, 328, 260, 98, "SHA-256 Artifact Gate", [
        ("models/manifest.json verified", INK2, F_MONO),
        ("12/12 Phase-1 + 4/4 Phase-2", EMERALD, F_MONO_B),
        ("Zero tamper before joblib.load", MUTED, F_CARD_S),
    ], EMERALD, EMERALD_BG, "#6EE7B7", badge="SIGNED", badge_bg="#D1FAE5")

    # Dynamic FR5 Hysteresis Card with LIVE animated CPU bar!
    rbox(d, (342, 446, 602, 650), 6, st["accent_bg"], st["accent"], 2)
    d.rounded_rectangle([343 * SS, 454 * SS, 347 * SS, 642 * SS], radius=2 * SS, fill=st["accent"])
    text(d, (356, 458), "FR5 Controller", F_CARD_T, INK)
    tier_bw = max(56, len(st["tier"]) * 6.4 + 16)
    tier_bx1 = 592 - tier_bw
    rbox(d, (tier_bx1, 456, 592, 474), 4, PANEL_BG, st["accent"], 1)
    text(d, (tier_bx1 + tier_bw / 2, 465), st["tier"], F_PILL, st["accent"], anchor="mm")

    text(d, (356, 486), f"Live CPU Load: {cpu_display:4.1f}%", F_MONO_B, INK)
    # Bar track
    bx1, by1, bx2, by2 = 356, 510, 588, 532
    rbox(d, (bx1, by1, bx2, by2), 4, "#FFFFFF", "#CBD5E1", 1)
    fill_w = max(6, int((bx2 - bx1 - 4) * max(0.0, min(100.0, cpu_display)) / 100.0))
    d.rounded_rectangle([(bx1 + 2) * SS, (by1 + 2) * SS, (bx1 + 2 + fill_w) * SS, (by2 - 2) * SS], radius=3 * SS, fill=st["accent"])
    # 45% and 75% threshold markers
    for pct, lbl in ((45, "45%"), (75, "75%")):
        mx = bx1 + (bx2 - bx1) * pct / 100.0
        line(d, (mx, by1 - 3), (mx, by2 + 3), "#0F172A", 2)
        text(d, (mx, by2 + 8), lbl, F_PILL, INK2, anchor="ma")
    text(d, (bx1, by2 + 8), "0%", F_PILL, MUTED, anchor="la")
    text(d, (bx2, by2 + 8), "100%", F_PILL, MUTED, anchor="ra")

    text(d, (356, 560), f"Selected: {st['model']}", F_MONO_B, st["accent"])
    text(d, (356, 580), "Deadband: dH = 5% (down <=40/70%)", F_MONO, INK2)
    text(d, (356, 598), "Dwell Lock: tau = 1.0 s anti-flap", F_MONO, MUTED)
    text(d, (356, 618), st["reason"], F_PILL, MUTED)

    draw_card(d, 342, 668, 260, 112, "Host Telemetry (Local)", [
        ("psutil CPU / RAM / NIC I/O", INK2, F_MONO),
        ("Active TCP / UDP sockets", MUTED, F_CARD_S),
        ("Single-core fog CPU pinning", MUTED, F_CARD_S),
        ("GET /api/v1/system/live", COBALT, F_MONO_B),
    ], SLATE_LINE)

    # Column 3: Phase-1 Multi-Tier ML Engine (x=652, w=304)
    draw_panel(d, 652, PY, 304, PH, "PLANE 3 · PHASE-1 ML", "Multi-Tier Inference", "8-Class CICIoT2023 (Consistent)", EMERALD)

    tiers = [
        ("FULL · LightGBM", [
            ("Acc: 96.74%  |  F1: 0.8099", INK, F_MONO_B),
            ("Streaming: 1.88 ms | 4.1 MB", MUTED, F_MONO),
            ("Web 84.0% · Brute Force 73.4%", EMERALD, F_CARD_S),
        ], 182, EMERALD, EMERALD_BG, "CPU < 45%"),
        ("REDUCED · CompactMLP", [
            ("Acc: 83.38%  |  F1: 0.6432", INK, F_MONO_B),
            ("Streaming: 132.1 us | 135.4 KB", MUTED, F_MONO),
            ("256x faster than RandomForest", COBALT, F_CARD_S),
        ], 324, COBALT, COBALT_BG, "45-75%"),
        ("MINIMAL · LogReg", [
            ("Acc: 76.99%  |  F1: 0.5480", INK, F_MONO_B),
            ("Streaming: 78.6 us | 5.3 KB", MUTED, F_MONO),
            ("429x faster emergency tier", AMBER, F_CARD_S),
        ], 466, AMBER, AMBER_BG, ">= 75%"),
        ("Baseline · RandomForest", [
            ("Acc: 95.24%  |  F1: 0.7660", MUTED, F_MONO_B),
            ("Streaming: 33.8 ms | 48.5 MB", CRIMSON, F_MONO_B),
            ("Non-viable for line-rate edge", MUTED, F_CARD_S),
        ], 608, CRIMSON, CRIMSON_BG, "REF ONLY"),
    ]
    tier_centers_y = []
    for idx, (t_title, t_lines, ty, t_acc, t_bg, t_badge) in enumerate(tiers):
        active = (idx == st["tier_idx"])
        fill = t_bg if active else CARD_BG
        border = t_acc if active else (CRIMSON if idx == 3 else CARD_BORDER)
        b_w = 2 if active else 1
        rbox(d, (668, ty, 940, ty + 118), 7, fill, border, b_w)
        if active:
            rbox(d, (674, ty + 4, 934, ty + 114), 5, fill, t_acc, 1)
            # Active badge
            rbox(d, (852, ty + 10, 928, ty + 28), 4, t_acc, t_acc, 1)
            text(d, (890, ty + 19), "ACTIVE", F_PILL, "#FFFFFF", anchor="mm")
        else:
            bw = len(t_badge) * 6.0 + 12
            rbox(d, (928 - bw, ty + 10, 928, ty + 28), 4, "#FFFFFF", border, 1)
            text(d, (928 - bw / 2, ty + 19), t_badge, F_PILL, t_acc if idx < 3 else CRIMSON, anchor="mm")
        d.rounded_rectangle([669 * SS, (ty + 10) * SS, 673 * SS, (ty + 108) * SS], radius=2 * SS, fill=t_acc)
        text(d, (683, ty + 13), t_title, F_CARD_T, INK)
        ly = ty + 41
        for s, col, fnt in t_lines:
            text(d, (683, ly), s, fnt, col)
            ly += 21
        tier_centers_y.append(ty + 59)

    text(d, (804, 754), "Verified Pure-Python Parity: 0/200 Mismatch", F_MONO_B, EMERALD, anchor="mm")
    text(d, (804, 772), "Vercel (6 models) · Local (12 models + 34-cls)", F_COL_S, MUTED, anchor="mm")

    # Column 4: Phase-2 Optimization & Fog Simulation (x=990, w=274)
    draw_panel(d, 990, PY, 274, PH, "PLANE 4 · PHASE-2 LAB", "Compression & Fog Sim", "Measured Hardware & UNSW Results", COBALT)

    draw_card(d, 1006, 182, 242, 122, "Feature Selection Ablation", [
        ("UNSW-NB15: 42 -> 20 -> 15 -> 10", INK2, F_MONO),
        ("Top-15 LightGBM: 0.4818 F1", MUTED, F_MONO),
        ("CICIoT2023 46-feat ranking", MUTED, F_CARD_S),
        ("Saved: results/phase2_*.csv", COBALT, F_MONO),
    ], COBALT)

    draw_card(d, 1006, 322, 242, 130, "INT8 Quantize & Prune", [
        ("UNSW MLP: 164.4 -> 12.5 KB", INK, F_MONO_B),
        ("30% Pruned+INT8: 11.1 KB", EMERALD, F_MONO_B),
        ("Stream: 770.7 -> 177.9 us", MUTED, F_MONO),
        ("CICIoT 8-cls INT8: 4.22 KB", MUTED, F_MONO),
        ("4/4 SHA-256 models/phase2/", EMERALD, F_CARD_S),
    ], EMERALD, EMERALD_BG, "#6EE7B7")

    draw_card(d, 1006, 470, 242, 122, "Non-IID Federated Fog", [
        ("4 Smart City Zones (skewed)", MUTED, F_CARD_S),
        ("Linear FedAvg: 0.2265 F1", CRIMSON, F_MONO),
        ("Fed-GBDT Ensemble: 0.4378", EMERALD, F_MONO_B),
        ("Upper Bound (Cent.): 0.4914", MUTED, F_MONO),
    ], AMBER)

    draw_card(d, 1006, 610, 242, 170, "256 MB Fog vs Cloud WAN", [
        ("Fog-Pi4-Sim (CompactMLP-INT8)", INK2, F_MONO),
        ("  Mean 4.96 ms | p50 4.08 ms", EMERALD, F_MONO_B),
        ("  RAM 153.5 MB <= 256 MB", EMERALD, F_MONO),
        ("Cloud-Baseline-WAN (LightGBM)", MUTED, F_MONO),
        ("  Mean 186.1 ms | 3,443 J/1k", MUTED, F_MONO),
        ("37.53x mean · 45.13x p50", COBALT, F_MONO_B),
        ("119.7x lower energy / 1k flows", EMERALD, F_MONO_B),
    ], COBALT, COBALT_BG, "#93C5FD", badge="KEY", badge_bg="#DBEAFE")

    # Column 5: Operations, XAI & SIEM (x=1298, w=274)
    draw_panel(d, 1298, PY, 274, PH, "PLANE 5 · OPERATIONS", "XAI, Policy & SIEM", "Explainable Alerts & Export", EMERALD)

    draw_card(d, 1314, 182, 242, 126, "Local XAI Attribution", [
        ("Top-5 per-flow contributions", INK2, F_CARD_S),
        ("Attack -> 'Attack Support'", CRIMSON, F_MONO_B),
        ("Benign -> 'Benign Support'", EMERALD, F_MONO_B),
        ("Exact parity: API & Vercel", MUTED, F_CARD_S),
    ], COBALT)

    draw_card(d, 1314, 326, 242, 130, "SOC Policy Thresholds", [
        ("zero_miss_edge: tau = 0.35", AMBER, F_MONO_B),
        ("balanced_default: tau = 0.70", COBALT, F_MONO_B),
        ("low_fpr_soc: tau = 0.80", EMERALD, F_MONO_B),
        ("Active: " + st["policy"][:28], INK, F_MONO),
        ("POST /api/v1/phase2/predict-policy", MUTED, F_PILL),
    ], AMBER)

    draw_card(d, 1314, 474, 242, 138, "SIEM & Observability", [
        ("Rotating RFC3339 JSONL", INK2, F_MONO_B),
        ("10 MB alerts + 5 MBx3 audit", MUTED, F_MONO),
        ("X-Request-ID + Rate Limit 429", MUTED, F_CARD_S),
        ("GET /api/v1/metrics & /alerts", EMERALD, F_MONO),
        ("HSTS · CSP-safe · No XSS", MUTED, F_CARD_S),
    ], EMERALD)

    draw_card(d, 1314, 630, 242, 150, "Deployment & Exports", [
        ("Vercel Prod (v2.1.0, 13.4 MB)", INK, F_MONO_B),
        ("  rio-project-smart-city.vercel.app", COBALT, F_PILL),
        ("Local FastAPI + 12 Models", INK2, F_MONO_B),
        ("  Port 8000 / Streamlit 8501", MUTED, F_MONO),
        ("Docker Healthcheck + CI Ruff", MUTED, F_CARD_S),
        ("iptables (.sh) / Suricata (.rules)", EMERALD, F_MONO),
    ], CYAN_ACCENT, CYAN_BG, "#BAE6FD")

    # ------------------------------------------------------------------
    # ORTHOGONAL BUSES + ANIMATED PACKET PULSES
    # ------------------------------------------------------------------
    active_y = tier_centers_y[st["tier_idx"]]
    active_col = st["accent"]

    # Bus A: IoT -> Ingestion Sanitizer -> FR5
    bus_a = [(276, 568), (308, 568), (308, 245), (342, 245)]
    bus_a2 = [(276, 716), (308, 716), (308, 548), (342, 548)]
    bus_b = [(472, 308), (472, 328)]
    bus_c = [(472, 426), (472, 446)]

    # Draw static buses first
    for pts, col, lw in [
        (bus_a, "#64748B", 2),
        (bus_a2, "#94A3B8", 2),
        (bus_b, "#64748B", 2),
        (bus_c, "#64748B", 2),
    ]:
        for i in range(len(pts) - 1):
            line(d, pts[i], pts[i + 1], col, lw)
    arrow_head(d, (342, 245), "right", "#64748B", 5)
    arrow_head(d, (342, 548), "right", "#94A3B8", 5)
    arrow_head(d, (472, 328), "down", "#64748B", 5)
    arrow_head(d, (472, 446), "down", "#64748B", 5)

    # Bus D: FR5 -> all 3 tiers (inactive muted, active highlighted!)
    for idx in range(3):
        ty = tier_centers_y[idx]
        pts = [(602, 548), (632, 548), (632, ty), (668, ty)]
        is_act = (idx == st["tier_idx"])
        col = active_col if is_act else "#CBD5E1"
        lw = 3 if is_act else 2
        for i in range(len(pts) - 1):
            line(d, pts[i], pts[i + 1], col, lw)
        arrow_head(d, (668, ty), "right", col, 6 if is_act else 4)

    # Bus E: Active Tier -> Phase-2 Lab -> Operations
    bus_p2 = [(940, active_y), (972, active_y), (972, 386), (1006, 386)]
    bus_ops = [(1248, 386), (1280, 386), (1280, 245), (1314, 245)]
    bus_pol = [(1248, 695), (1280, 695), (1280, 391), (1314, 391)]
    bus_siem = [(1248, 531), (1280, 531), (1280, 543), (1314, 543)]
    for pts, col, lw in [
        (bus_p2, active_col, 3),
        (bus_ops, active_col, 2),
        (bus_pol, COBALT, 2),
        (bus_siem, EMERALD, 2),
    ]:
        for i in range(len(pts) - 1):
            line(d, pts[i], pts[i + 1], col, lw)
    arrow_head(d, (1006, 386), "right", active_col, 6)
    arrow_head(d, (1314, 245), "right", active_col, 5)
    arrow_head(d, (1314, 391), "right", COBALT, 5)
    arrow_head(d, (1314, 543), "right", EMERALD, 5)

    # Animated moving packet pulses
    bus_tier_active = [(602, 548), (632, 548), (632, active_y), (668, active_y)]
    pulse_defs = [
        (bus_a, CYAN_ACCENT, sub_t),
        (bus_a2, COBALT, (sub_t + 0.35) % 1.0),
        (bus_tier_active, active_col, sub_t),
        (bus_p2, active_col, (sub_t + 0.25) % 1.0),
        (bus_ops, active_col, (sub_t + 0.5) % 1.0),
        (bus_pol, COBALT, (sub_t + 0.7) % 1.0),
        (bus_siem, EMERALD, (sub_t + 0.15) % 1.0),
    ]
    for pts, col, tt in pulse_defs:
        px, py = point_on_path(pts, tt)
        # Outer halo ring + crisp white-core packet dot
        r_out, r_in = 8 * SS, 4.5 * SS
        d.ellipse([px * SS - r_out, py * SS - r_out, px * SS + r_out, py * SS + r_out], fill="#FFFFFF", outline=col, width=2 * SS)
        d.ellipse([px * SS - r_in, py * SS - r_in, px * SS + r_in, py * SS + r_in], fill=col)

    # ------------------------------------------------------------------
    # BOTTOM LIVE STATUS BAR (Clean Institutional Footer Strip)
    # ------------------------------------------------------------------
    rbox(d, (28, 818, 1572, 872), 4, "#FFFFFF", "#C2C8D1", 1)
    rbox(d, (42, 830, 266, 860), 3, st["accent"], st["accent"], 1)
    text(d, (154, 845), st["label"], F_STATE, "#FFFFFF", anchor="mm")

    text(d, (286, 837), f"ACTIVE ROUTE:  46-D Flow -> FR5 ({cpu_display:4.1f}% CPU) -> {st['tier']} [{st['model']}] -> Phase-2 INT8/Policy -> SIEM", F_MONO_B, INK, anchor="lm")
    text(d, (286, 855), f"SAMPLE TRACE:  {st['flow']}   |   {st['policy']}   |   73/73 pytest   |   12/12 + 4/4 SHA-256", F_FOOT, MUTED, anchor="lm")

    return img.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS).convert("RGB")


def _encode_apng_delta(rgb_frames, pal_img, out_path: str, duration_ms: int = 280):
    """Write a compact, standards-compliant APNG using a shared 96-color palette
    and minimal bounding-box delta frames (dispose_op=0, blend_op=0)."""
    import struct
    import zlib
    from PIL import ImageChops

    # Convert every frame to the exact shared palette (fast, zero flicker)
    idx_frames = [f.quantize(palette=pal_img, dither=Image.Dither.NONE) for f in rgb_frames]
    w, h = idx_frames[0].size
    raw_pal = pal_img.getpalette()[: 256 * 3]
    plte_data = bytes(raw_pal)

    def chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    def scanline_bytes(im: Image.Image) -> bytes:
        px = im.tobytes()
        iw, ih = im.size
        buf = bytearray((iw + 1) * ih)
        for row in range(ih):
            dst = row * (iw + 1)
            buf[dst] = 0  # filter type None (ultra fast + great zlib ratio on flat UI)
            src = row * iw
            buf[dst + 1 : dst + 1 + iw] = px[src : src + iw]
        return bytes(buf)

    # Extract PLTE bytes and frame-0 full PNG payload from Pillow for guaranteed compatibility
    out = bytearray(b"\x89PNG\r\n\x1a\n")
    # IHDR: 8-bit indexed color (type 3)
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
    out += chunk(b"PLTE", plte_data)

    # Compute delta bounding boxes up front to know total frame count
    frame_specs = [(0, 0, idx_frames[0])]
    prev_rgb = idx_frames[0].convert("RGB")
    for i in range(1, len(idx_frames)):
        cur_rgb = idx_frames[i].convert("RGB")
        diff = ImageChops.difference(cur_rgb, prev_rgb)
        bbox = diff.getbbox()
        if bbox is None:
            continue
        x1, y1, x2, y2 = bbox
        crop = idx_frames[i].crop((x1, y1, x2, y2))
        frame_specs.append((x1, y1, crop))
        prev_rgb = cur_rgb

    # acTL: num_frames, num_plays (0 = infinite loop)
    out += chunk(b"acTL", struct.pack(">II", len(frame_specs), 0))

    seq = 0
    for fi, (ox, oy, im) in enumerate(frame_specs):
        iw, ih = im.size
        # fcTL: seq, width, height, x_offset, y_offset, delay_num, delay_den, dispose_op, blend_op
        fctl = struct.pack(">IIIIIHHBB", seq, iw, ih, ox, oy, duration_ms, 1000, 0, 0)
        out += chunk(b"fcTL", fctl)
        seq += 1

        comp = zlib.compress(scanline_bytes(im), level=9)
        if fi == 0:
            out += chunk(b"IDAT", comp)
        else:
            out += chunk(b"fdAT", struct.pack(">I", seq) + comp)
            seq += 1

    out += chunk(b"IEND", b"")
    with open(out_path, "wb") as fp:
        fp.write(out)
    return len(out), len(frame_specs)


def generate(
    out_public: str = "public/assets/architecture.png",
    out_assets: str = "assets/architecture.png",
    preview_dir: str | None = None,
):
    rgb_frames = []
    frames_per_state = 5  # 20 frames total -> smooth 5.6s APNG loop
    n_states = len(STATES)

    # Exact FR5-consistent CPU trajectories (each frame satisfies its active tier threshold!)
    cpu_curves = [
        [28.0, 28.0, 28.0, 28.0, 28.0],  # FULL (<45% on every frame, Frame 0 static-accurate)
        [47.0, 55.0, 58.0, 58.0, 58.0],  # REDUCED (>=45% on every frame)
        [76.0, 85.0, 88.0, 88.0, 88.0],  # MINIMAL (>=75% on every frame)
        [74.0, 72.0, 72.0, 72.0, 72.0],  # MINIMAL HOLD (>70% deadband on every frame)
    ]
    for si in range(n_states):
        for fi in range(frames_per_state):
            u = fi / float(frames_per_state)
            cpu_val = cpu_curves[si][fi]
            rgb_frames.append(draw_frame(si, u, cpu_val))

    # Build ONE shared 96-color palette covering all 4 states cleanly
    key_indices = [0, frames_per_state, frames_per_state * 2, frames_per_state * 3]
    montage = Image.new("RGB", (OUT_W * 2, OUT_H * 2))
    positions = [(0, 0), (OUT_W, 0), (0, OUT_H), (OUT_W, OUT_H)]
    for ki, pos in zip(key_indices, positions):
        montage.paste(rgb_frames[ki], pos)
    shared_pal = montage.quantize(colors=96, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)

    os.makedirs(os.path.dirname(out_public), exist_ok=True)
    os.makedirs(os.path.dirname(out_assets), exist_ok=True)

    size_bytes, n_written = _encode_apng_delta(rgb_frames, shared_pal, out_public, duration_ms=280)
    with open(out_public, "rb") as src, open(out_assets, "wb") as dst:
        data = src.read()
        dst.write(data)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        rgb_frames[0].save(os.path.join(preview_dir, "arch_frame0.png"))
        rgb_frames[7].save(os.path.join(preview_dir, "arch_frame7.png"))
        rgb_frames[16].save(os.path.join(preview_dir, "arch_frame16.png"))

    print(f"[SUCCESS] Optimized Dynamic APNG written: {out_public} ({size_bytes:,} bytes, {n_written} frames, {OUT_W}x{OUT_H})")
    print(f"          acTL chunk present: {b'acTL' in data}, fcTL chunk present: {b'fcTL' in data}, fdAT present: {b'fdAT' in data}")


if __name__ == "__main__":
    generate(preview_dir=r"C:\Users\raghu\.gemini\antigravity\brain\e6c55a7f-d959-4479-8ecb-5735457cb430\scratch")
