#!/usr/bin/env python3
"""Generate crisp engineering blueprint for TitanStride-H48 Battery Pack:
  - Panel A: DIY 15S4P 32700 Cell Matrix & Serpentine Cu-Ni Busbar + B0..B15 + NTC + 80A MIDI + XT90S
             (plus EVE 33140 15S2P drop-in alternative inset)
  - Panel B: COTS Off-the-Shelf Drop-In Integration (bypass dual-BMS, EPDM shims, 15S vs 16S chopper)
  - Panel C: Spec & Real Market Price Comparison Matrix (USD / KRW @ 1,400 KRW/USD)

Outputs:
  - TitanStride_H48_Battery_Assembly_and_Wiring_Guide.png (2400 x 1600)
  - TitanStride_H48_Battery_Assembly_and_Wiring_Guide.svg
"""
from __future__ import annotations

import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

OUT_DIR = pathlib.Path(__file__).resolve().parent


def _draw_panel_a(ax) -> None:
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Outer frame
    ax.add_patch(FancyBboxPatch((1.5, 1.5), 97, 97, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc="#ffffff", ec="#1e293b", lw=1.4))
    ax.add_patch(Rectangle((1.5, 92.2), 97, 6.3, fc="#0f172a", ec="#0f172a"))
    plt.rcParams["text.parse_math"] = False
    ax.text(3.5, 95.3, "A. DIY 15S4P 32700 CELL MATRIX & BUSBAR (60 CELLS)",
            color="#ffffff", fontsize=10.2, fontweight="bold", va="center")
    ax.text(96.5, 95.3, "TS-105: 160×240×290 mm", color="#93c5fd", fontsize=8.0, va="center", ha="right")

    # Insulation cassette outline (160 x 240 x 290 mm)
    ax.add_patch(FancyBboxPatch((5.0, 27.0), 56.0, 61.0, boxstyle="round,pad=0.2,rounding_size=1.0",
                                fc="#fef3c7", ec="#d97706", lw=1.5, ls="--"))
    ax.text(33.0, 89.2, "1.0 mm FR4/G10 + 0.5 mm Formex GK-17 Insulation Envelope (160×240×290 mm)",
            fontsize=7.3, fontweight="bold", color="#92400e", ha="center")

    # Draw Front/Back 2-layer conceptual view: 15 series groups (S1..S15), each 4P cluster
    # Arrange 5 rows x 3 cols of 4P blocks (snake serpentine S1->S15!)
    cols, rows = 3, 5
    bw, bh = 15.2, 9.2
    gx0, gy0 = 7.6, 30.8
    dx, dy = 18.0, 11.4

    centers = {}
    for s_idx in range(1, 16):
        r = (s_idx - 1) // cols  # 0 (bottom) .. 4 (top)
        c_raw = (s_idx - 1) % cols
        c = c_raw if (r % 2 == 0) else (cols - 1 - c_raw)
        x0 = gx0 + c * dx
        y0 = gy0 + r * dy
        # Polarity facing viewer alternates every series step
        pos_face = (s_idx % 2 == 1)
        fc_grp = "#fee2e2" if pos_face else "#dbeafe"
        ec_grp = "#dc2626" if pos_face else "#2563eb"
        ax.add_patch(FancyBboxPatch((x0, y0), bw, bh, boxstyle="round,pad=0.1,rounding_size=0.6",
                                    fc=fc_grp, ec=ec_grp, lw=1.1))
        # Draw 4x 32700 cells inside each 4P group (2x2)
        for ix in (0, 1):
            for iy in (0, 1):
                cx = x0 + 4.1 + ix * 7.0
                cy = y0 + 2.6 + iy * 4.0
                ax.add_patch(Circle((cx, cy), 1.65, fc="#ffffff", ec=ec_grp, lw=0.9))
                ax.text(cx, cy, "+" if pos_face else "-", fontsize=6.4, fontweight="bold",
                        color=ec_grp, ha="center", va="center")
        ax.text(x0 + bw / 2, y0 + bh - 0.65, f"S{s_idx} (4P)", fontsize=6.0, fontweight="bold",
                color="#0f172a", ha="center", va="top",
                bbox=dict(boxstyle="square,pad=0.05", fc="#ffffff", ec="none", alpha=0.85))
        centers[s_idx] = (x0 + bw / 2, y0 + bh / 2, x0, y0)

    # Serpentine Cu-Ni sandwich busbars linking S1->S2->...->S15
    for s_idx in range(1, 15):
        x1, y1, _, _ = centers[s_idx]
        x2, y2, _, _ = centers[s_idx + 1]
        is_horiz = abs(y1 - y2) < 1.0
        if is_horiz:
            # Draw copper bar across boundary
            xm = 0.5 * (x1 + x2)
            ax.add_patch(Rectangle((xm - 2.3, y1 - 1.2), 4.6, 2.4, fc="#f59e0b", ec="#78350f", lw=0.8, zorder=4))
        else:
            ym = 0.5 * (y1 + y2)
            ax.add_patch(Rectangle((x1 - 2.0, ym - 1.6), 4.0, 3.2, fc="#f59e0b", ec="#78350f", lw=0.8, zorder=4))
        # Balance tap label B_sidx
        tx = 0.5 * (x1 + x2)
        ty = 0.5 * (y1 + y2) + (2.3 if is_horiz else 0.0)
        if not is_horiz:
            tx += 4.3 if s_idx in (3, 9) else -4.3
        ax.text(tx, ty, f"B{s_idx}", fontsize=5.3, fontweight="bold", color="#7c2d12",
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.1", fc="#ffedd5", ec="#ea580c", lw=0.5), zorder=5)

    # NTC 103AT thermal probe markers (3 points, clear of group labels)
    for s_ntc, off in ((2, (0, -3.6)), (8, (0, -3.6)), (14, (5.8, 3.0))):
        cx, cy, _, _ = centers[s_ntc]
        ax.plot(cx + off[0], cy + off[1], marker="^", markersize=6.2, color="#16a34a", mec="#052e16", zorder=6)
    ax.plot([], [], marker="^", ls="", color="#16a34a", mec="#052e16", label="3× NTC 103AT")

    # Right column inside Panel A: Balance Tap & Output Hardware Chain
    ax.add_patch(FancyBboxPatch((64.5, 62.5), 32.0, 25.5, boxstyle="round,pad=0.3,rounding_size=0.9",
                                fc="#f8fafc", ec="#334155", lw=1.1))
    ax.text(80.5, 85.8, "titanstride_h48_bms_4l", fontsize=7.6, fontweight="bold", color="#0f172a", ha="center")
    ax.text(80.5, 83.2, "(176×100 mm · 4L 3 oz · BQ76952)", fontsize=6.2, color="#475569", ha="center")
    bms_items = [
        ("J_BAL_LO (8P)", "B0(GND) ~ B7", "#2563eb"),
        ("J_BAL_HI (8P)", "B8 ~ B15 (+54.75V)", "#dc2626"),
        ("J_NTC (4P)", "3× 103AT Epoxied", "#16a34a"),
        ("Busbar", "0.2t Cu + 0.15t Ni", "#b45309"),
    ]
    for i, (k, v, c) in enumerate(bms_items):
        yy = 79.0 - i * 4.1
        ax.add_patch(Rectangle((66.3, yy - 1.3), 11.2, 2.8, fc="#e2e8f0", ec=c, lw=0.8))
        ax.text(71.9, yy + 0.1, k, fontsize=5.6, fontweight="bold", color=c, ha="center", va="center")
        ax.text(78.8, yy + 0.1, v, fontsize=5.6, color="#1e293b", ha="left", va="center")

    # B0 (-) and B15 (+) wires to protection chain
    b0_x, b0_y, _, _ = centers[1]
    b15_x, b15_y, _, _ = centers[15]
    ax.text(b0_x - 3.6, b0_y - 4.8, "B0 (−) 8 AWG", fontsize=5.6, fontweight="bold", color="#1d4ed8",
            ha="center", bbox=dict(boxstyle="round,pad=0.12", fc="#dbeafe", ec="#2563eb", lw=0.6))
    ax.text(b15_x + 4.0, b15_y + 4.9, "B15 (+) 8 AWG", fontsize=5.6, fontweight="bold", color="#b91c1c",
            ha="center", bbox=dict(boxstyle="round,pad=0.12", fc="#fee2e2", ec="#dc2626", lw=0.6))

    # High-current output block
    ax.add_patch(FancyBboxPatch((64.5, 42.0), 32.0, 17.5, boxstyle="round,pad=0.3,rounding_size=0.9",
                                fc="#fef2f2", ec="#b91c1c", lw=1.1))
    ax.text(80.5, 57.2, "HIGH-CURRENT OUTPUT CHAIN", fontsize=6.7, fontweight="bold", color="#991b1b", ha="center")
    chain = [
        (66.5, 49.0, 9.0, 5.2, "#fde68a", "#b45309", "80 A MIDI\nFuse 498"),
        (76.8, 49.0, 8.8, 5.2, "#e0e7ff", "#3730a3", "4P+4P FET\n<100 µs SCD"),
        (86.9, 49.0, 8.2, 5.2, "#dcfce7", "#166534", "XT90S\nAnti-Spark"),
    ]
    for cx0, cy0, cw, ch, fc, ec, lbl in chain:
        ax.add_patch(FancyBboxPatch((cx0, cy0), cw, ch, boxstyle="round,pad=0.1,rounding_size=0.4", fc=fc, ec=ec, lw=0.9))
        ax.text(cx0 + cw / 2, cy0 + ch / 2, lbl, fontsize=5.3, fontweight="bold", color="#0f172a", ha="center", va="center")
    for xa in (75.5, 85.6):
        ax.annotate("", xy=(xa + 1.3, 51.6), xytext=(xa, 51.6),
                    arrowprops=dict(arrowstyle="->", color="#991b1b", lw=1.1))
    ax.text(80.5, 44.6, "To Hub 8L (XT90PW-M) · 8 AWG Silicone Wire\nTip: 0.5 mm Formex GK-17 + Silicone Boots",
            fontsize=5.4, color="#7f1d1d", ha="center", va="center")

    # Arrows connecting cell stack to BMS & Output
    ax.annotate("", xy=(64.5, 76.0), xytext=(61.0, 76.0),
                arrowprops=dict(arrowstyle="->", color="#334155", lw=1.2, ls="--"))
    ax.annotate("", xy=(64.5, 52.0), xytext=(61.0, 52.0),
                arrowprops=dict(arrowstyle="->", color="#dc2626", lw=1.4))
    ax.annotate("", xy=(80.5, 59.5), xytext=(80.5, 62.5),
                arrowprops=dict(arrowstyle="<->", color="#0f172a", lw=1.0))

    # Inset: Alternative EVE 33140 15S2P Drop-In
    ax.add_patch(FancyBboxPatch((64.5, 27.0), 32.0, 12.2, boxstyle="round,pad=0.3,rounding_size=0.8",
                                fc="#ecfdf5", ec="#059669", lw=1.1))
    ax.text(80.5, 36.9, "ALT DROP-IN: EVE 33140 (15S2P)", fontsize=6.4, fontweight="bold", color="#065f46", ha="center")
    ax.text(80.5, 31.8, "30 Cells (Ø33.3×140.8 mm · 15 Ah)\n"
                        "48 V / 30 Ah = 1,440 Wh · 8.0 kg cells\n"
                        "1-layer layout fits exact TS-105 bay\n"
                        "1/2 the welds · ≤3 mΩ AC IR!",
            fontsize=5.4, color="#064e3b", ha="center", va="center", linespacing=1.35)

    # Bottom Legend & Build Checklist bar inside Panel A
    ax.add_patch(FancyBboxPatch((5.0, 4.2), 91.5, 19.6, boxstyle="round,pad=0.3,rounding_size=0.8",
                                fc="#f1f5f9", ec="#94a3b8", lw=0.9))
    ax.text(7.2, 21.0, "CRITICAL DIY BUILD & WELDING RULES (DO NOT SKIP)", fontsize=7.0, fontweight="bold", color="#0f172a")
    rules = [
        "1. OCV/IR Match: ΔV ≤ 10 mV, ΔIR ≤ 1.5 mΩ across all 60 cells (32700 6Ah, 3C=18A/cell → 4P=72A cont).",
        "2. Busbar Rule (≥ 50 A): NEVER use single 0.15 mm nickel-plated steel! Use 0.2 mm Copper + 0.15 mm Pure Ni sandwich.",
        "3. Insulation: Adhesive Fish Paper rings on ALL 60 (+) caps + 1.0 mm FR4/G10 + 50 mm Kapton + 0.5 mm Formex GK-17.",
        "4. Safe Tap Check: Solder B0→B15 sequentially & verify +3.2 V steps via multimeter BEFORE plugging into BMS!",
        "5. Thermal & Fuse: Epoxy 3× 103AT NTC (center/edge/top) + install 80 A MIDI 498 fuse RIGHT at B15 (+) stud.",
        "6. Stack Geometry: Core = 2×6×5 cells (141×207×172.5 mm) in ABS holders → clears 160×240×290 mm TS-105 cassette.",
    ]
    for i, r in enumerate(rules):
        ax.text(7.2, 18.0 - i * 2.45, r, fontsize=5.85, color="#1e293b", va="center")


def _draw_panel_b(ax) -> None:
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((1.5, 1.5), 97, 97, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc="#ffffff", ec="#1e293b", lw=1.4))
    ax.add_patch(Rectangle((1.5, 86.2), 97, 12.3, fc="#1e3a8a", ec="#1e3a8a"))
    ax.text(3.5, 92.3, "B. COTS (OFF-THE-SHELF) DROP-IN INTEGRATION & DUAL-BMS BYPASS",
            color="#ffffff", fontsize=10.2, fontweight="bold", va="center")
    ax.text(96.5, 92.3, "15S vs 16S Check", color="#bfdbfe", fontsize=8.5, va="center", ha="right")

    # Cradle + Shim + COTS Pack diagram
    ax.add_patch(FancyBboxPatch((4.5, 34.0), 42.0, 44.0, boxstyle="round,pad=0.2,rounding_size=0.8",
                                fc="#e2e8f0", ec="#334155", lw=1.2))
    ax.text(25.5, 75.5, "TS-105B Cradle (160×290 mm)", fontsize=6.8, fontweight="bold", color="#0f172a", ha="center")
    # Shims
    ax.add_patch(Rectangle((6.5, 42.5), 5.0, 28.0, fc="#94a3b8", ec="#475569", lw=0.8, hatch="///"))
    ax.add_patch(Rectangle((39.5, 42.5), 5.0, 28.0, fc="#94a3b8", ec="#475569", lw=0.8, hatch="///"))
    ax.text(25.5, 37.8, "PA12-CF / EPDM Spacer Shims\n+ 0.5 mm Formex GK-17 Bottom Sheet", fontsize=5.6, color="#334155", ha="center")
    # COTS Pack block
    ax.add_patch(FancyBboxPatch((12.2, 43.0), 26.6, 27.5, boxstyle="round,pad=0.2,rounding_size=0.9",
                                fc="#dcfce7", ec="#15803d", lw=1.3))
    ax.text(25.5, 63.0, "COTS 48 V Pack\n(Internal Smart BMS)", fontsize=7.0, fontweight="bold", color="#14532d", ha="center")
    ax.text(25.5, 51.0, "e.g. Amorge 48V 24Ah 80A\n(CAN/RS485) or\nBioenno BLF-4820A\n(20 A bench test only!)",
            fontsize=5.2, color="#166534", ha="center", va="center", linespacing=1.25)
    # Retention straps (strictly outside text bands)
    ax.add_patch(Rectangle((11.5, 56.5), 28.0, 1.8, fc="#0f172a", ec="#0f172a"))
    ax.add_patch(Rectangle((11.5, 43.8), 28.0, 1.8, fc="#0f172a", ec="#0f172a"))

    # Wiring chain on right
    blocks = [
        (53.0, 62.0, 19.0, 12.0, "#fee2e2", "#dc2626", "SB50 / M6\n→ XT90S-F\nAdapter"),
        (76.5, 62.0, 18.5, 12.0, "#fef3c7", "#d97706", "External\n80 A MIDI\nFuse 498"),
        (76.5, 42.0, 18.5, 12.0, "#dbeafe", "#2563eb", "Hub 8L\n(XT90PW-M)\n+ 200W Fin"),
        (53.0, 42.0, 19.0, 12.0, "#f1f5f9", "#64748b", "BYPASS\ntitanstride\nbms_4l!"),
    ]
    for x0, y0, w, h, fc, ec, txt in blocks:
        ls = "--" if "BYPASS" in txt else "-"
        ax.add_patch(FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.2,rounding_size=0.7",
                                    fc=fc, ec=ec, lw=1.2, ls=ls))
        ax.text(x0 + w / 2, y0 + h / 2, txt, fontsize=5.9, fontweight="bold", color="#0f172a", ha="center", va="center")
    # Red X on Bypass BMS
    ax.plot([54.5, 70.5], [43.5, 52.5], color="#dc2626", lw=2.0, alpha=0.8)
    ax.plot([54.5, 70.5], [52.5, 43.5], color="#dc2626", lw=2.0, alpha=0.8)

    ax.annotate("", xy=(53.0, 68.0), xytext=(46.5, 68.0), arrowprops=dict(arrowstyle="->", color="#dc2626", lw=1.5))
    ax.annotate("", xy=(76.5, 68.0), xytext=(72.0, 68.0), arrowprops=dict(arrowstyle="->", color="#dc2626", lw=1.5))
    ax.annotate("", xy=(85.75, 54.0), xytext=(85.75, 62.0), arrowprops=dict(arrowstyle="->", color="#dc2626", lw=1.5))
    # CAN dashed tap
    ax.annotate("", xy=(76.5, 44.0), xytext=(39.0, 44.0),
                arrowprops=dict(arrowstyle="->", color="#0284c7", lw=1.0, ls="--",
                                connectionstyle="arc3,rad=0.22"))
    ax.text(62.5, 35.8, "CAN / RS485 Telemetry → Hub 8L (No Dual-BMS Conflict!)", fontsize=5.6, color="#0369a1", ha="center", fontweight="bold")

    # 15S vs 16S Warning Strip
    ax.add_patch(FancyBboxPatch((4.5, 6.0), 90.5, 22.0, boxstyle="round,pad=0.3,rounding_size=0.8",
                                fc="#fff7ed", ec="#ea580c", lw=1.2))
    ax.text(6.5, 24.4, "CRITICAL: 15S vs 16S REGEN CHOPPER THRESHOLD & COTS CHECK", fontsize=6.8, fontweight="bold", color="#9a3412")
    warns = [
        "• 15S LiFePO4 (48.0 V nom / 54.75 V max): Keep Hub 8L regen chopper at 56.4 V ON / 54.9 V OFF (default).",
        "• 16S LiFePO4 (51.2 V nom / 58.40 V max): MUST raise chopper TLV431 divider → 59.5 V ON / 58.0 V OFF (else constant dump heat!).",
        "• AVOID Dual-BMS Series: Do NOT feed a COTS BMS-equipped pack through titanstride_h48_bms_4l (false OV/UV/OC trip).",
        "• Current Warning: Standard consumer 48V packs (Bioenno BLF-4820A = 20 A cont) trip OCP on 150 kg peak gait (need ≥ 60–80 A).",
    ]
    for i, w in enumerate(warns):
        ax.text(6.5, 20.0 - i * 4.0, w, fontsize=5.55, color="#7c2d12", va="center")


