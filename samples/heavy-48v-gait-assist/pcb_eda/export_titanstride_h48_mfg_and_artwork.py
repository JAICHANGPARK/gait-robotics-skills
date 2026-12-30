#!/usr/bin/env python3
"""Export official KiCad 10 schematics, 2D/3D PCB artwork, Gerbers/Drill/CPL,
and turnkey PCBA ordering packages for TitanStride-H48 Rev 2.1 (all 3 Heavy-Class boards).

Outputs (repo-relative under samples/heavy-48v-gait-assist/):
  - pcb_eda/schematics_export/<board>_schematic.pdf & .svg (+ preview PNGs)
  - pcb_eda/artwork_renders/<board>_artwork_2d.svg
  - pcb_eda/artwork_renders/<board>_3d_top.png & _3d_bottom.png
  - pcb_eda/artwork_renders/TitanStride_H48_PCB_3D_Artwork_Sheet.png
  - pcb_eda/fab_gerbers/<board>/ (Gerbers, Excellon drill + map, CPL CSV)
  - fab_release/<board>/<board>_ORDERING_PACKAGE.zip
  - fab_release/PCBA_ORDERING_MANIFEST.json (strictly repo-relative paths for SL-7)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[3]
SAMPLE_DIR = REPO_ROOT / "samples" / "heavy-48v-gait-assist"
PCB_EDA_DIR = SAMPLE_DIR / "pcb_eda"
SCH_OUT_DIR = PCB_EDA_DIR / "schematics_export"
ART_OUT_DIR = PCB_EDA_DIR / "artwork_renders"
GERBER_ROOT = PCB_EDA_DIR / "fab_gerbers"
FAB_OUT_ROOT = SAMPLE_DIR / "fab_release"
KICAD_CLI = Path.home() / "Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
PACKAGER = REPO_ROOT / "skills/gait-robot-pcb-hardware-design/scripts/pcba_manufacturing_release_packager.py"

BOARDS: List[Dict] = [
    {
        "name": "titanstride_h48_hub_8l",
        "title": "Hub Mainboard 8L",
        "dims": "176 x 110 mm",
        "layers": 8,
        "copper_oz": "3 oz outer / 2 oz inner",
        "thickness_mm": 2.0,
        "gerber_layers": (
            "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu,"
            "F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts"
        ),
        "impedance_notes": (
            "IPC-6012 Class 3 Heavy-Class 8L (3 oz/2 oz); "
            "50 ohm RF; 90 ohm USB-D+/-; 100 ohm EtherCAT; 120 ohm CAN-FD/RS-485"
        ),
    },
    {
        "name": "titanstride_h48_joint_6l",
        "title": "Joint FOC Driver 6L",
        "dims": "OD 114 / ID 32 mm",
        "layers": 6,
        "copper_oz": "3 oz outer / 2 oz inner",
        "thickness_mm": 2.0,
        "gerber_layers": (
            "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,"
            "F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts"
        ),
        "impedance_notes": (
            "IPC-6012 Class 3 Heavy-Class 6L (3 oz/2 oz); "
            "120 ohm CAN-FD daisy-chain; Kelvin 4-wire shunt routing; dual 40A fuse"
        ),
    },
    {
        "name": "titanstride_h48_bms_4l",
        "title": "Smart BMS 15S4P 4L",
        "dims": "176 x 100 mm",
        "layers": 4,
        "copper_oz": "3 oz outer / 2 oz inner",
        "thickness_mm": 2.0,
        "gerber_layers": (
            "F.Cu,In1.Cu,In2.Cu,B.Cu,"
            "F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts"
        ),
        "impedance_notes": (
            "IPC-6012 Class 3 Heavy-Class 4L (3 oz/2 oz); "
            "80A/70VDC MIDI 498 fuse; 120 ohm CAN-FD; Kelvin dual 1mOhm shunts"
        ),
    },
]


def _run(cmd: List[str], cwd: Path = REPO_ROOT) -> None:
    print(">>", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, cwd=str(cwd), check=True)


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _export_schematic_preview_png(pdf_path: Path, out_png: Path) -> None:
    """Use macOS qlmanage to render a crisp PNG preview of the schematic PDF."""
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            ["qlmanage", "-t", "-s", "2000", "-o", td, str(pdf_path)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        produced = sorted(Path(td).glob("*.png"))
        if produced:
            shutil.copy2(produced[0], out_png)
            print(f"   preview PNG -> {out_png.relative_to(REPO_ROOT)}", flush=True)


def _build_3x2_artwork_sheet(manifest: Dict) -> Path:
    """Compose a 3-row x 2-col 3D PCB artwork sheet with engineering callout headers."""
    W, H = 2600, 2900
    canvas = Image.new("RGB", (W, H), (246, 248, 251))
    draw = ImageDraw.Draw(canvas)

    f_title = _load_font(44, bold=True)
    f_sub = _load_font(24, bold=False)
    f_hdr = _load_font(28, bold=True)
    f_badge = _load_font(20, bold=False)
    f_lbl = _load_font(22, bold=True)

    # Top banner
    draw.rectangle([0, 0, W, 130], fill=(17, 29, 48))
    draw.text((48, 26), "TitanStride-H48 Rev 2.1 — Heavy-Class 3 oz PCB 3D Artwork Sheet", fill=(255, 255, 255), font=f_title)
    draw.text(
        (48, 84),
        "Official KiCad 10 Raytraced Renders  |  IPC-6012 Class 3  |  FR-4 Tg170 (2.0 mm)  |  ENIG  |  3 oz Outer / 2 oz Inner Copper",
        fill=(186, 206, 232),
        font=f_sub,
    )

    by_name = {b["board"]: b for b in manifest["boards"]}
    margin_x = 48
    gap_x = 36
    cell_w = (W - 2 * margin_x - gap_x) // 2
    row_y0 = 165
    row_h = 880
    hdr_h = 62

    for idx, b in enumerate(BOARDS):
        name = b["name"]
        stats = by_name[name]
        y0 = row_y0 + idx * (row_h + 24)
        # Card background
        draw.rounded_rectangle([margin_x, y0, W - margin_x, y0 + row_h], radius=12, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        # Row header bar
        draw.rounded_rectangle([margin_x, y0, W - margin_x, y0 + hdr_h], radius=12, fill=(30, 48, 74))
        draw.rectangle([margin_x, y0 + hdr_h - 16, W - margin_x, y0 + hdr_h], fill=(30, 48, 74))
        draw.text(
            (margin_x + 24, y0 + 15),
            f"{b['title']}  ({name})  —  {b['dims']}  |  {b['layers']}L {b['copper_oz']}",
            fill=(255, 255, 255),
            font=f_hdr,
        )
        badge = (
            f"{stats['footprints']} FPs  |  {stats['unique_bom_lines']} BOM lines  |  "
            f"Unmapped: {len(stats['unmapped_parts'])}  |  DRC: {stats['drc_errors']}/{stats['drc_unconnected']}  |  "
            f"ERC: {stats['erc_errors']}"
        )
        tw = draw.textlength(badge, font=f_badge)
        draw.text((W - margin_x - tw - 24, y0 + 20), badge, fill=(134, 239, 172), font=f_badge)

        for col, side in enumerate(["top", "bottom"]):
            img_path = ART_OUT_DIR / f"{name}_3d_{side}.png"
            x0 = margin_x + col * (cell_w + gap_x)
            iy0 = y0 + hdr_h + 18
            box_w = cell_w - 24
            box_h = row_h - hdr_h - 74
            ix0 = x0 + 12

            draw.rectangle([ix0, iy0, ix0 + box_w, iy0 + box_h], fill=(238, 242, 247), outline=(226, 232, 240), width=1)
            im = Image.open(img_path).convert("RGB")
            im.thumbnail((box_w - 16, box_h - 16), Image.Resampling.LANCZOS)
            px = ix0 + (box_w - im.width) // 2
            py = iy0 + (box_h - im.height) // 2
            canvas.paste(im, (px, py))

            side_lbl = "TOP SIDE (F.Cu)" if side == "top" else "BOTTOM SIDE (B.Cu)"
            draw.text((ix0 + 16, iy0 + box_h + 10), side_lbl, fill=(30, 41, 59), font=f_lbl)

    # Footer
    draw.text(
        (48, H - 36),
        "Generated via official KiCad 10 kicad-cli pcb render --quality high --use-board-stackup-colors  |  Clean-room original design",
        fill=(100, 116, 139),
        font=f_badge,
    )
    out_sheet = ART_OUT_DIR / "TitanStride_H48_PCB_3D_Artwork_Sheet.png"
    canvas.save(out_sheet, format="PNG", optimize=True)
    print(f"   3x2 artwork sheet -> {out_sheet.relative_to(REPO_ROOT)}", flush=True)
    return out_sheet


def main() -> int:
    if not KICAD_CLI.exists():
        raise FileNotFoundError(f"kicad-cli not found at {KICAD_CLI}")

    SCH_OUT_DIR.mkdir(parents=True, exist_ok=True)
    ART_OUT_DIR.mkdir(parents=True, exist_ok=True)
    GERBER_ROOT.mkdir(parents=True, exist_ok=True)
    FAB_OUT_ROOT.mkdir(parents=True, exist_ok=True)

    packager_boards = []

    for b in BOARDS:
        name = b["name"]
        sch = PCB_EDA_DIR / f"{name}.kicad_sch"
        pcb = PCB_EDA_DIR / f"{name}.kicad_pcb"
        print(f"\n=== Exporting {name} ({b['layers']}L {b['copper_oz']}) ===", flush=True)

        # 1. Official Schematic PDF + SVG + preview PNG
        sch_pdf = SCH_OUT_DIR / f"{name}_schematic.pdf"
        _run([str(KICAD_CLI), "sch", "export", "pdf", "-o", str(sch_pdf), str(sch)])
        _export_schematic_preview_png(sch_pdf, SCH_OUT_DIR / f"{name}_schematic_preview.png")

        svg_tmp = SCH_OUT_DIR / f"_svg_{name}"
        if svg_tmp.exists():
            shutil.rmtree(svg_tmp)
        svg_tmp.mkdir(parents=True, exist_ok=True)
        _run([str(KICAD_CLI), "sch", "export", "svg", "-o", str(svg_tmp), str(sch)])
        svgs = sorted(svg_tmp.glob("*.svg"))
        if not svgs:
            raise RuntimeError(f"No schematic SVG generated for {name}")
        sch_svg = SCH_OUT_DIR / f"{name}_schematic.svg"
        shutil.move(str(svgs[0]), str(sch_svg))
        shutil.rmtree(svg_tmp)

        # 2. Official PCB 2D Artwork SVG (copper + silkscreen + outline)
        art_svg = ART_OUT_DIR / f"{name}_artwork_2d.svg"
        _run([
            str(KICAD_CLI), "pcb", "export", "svg",
            "-l", "F.Cu,B.Cu,F.SilkS,Edge.Cuts",
            "--page-size-mode", "2",
            "-o", str(art_svg),
            str(pcb),
        ])

        # 3. Official PCB 3D Raytraced Top & Bottom PNGs
        for side in ("top", "bottom"):
            out_png = ART_OUT_DIR / f"{name}_3d_{side}.png"
            _run([
                str(KICAD_CLI), "pcb", "render",
                "--side", side,
                "--quality", "high",
                "--use-board-stackup-colors",
                "--background", "opaque",
                "--width", "1600",
                "--height", "1100",
                "-o", str(out_png),
                str(pcb),
            ])

        # 4. Official Gerbers, Excellon Drill + Map, Pick-and-Place CPL
        gdir = GERBER_ROOT / name
        if gdir.exists():
            shutil.rmtree(gdir)
        gdir.mkdir(parents=True, exist_ok=True)
        _run([
            str(KICAD_CLI), "pcb", "export", "gerbers",
            "--layers", b["gerber_layers"],
            "--subtract-soldermask",
            "-o", str(gdir) + "/",
            str(pcb),
        ])
        _run([
            str(KICAD_CLI), "pcb", "export", "drill",
            "--format", "excellon",
            "--excellon-units", "mm",
            "--generate-map",
            "-o", str(gdir) + "/",
            str(pcb),
        ])
        pos_csv = gdir / f"{name}-all-pos.csv"
        _run([
            str(KICAD_CLI), "pcb", "export", "pos",
            "--format", "csv",
            "--units", "mm",
            "--side", "both",
            "-o", str(pos_csv),
            str(pcb),
        ])

        # Strictly repo-relative paths for SL-7 portability
        rel_base = "samples/heavy-48v-gait-assist"
        packager_boards.append({
            "name": name,
            "pcb": f"{rel_base}/pcb_eda/{name}.kicad_pcb",
            "gerbers": f"{rel_base}/pcb_eda/fab_gerbers/{name}",
            "pos_csv": f"{rel_base}/pcb_eda/fab_gerbers/{name}/{name}-all-pos.csv",
            "drc_json": f"{rel_base}/pcb_eda/{name}_drc.json",
            "erc_json": f"{rel_base}/pcb_eda/{name}_erc.json",
            "audit_json": f"{rel_base}/pcb_eda/{name}_passive_audit.json",
            "out_dir": f"{rel_base}/fab_release/{name}",
            "layers": b["layers"],
            "copper_oz": b["copper_oz"],
            "thickness_mm": b["thickness_mm"],
            "impedance_notes": b["impedance_notes"],
            "busbar_and_esd_notes": (
                "- **Chassis Grounding & ESD (IEC 61000-4-2 ±8 kV contact / ±15 kV air):** "
                "Mounting hole **`H4`** is isolated to net `CHASSIS_PE` (use M3 serrated star washer + ring lug to Al7075 frame); "
                "`H1–H3` use nylon/insulating standoffs to avoid 30–80 A motor return loops through the frame. "
                "Onboard parallel RC/TVS bleed network: **`R_PE_BLEED` (`1 MΩ` 1206 HV)** || **`C_PE_YCAP` (`1 nF / 2 kV` 1206)** || **`D_PE_TVS` (`SMBJ58CA`)** tied directly to solid `In1.Cu` `GND`.\n"
                "- **Exposed ENIG Copper Busbar Windows (`B.Mask`):** "
                + ("5× exposed ENIG strips (`CELL_48V`, `SHUNT_P`, `V48_OUT`, `FET_MID`, `GND`, 15–40 × 7 mm) — optional tin-plated `C11000` copper busbar (`2.0 × 6.0 mm`) solder reinforcement upgrades board from `32 A` cont / `80 A` peak to **`100 A+` continuous** while keeping 4L cost." if name == "titanstride_h48_bms_4l" else (
                   "2× exposed ENIG strips (`V48_RAW`, `GND`, 40 × 7 mm) for optional `C11000` copper busbar reinforcement." if name == "titanstride_h48_hub_8l" else
                   "Double-sided 6L `3 oz / 2 oz` annular stackup (`12× 2P` FETs + `5× M5` bolt-down lugs); no `B.Mask` busbar strip needed."))
                + ("\n- **Optional Medical-EMC Stackup Upgrade (`BMS`):** For extra CISPR 11 / IEC 60601-1-2 margin, `titanstride_h48_bms_4l` may be expanded to **6L (`Sig/GND/PACK_FUSED/FET/GND/Sig`)** (~1.7–2.2× fab cost)." if name == "titanstride_h48_bms_4l" else "")
            ),
            "post_processing_notes": (
                "- **Conformal Coating (`IPC-CC-830C`, `25–75 um`, UV tracer 100% blacklight check after ionic-clean flux wash):** "
                "**Silicone (`SR`, `HumiSeal 1C49/1C55`)** or **Urethane (`UR`, `HumiSeal 1A33`)** for hospital disinfectant & moisture resistance (optional **Acrylic `AR 1B73`** for frequent prototype rework).\n"
                "- **Mandatory Masking Keep-Outs:** All connector mating interiors (`XT90PW-M`, `XT60`, `JST-GH`, `RJ45`, `USB-C`, `microSD`, `SWD 10P`, `BOOT0`), tactile switches (`PWR`/`MODE`/`ARM`), `TMP117` sensing face, `H4 (CHASSIS_PE)` star-washer land, and `B.Mask` busbar strips (coat/pot AFTER busbar soldering).\n"
                "- **Via Protection (`IPC-4761 Type VII`):** Both-sides tented soldermask / resin-plugged & capped (`VIPPO`) on all `0.35 mm` stitching vias (`>90%` exposed surface copper eliminated).\n"
                "- **Physical Insulation & Enclosure Sealing:** Insert **`0.5 mm UL 94 V-0` polycarbonate sheet (`Formex GK-17` / `Nomex`)** beneath `Hub 8L` inside sealed **`IP54` bay (`EPDM` gasket + dust cable glands)** with external `TS-107` `200 W` finned heatsink isolated outside the PCB cavity; fit `UL 94 V-0` silicone terminal boots on high-current terminals.\n"
                "- **Electrical Fault-Cutoff Chain:** `BQ76952` `<100 us` HW SCD -> `80 A MIDI` -> dual `40 A` joint fuses -> `15 A` hub/charge fuse -> external signal-port PTC polyfuses."
                if name == "titanstride_h48_hub_8l" else
                "- **Conformal Coating (`IPC-CC-830C`, `25–75 um`, UV tracer 100% blacklight check after ionic-clean flux wash):** "
                "**Silicone (`SR`, `HumiSeal 1C49/1C55`, `-55~+200 C`)** for high thermal margin and gait-vibration flexibility.\n"
                "- **Mandatory Masking Keep-Outs:** All connector mating interiors (`XT90PW-M`, `XT60`, `JST-GH`, `SWD 10P`, `BOOT0`), tactile switches, `TMP117` sensing face, `H4 (CHASSIS_PE)` star-washer land, `M5/M6` lug bolted faces (over-coat/cap AFTER torquing), and all `5x B.Mask` copper busbar strips (coat/pot AFTER busbar soldering).\n"
                "- **Via Protection (`IPC-4761 Type VII`):** Both-sides tented soldermask / resin-plugged & capped (`VIPPO`) on all `0.35 mm` stitching vias (`>90%` exposed surface copper eliminated).\n"
                "- **Dual Physical Insulation (`48 V / 80 A`):** Apply **selective silicone potting** or **`UL 94 V-0` silicone terminal boots/caps** over `BMS 4L` bottom busbars, **`80 A MIDI 498` fuse**, and `M5/M6` lugs; insert **`0.5 mm UL 94 V-0` polycarbonate sheet (`Formex GK-17` / `Nomex`)** between `BMS 4L` bottom and battery/Al7075 chassis.\n"
                "- **Electrical Fault-Cutoff Chain:** `BQ76952` `<100 us` HW SCD -> `80 A MIDI` -> dual `40 A` joint fuses -> `15 A` hub/charge fuse -> signal-port PTC polyfuses."
                if name == "titanstride_h48_bms_4l" else
                "- **Conformal Coating (`IPC-CC-830C`, `25–75 um`, UV tracer 100% blacklight check after ionic-clean flux wash):** "
                "**Silicone (`SR`, `HumiSeal 1C49/1C55`, `-55~+200 C`)** on BOTH sides for high thermal margin and gait-vibration flexibility.\n"
                "- **Mandatory Masking Keep-Outs:** All connector mating interiors (`JST-GH`, `SWD 10P`, `BOOT0`), `H4 (CHASSIS_PE)` star-washer land, and `5x M5` lug bolted contact faces (over-coat/cap AFTER torquing).\n"
                "- **Via Protection (`IPC-4761 Type VII`):** Both-sides tented soldermask / resin-plugged & capped (`VIPPO`) on all `0.35 mm` stitching vias (`>90%` exposed surface copper eliminated).\n"
                "- **QDD Iron-Filing & Grease Isolation (`Joint 6L`):** Install **internal gear-to-PCB baffle + shaft oil seal** physically separating gear-wear iron filings & grease from the PCB cavity, and fit **`UL 94 V-0` silicone terminal boots** over all `5x M5` lugs.\n"
                "- **Electrical Fault-Cutoff Chain:** `BQ76952` `<100 us` HW SCD -> `80 A MIDI` -> dual `40 A` joint fuses -> `15 A` hub/charge fuse -> signal-port PTC polyfuses."
            ),
        })

    # 5. Run Turnkey PCBA Manufacturing Release Packager (relative paths!)
    cfg_path = FAB_OUT_ROOT / "_packager_config.json"
    manifest_path = FAB_OUT_ROOT / "PCBA_ORDERING_MANIFEST.json"
    cfg_path.write_text(
        json.dumps({"robot": "TitanStride-H48 Rev 2.1", "boards": packager_boards}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    _run([
        sys.executable, str(PACKAGER),
        "--config-json", str(cfg_path.relative_to(REPO_ROOT)),
        "--manifest-out", str(manifest_path.relative_to(REPO_ROOT)),
    ], cwd=REPO_ROOT)
    cfg_path.unlink(missing_ok=True)

    # Double-check manifest has zero absolute home paths
    m_txt = manifest_path.read_text(encoding="utf-8")
    home_tok = str(Path.home())
    if home_tok in m_txt:
        m_txt = m_txt.replace(str(REPO_ROOT) + "/", "").replace(home_tok, "~")
        manifest_path.write_text(m_txt, encoding="utf-8")
    manifest = json.loads(m_txt)

    # 6. Build combined 3x2 PCB 3D artwork summary sheet
    _build_3x2_artwork_sheet(manifest)

    # 7. Sanitize SVG metadata/paths if any contain absolute home paths (SL-7)
    home_tok = str(Path.home())
    for svg_file in list(SCH_OUT_DIR.glob("*.svg")) + list(ART_OUT_DIR.glob("*.svg")):
        txt = svg_file.read_text(encoding="utf-8", errors="ignore")
        if home_tok in txt:
            cleaned = txt.replace(str(REPO_ROOT) + "/", "").replace(home_tok, "~")
            svg_file.write_text(cleaned, encoding="utf-8")

    print("\n=== DONE: all_boards_ready_to_order =", manifest["all_boards_ready_to_order"], "===", flush=True)
    return 0 if manifest["all_boards_ready_to_order"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
