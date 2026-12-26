#!/usr/bin/env python3
"""Unit tests for cad_3d_builds_engine.py (watertight meshes & STL/3MF/STEP/OBJ/SVG/BOM)."""

from __future__ import annotations

import csv
import json
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import cad_3d_builds_engine as eng  # noqa: E402


class TestCad3DBuildsEngine(unittest.TestCase):
    def test_all_profiles_watertight_positive_volume(self) -> None:
        for prof in ("complete_sci_12dof", "incomplete_qdd_6dof", "lightweight_hip_2dof"):
            asm = eng.build_exoskeleton_assembly(profile=prof, patient_mass_kg=95.0)
            self.assertTrue(asm["all_watertight"], f"{prof} has non-watertight part!")
            self.assertGreater(asm["total_parts"], 8)
            for p in asm["parts"]:
                m = p["metrics"]
                self.assertEqual(m["non_manifold_edges"], 0, f"{prof}/{p['id']} non-manifold")
                self.assertGreater(m["volume_cm3"], 0.0, f"{prof}/{p['id']} non-positive volume")

    def test_binary_stl_exact_byte_layout(self) -> None:
        asm = eng.build_exoskeleton_assembly("complete_sci_12dof")
        with tempfile.TemporaryDirectory() as td:
            stl_p = Path(td) / "assembly.stl"
            tri_cnt = eng.export_binary_stl(asm["parts"], stl_p)
            data = stl_p.read_bytes()
            self.assertEqual(len(data), 84 + 50 * tri_cnt)
            unpacked_cnt = struct.unpack("<I", data[80:84])[0]
            self.assertEqual(unpacked_cnt, tri_cnt)
            self.assertEqual(tri_cnt, asm["total_triangles"])

    def test_3mf_valid_zip_and_core_xml(self) -> None:
        asm = eng.build_exoskeleton_assembly("incomplete_qdd_6dof")
        with tempfile.TemporaryDirectory() as td:
            mf3_p = Path(td) / "assembly.3mf"
            eng.export_3mf(asm["parts"], mf3_p)
            with zipfile.ZipFile(mf3_p, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("[Content_Types].xml", names)
                self.assertIn("_rels/.rels", names)
                self.assertIn("3D/3dmodel.model", names)
                xml_txt = zf.read("3D/3dmodel.model").decode("utf-8")
                root = ET.fromstring(xml_txt)
                self.assertEqual(root.attrib.get("unit"), "millimeter")
                self.assertIn("basematerials", xml_txt)
                self.assertIn("displaycolor=", xml_txt)

    def test_step_ap214_iso_10303_structure(self) -> None:
        asm = eng.build_exoskeleton_assembly("lightweight_hip_2dof")
        with tempfile.TemporaryDirectory() as td:
            step_p = Path(td) / "assembly.step"
            eng.export_step_ap214(asm["parts"], step_p)
            txt = step_p.read_text(encoding="utf-8")
            for tok in ("ISO-10303-21;", "HEADER;", "DATA;", "CLOSED_SHELL", "FACETED_BREP", "END-ISO-10303-21;"):
                self.assertIn(tok, txt)

    def test_obj_and_mtl_index_integrity(self) -> None:
        asm = eng.build_exoskeleton_assembly("lightweight_hip_2dof")
        with tempfile.TemporaryDirectory() as td:
            obj_p = Path(td) / "assembly.obj"
            mtl_p = Path(td) / "assembly.mtl"
            eng.export_obj_and_mtl(asm["parts"], obj_p, mtl_p)
            v_count = 0
            f_max = 0
            for ln in obj_p.read_text(encoding="utf-8").splitlines():
                if ln.startswith("v "):
                    v_count += 1
                elif ln.startswith("f "):
                    idxs = [int(x) for x in ln.split()[1:]]
                    f_max = max(f_max, *idxs)
                    self.assertGreaterEqual(min(idxs), 1)
            self.assertEqual(f_max, v_count)
            self.assertIn("newmtl pelvis_frame", mtl_p.read_text(encoding="utf-8"))

    def test_custom_numeric_specs_propagate(self) -> None:
        a_small = eng.build_exoskeleton_assembly("complete_sci_12dof", custom_specs={"thigh_tube_od_mm": 32.0, "pelvis_width_mm": 310.0})
        a_big = eng.build_exoskeleton_assembly("complete_sci_12dof", custom_specs={"thigh_tube_od_mm": 46.0, "pelvis_width_mm": 410.0})
        t_small = next(p for p in a_small["parts"] if p["id"] == "thigh_tube_l")
        t_big = next(p for p in a_big["parts"] if p["id"] == "thigh_tube_l")
        self.assertGreater(t_big["metrics"]["size_mm"][0], t_small["metrics"]["size_mm"][0])
        self.assertGreater(t_small["stress_mpa"], t_big["stress_mpa"])

    def test_cutting_template_svg_contains_ruler_and_patterns(self) -> None:
        asm = eng.build_exoskeleton_assembly("complete_sci_12dof")
        with tempfile.TemporaryDirectory() as td:
            tpl_p = Path(td) / "cutting_drilling_templates.svg"
            svg = eng.export_cutting_drilling_template_svg(asm, tpl_p)
            self.assertTrue(svg.startswith("<svg"))
            for tok in ("100 mm REFERENCE BAR", "JointRing-6L", "THIGH TUBE", "CONCEPT"):
                self.assertIn(tok, svg)

    def test_export_all_10_fabrication_files_and_bom(self) -> None:
        asm = eng.build_exoskeleton_assembly("complete_sci_12dof")
        with tempfile.TemporaryDirectory() as td:
            paths = eng.export_all_fabrication_files(asm, td)
            self.assertEqual(len(paths), 10)
            self.assertIn("glb", paths)
            for p_str in paths.values():
                p = Path(p_str)
                self.assertTrue(p.exists(), f"Missing {p_str}")
                self.assertGreater(p.stat().st_size, 100)
            with Path(paths["bom_csv"]).open("r", encoding="utf-8") as cf:
                rows = list(csv.reader(cf))
            self.assertEqual(len(rows), asm["total_parts"] + 1)
            self.assertIn("Loctite 243", Path(paths["assembly_guide_md"]).read_text(encoding="utf-8"))

    def test_export_glb_binary_gltf2_valid(self) -> None:
        asm = eng.build_exoskeleton_assembly("lightweight_hip_2dof")
        with tempfile.TemporaryDirectory() as td:
            glb_p = Path(td) / "assembly.glb"
            tri_cnt = eng.export_glb(asm["parts"], glb_p)
            raw = glb_p.read_bytes()
            magic, ver, total_len = struct.unpack("<4sII", raw[:12])
            self.assertEqual(magic, b"glTF")
            self.assertEqual(ver, 2)
            self.assertEqual(total_len, len(raw))
            j_len, j_type = struct.unpack("<II", raw[12:20])
            self.assertEqual(j_type, 0x4E4F534A)
            gltf = json.loads(raw[20:20 + j_len].decode("utf-8"))
            self.assertEqual(gltf["asset"]["version"], "2.0")
            self.assertEqual(len(gltf["nodes"]), asm["total_parts"])
            self.assertEqual(len(gltf["materials"]), asm["total_parts"])
            self.assertEqual(tri_cnt, asm["total_triangles"])

    def test_import_stl_binary_and_ascii_roundtrip(self) -> None:
        asm = eng.build_exoskeleton_assembly("lightweight_hip_2dof")
        part = asm["parts"][0]
        with tempfile.TemporaryDirectory() as td:
            bin_stl = Path(td) / "part_bin.stl"
            eng.export_binary_stl([part], bin_stl)
            imp_bin = eng.import_stl(bin_stl)
            self.assertEqual(imp_bin["metrics"]["triangle_count"], part["metrics"]["triangle_count"])
            self.assertTrue(imp_bin["metrics"]["watertight"])
            # ASCII STL round-trip
            asc_lines = ["solid test_box"]
            vs = part["vertices"]
            for i0, i1, i2 in part["triangles"]:
                asc_lines += ["  facet normal 0 0 1", "    outer loop"]
                for idx in (i0, i1, i2):
                    v = vs[idx]
                    asc_lines.append(f"      vertex {v[0]} {v[1]} {v[2]}")
                asc_lines += ["    endloop", "  endfacet"]
            asc_lines.append("endsolid test_box")
            asc_stl = Path(td) / "part_asc.stl"
            asc_stl.write_text("\n".join(asc_lines), encoding="utf-8")
            imp_asc = eng.import_stl(asc_stl)
            self.assertEqual(imp_asc["metrics"]["triangle_count"], part["metrics"]["triangle_count"])
            self.assertTrue(imp_asc["metrics"]["watertight"])

    def test_import_obj_roundtrip(self) -> None:
        asm = eng.build_exoskeleton_assembly("lightweight_hip_2dof")
        with tempfile.TemporaryDirectory() as td:
            obj_p, mtl_p = Path(td) / "a.obj", Path(td) / "a.mtl"
            eng.export_obj_and_mtl(asm["parts"], obj_p, mtl_p)
            imp_parts = eng.import_obj(obj_p)
            self.assertEqual(len(imp_parts), asm["total_parts"])
            self.assertEqual(sum(p["metrics"]["triangle_count"] for p in imp_parts), asm["total_triangles"])

    def test_import_3mf_roundtrip(self) -> None:
        asm = eng.build_exoskeleton_assembly("incomplete_qdd_6dof")
        with tempfile.TemporaryDirectory() as td:
            mf3_p = Path(td) / "a.3mf"
            eng.export_3mf(asm["parts"], mf3_p)
            imp_parts = eng.import_3mf(mf3_p)
            self.assertEqual(len(imp_parts), asm["total_parts"])
            self.assertTrue(all(p["metrics"]["watertight"] for p in imp_parts))

    def test_custom_assembly_composer_from_json_spec(self) -> None:
        spec = {
            "name": "custom_qdd_enclosure",
            "parts": [
                {"id": "housing", "kind": "hollow_cylinder", "r_out_mm": 44, "r_in_mm": 32, "length_mm": 28, "axis": "x", "color_hex": "#38bdf8"},
                {"id": "pcb_ring", "kind": "hollow_cylinder", "r_out_mm": 43, "r_in_mm": 13, "length_mm": 2, "axis": "x", "color_hex": "#22c55e"},
                {"id": "cover", "kind": "box", "center_mm": [20, 0, 0], "size_mm": [8, 88, 88], "color_hex": "#f59e0b"},
            ],
        }
        asm = eng.build_custom_assembly_from_spec(spec)
        self.assertEqual(asm["total_parts"], 3)
        self.assertTrue(asm["all_watertight"])


if __name__ == "__main__":
    unittest.main()