def _draw_panel_c(ax) -> None:
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((1.5, 1.5), 97, 97, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc="#ffffff", ec="#1e293b", lw=1.4))
    ax.add_patch(Rectangle((1.5, 86.2), 97, 12.3, fc="#0f766e", ec="#0f766e"))
    ax.text(3.5, 92.3, "C. CELL / PACK SPEC & MARKET PRICE MATRIX (USD & KRW @ ₩1,400/$)",
            color="#ffffff", fontsize=10.0, fontweight="bold", va="center")

    headers = ["Option / Config", "Chem / Cells", "Energy", "Cont / Pk A", "Pack Mass", "Price (USD / KRW)", "Fit / Status"]
    col_x = [3.0, 24.5, 39.5, 48.0, 58.0, 66.5, 84.5]
    col_w = [21.5, 15.0, 8.5, 10.0, 8.5, 18.0, 12.5]

    rows = [
        ("DIY 15S4P 32700\n(Recommended OEM)", "LFP · 60× 6Ah", "1,152 Wh", "72 / 120 A", "~10.9 kg", "$327–$567\n(460k–790k KRW)", "Primary Fit\nTS-105 Bay"),
        ("DIY 15S2P EVE 33140\n(Half Welds!)", "LFP · 30× 15Ah", "1,440 Wh", "30 / 90 A*", "~9.8 kg", "$250–$495\n(350k–690k KRW)", "Best Alt\n1-Layer Drop"),
        ("COTS Bioenno\nBLF-4820A", "LFP · Ready", "960 Wh", "20 / 40 A", "9.5 kg", "$446–$470\n(624k–658k KRW)", "Bench / Light\nTEST ONLY"),
        ("COTS Amorge / Ind.\n48V 24Ah 80A LFP", "LFP · 15S/16S", "1,152 Wh", "60–80 A", "10–12 kg", "$300–$650\n(420k–910k KRW)", "Best COTS\n80 A Ready"),
        ("COTS BatterySpace\n48V 20Ah Ind.+Chg", "LFP · UL/Ind.", "960 Wh", "30–50 A", "~11 kg", "$800–$950+\n(1.12M–1.33M KRW)", "Commercial\nTurnkey"),
        ("COTS UPP 48V 24Ah\n(21700 Li-ion)", "NMC · 13S", "1,152 Wh", "60–80 A", "5.5–6.2 kg", "$380–$520\n(532k–728k KRW)", "Proto Only\nThermal Risk"),
    ]

    hy = 77.5
    ax.add_patch(Rectangle((3.0, hy - 3.5), 94.0, 7.2, fc="#e2e8f0", ec="#334155", lw=0.8))
    for cx, cw, h in zip(col_x, col_w, headers):
        ax.text(cx + cw / 2, hy, h, fontsize=5.8, fontweight="bold", color="#0f172a", ha="center", va="center")

    row_h = 10.6
    for idx, r in enumerate(rows):
        ry = hy - 3.5 - (idx + 1) * row_h
        fc = "#f8fafc" if idx % 2 == 0 else "#ffffff"
        if idx == 0:
            fc = "#ecfdf5"
        ax.add_patch(Rectangle((3.0, ry), 94.0, row_h, fc=fc, ec="#cbd5e1", lw=0.6))
        for cx, cw, val in zip(col_x, col_w, r):
            color = "#065f46" if (idx in (0, 1, 3) and val.startswith(("Primary", "Best"))) else "#1e293b"
            if "TEST ONLY" in val or "Thermal" in val:
                color = "#b91c1c"
            ax.text(cx + cw / 2, ry + row_h / 2, val, fontsize=5.55, color=color,
                    fontweight="bold" if (cx == col_x[0] or "Primary" in val or "TEST" in val) else "normal",
                    ha="center", va="center", linespacing=1.28)

    ax.text(3.2, 5.2, "*EVE 33140: 15 A (1C) std cont / 45 A (3C) peak per cell (≤10 s) → 2P = 30 A std cont / 90 A peak. "
                      "Charger 54.75 V 10 A sold separately: $50–$85 (std) / $90–$130 (IP67).",
            fontsize=5.25, color="#475569", va="center")


