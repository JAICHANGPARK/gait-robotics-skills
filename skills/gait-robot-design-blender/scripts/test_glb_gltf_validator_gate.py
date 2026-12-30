#!/usr/bin/env python3
"""Pure-stdlib unit tests for glb_gltf_validator_gate.py (incl. negative tests)."""
from __future__ import annotations

import pathlib
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import glb_gltf_validator_gate as mod  # noqa: E402


class TestGlbGltfValidatorGate(unittest.TestCase):
    def test_01_valid_minimal_glb_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = mod.build_minimal_valid_glb(pathlib.Path(td) / "ok.glb")
            rep = mod.validate_glb_binary_stdlib(p)
            self.assertTrue(rep["ok"], rep)
            self.assertEqual(rep["errors"], [])
            self.assertEqual(rep["warnings"], [])
            self.assertEqual(rep["stats"]["triangles"], 1)
            self.assertEqual(rep["stats"]["vertices"], 3)

    def test_02_rejects_bad_magic_and_truncated_length(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = pathlib.Path(td) / "bad_magic.glb"
            bad.write_bytes(b"NOPE" + struct.pack("<II", 2, 24) + b"\x00" * 12)
            rep = mod.validate_glb_binary_stdlib(bad)
            self.assertFalse(rep["ok"])
            self.assertIn("bad_magic", " | ".join(rep["errors"]))

            trunc = mod.build_minimal_valid_glb(pathlib.Path(td) / "trunc.glb")
            trunc.write_bytes(trunc.read_bytes()[:-4])
            rep2 = mod.validate_glb_binary_stdlib(trunc)
            self.assertFalse(rep2["ok"])
            self.assertIn("length_mismatch", " | ".join(rep2["errors"]))

    def test_03_rejects_out_of_bounds_bufferview_and_empty_meshes(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as td:
            gltf = {
                "asset": {"version": "2.0"},
                "scenes": [{"nodes": [0]}],
                "nodes": [{}],
                "meshes": [],
                "buffers": [{"byteLength": 16}],
                "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 64}],
            }
            jb = json.dumps(gltf).encode("utf-8")
            jb += b" " * ((4 - len(jb) % 4) % 4)
            bb = b"\x00" * 16
            total = 12 + 8 + len(jb) + 8 + len(bb)
            p = pathlib.Path(td) / "bad_bounds.glb"
            p.write_bytes(
                struct.pack("<4sII", b"glTF", 2, total)
                + struct.pack("<II", len(jb), mod.CHUNK_JSON) + jb
                + struct.pack("<II", len(bb), mod.CHUNK_BIN) + bb
            )
            rep = mod.validate_glb_binary_stdlib(p)
            self.assertFalse(rep["ok"])
            joined = " | ".join(rep["errors"])
            self.assertIn("empty_meshes", joined)
            self.assertIn("bufferView_0_out_of_bounds", joined)

    def test_04_cli_demo_exits_zero(self) -> None:
        self.assertEqual(mod.main(["--demo"]), 0)


if __name__ == "__main__":
    unittest.main()
