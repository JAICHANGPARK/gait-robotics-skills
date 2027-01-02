#!/usr/bin/env python3
"""Unit tests for apple_pcb_layout_hygiene.py (pure Python 3 stdlib)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_pcb_layout_hygiene as hy  # noqa: E402


class TestApplePcbLayoutHygiene(unittest.TestCase):
    def test_01_apply_and_audit_clean_board(self) -> None:
        raw = (
            '(kicad_pcb (version 20260101)\n'
            '\t(setup\n\t\t(pad_to_mask_clearance 0)\n\t)\n'
            '\t(footprint "Fiducial:Fid1" (layer "F.Cu")\n'
            '\t\t(property "Reference" "FID1" (layer "F.Fab") (hide yes))\n\t)\n'
            '\t(footprint "Fiducial:Fid2" (layer "F.Cu")\n'
            '\t\t(property "Reference" "FID2" (layer "F.Fab") (hide yes))\n\t)\n'
            '\t(footprint "Fiducial:Fid3" (layer "F.Cu")\n'
            '\t\t(property "Reference" "FID3" (layer "F.Fab") (hide yes))\n\t)\n'
            '\t(footprint "TP:Pad" (layer "F.Cu")\n\t\t(property "Reference" "TP_1" (layer "F.SilkS"))\n\t)\n'
            '\t(footprint "TP:Pad" (layer "F.Cu")\n\t\t(property "Reference" "TP_2" (layer "F.SilkS"))\n\t)\n'
            '\t(footprint "TP:Pad" (layer "F.Cu")\n\t\t(property "Reference" "TP_3" (layer "F.SilkS"))\n\t)\n'
            '\t(footprint "TP:Pad" (layer "F.Cu")\n\t\t(property "Reference" "TP_4" (layer "F.SilkS"))\n\t)\n'
            '\t(footprint "R:R_0402" (layer "F.Cu")\n'
            '\t\t(property "Reference" "R1" (layer "F.Fab") (hide yes)\n\t\t)\n\t)\n'
            '\t(keepout (tracks not_allowed))\n'
            + '\t(via (at 1 1) (net 1))\n' * 22
            + ')\n'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "clean.kicad_pcb"
            p.write_text(raw, encoding="utf-8")
            self.assertTrue(hy.apply_matte_black_enig_stackup(p))
            rep = hy.audit_apple_hygiene(p)
            self.assertTrue(rep["all_checks_ok"], rep)

    def test_02_catches_dirty_silkscreen_and_missing_fids(self) -> None:
        raw = (
            '(kicad_pcb (version 20260101)\n'
            '\t(footprint "R:R_0402" (layer "F.Cu")\n'
            '\t\t(property "Reference" "R1" (at 0 0 0) (layer "F.SilkS")\n'
            '\t\t)\n\t)\n'
            '\t(footprint "RF:U_RF" (layer "F.Cu")\n'
            '\t\t(property "Reference" "U_RF" (layer "F.SilkS"))\n\t)\n'
            ')\n'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dirty.kicad_pcb"
            p.write_text(raw, encoding="utf-8")
            rep = hy.audit_apple_hygiene(p)
            self.assertFalse(rep["all_checks_ok"])
            self.assertFalse(rep["checks"]["matte_black_soldermask"])
            self.assertFalse(rep["checks"]["enig_surface_finish"])
            self.assertFalse(rep["checks"]["clean_passive_silkscreen"])
            self.assertFalse(rep["checks"]["global_fiducials_ge_3"])
            self.assertFalse(rep["checks"]["rf_keepout_present"])

    def test_03_clip_silk_cli_and_lazy_pcbnew(self) -> None:
        import subprocess
        script = Path(__file__).resolve().parent / "apple_pcb_layout_hygiene.py"
        r = subprocess.run([sys.executable, str(script), "--help"], check=True, capture_output=True, text=True)
        self.assertIn("--clip-silk-to-outline", r.stdout)
        self.assertIn("--silk-inset-mm", r.stdout)
        self.assertTrue(callable(hy.clip_silkscreen_to_board_outline))
        # Module stays pure stdlib at top level (pcbnew is NOT imported on module load)
        self.assertNotIn("pcbnew", sys.modules)


    def test_04_kicad10_multiline_black_soldermask(self) -> None:
        raw = (
            '(kicad_pcb (version 20260206)\n'
            '\t(setup\n'
            '\t\t(stackup\n'
            '\t\t\t(layer "F.Mask"\n'
            '\t\t\t\t(type "Top Solder Mask")\n'
            '\t\t\t\t(color "Black")\n'
            '\t\t\t\t(thickness 0.01)\n'
            '\t\t\t)\n'
            '\t\t\t(layer "B.Mask"\n'
            '\t\t\t\t(type "Bottom Solder Mask")\n'
            '\t\t\t\t(color "Black")\n'
            '\t\t\t\t(thickness 0.01)\n'
            '\t\t\t)\n'
            '\t\t\t(copper_finish "ENIG")\n'
            '\t\t)\n'
            '\t)\n'
            ')\n'
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "k10.kicad_pcb"
            p.write_text(raw, encoding="utf-8")
            rep = hy.audit_apple_hygiene(p, require_fiducials=False, require_ict=False)
            self.assertTrue(rep["checks"]["matte_black_soldermask"])
            self.assertTrue(rep["checks"]["enig_surface_finish"])


if __name__ == "__main__":
    unittest.main()