def main() -> int:
    fig = plt.figure(figsize=(16.0, 10.67), dpi=150, facecolor="#f1f5f9")
    fig.suptitle(
        "TitanStride-H48 (48 V Heavy Exoskeleton) — Battery Cell Spec, Pricing & Dual-Path Assembly Blueprint",
        fontsize=14.2, fontweight="bold", color="#0f172a", y=0.978,
    )
    fig.text(
        0.5, 0.950,
        "DIY Cell-by-Cell 15S4P 32700 / 15S2P EVE 33140  vs  COTS Off-the-Shelf 48 V Pack  |  Clean-Room Engineering Guide  |  Ref FX: ₩1,400 / USD",
        fontsize=9.2, color="#475569", ha="center",
    )

    ax_a = fig.add_axes([0.015, 0.025, 0.505, 0.905])
    ax_b = fig.add_axes([0.530, 0.465, 0.455, 0.465])
    ax_c = fig.add_axes([0.530, 0.025, 0.455, 0.425])

    _draw_panel_a(ax_a)
    _draw_panel_b(ax_b)
    _draw_panel_c(ax_c)

    out_png = OUT_DIR / "TitanStride_H48_Battery_Assembly_and_Wiring_Guide.png"
    out_svg = OUT_DIR / "TitanStride_H48_Battery_Assembly_and_Wiring_Guide.svg"
    fig.savefig(str(out_png), dpi=150, facecolor="#f1f5f9")
    fig.savefig(str(out_svg), facecolor="#f1f5f9")
    plt.close(fig)
    print(f"Saved {out_png.name} ({out_png.stat().st_size/1024:.1f} KB) & {out_svg.name} ({out_svg.stat().st_size/1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
