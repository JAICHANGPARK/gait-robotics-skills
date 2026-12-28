# Shift-Left Cross-Domain Verification Architecture (`Rev 6.4` · `docs/36`)

This document defines the **Shift-Left (`Design-Time → Pre-Route → Pre-Commit → CI`)** verification architecture for `gait-robotics-skills`. Instead of discovering `2×MOPP` keepout collisions after 45 s of autorouting, gear-ratio drift during release review, or hardcoded local paths after pushing to GitHub Actions, **10 deterministic cross-domain contract gates (`SL-1`..`SL-10`)** fail fast in **~3 seconds**.

---

## 1. Shift-Left Execution Stages

| Stage | Trigger | Enforcement | Typical Catch Latency |
| :--- | :--- | :--- | :---: |
| **Design-Time** | During authoring / agent edits | Rule 16 ([`rules/AGENTS.md`](../rules/AGENTS.md)) + direct CLI invocation | `< 1 s` |
| **Pre-Route (PCB)** | Before calling Kelvin autorouter | `_assert_no_pads_in_keepouts()` in [`build_exo12dof_kicad_suite.py`](../samples/exo-12dof-sci-rehab/hardware/eda_kicad_pro/build_exo12dof_kicad_suite.py) | `< 0.2 s` (saves ~45 s/run) |
| **Pre-Commit** | Every local `git commit` | `.git/hooks/pre-commit` installed via [`scripts/install_shift_left_hooks.sh`](../scripts/install_shift_left_hooks.sh) | `< 1 s` |
| **CI Fail-Fast** | Every push/PR to `main` | First verification step in [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) + Check #8 in [`verify_all_skills_reliability.py`](../skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py) | `< 1 s` |

---

## 2. The 10 Contract Gates (`SL-1` .. `SL-10`)

Implemented in pure Python 3 stdlib: [`shift_left_contract_gate.py`](../skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py) (tested by [`test_shift_left_contract_gate.py`](../skills/gait-robot-master-orchestrator/scripts/test_shift_left_contract_gate.py)).

| Gate | Contract Checked | Real-World Failure Prevented |
| :--- | :--- | :--- |
| **`SL-1`** | **`CAD ↔ eBOM ↔ 3DP` SSOT Parity** | Recomputes exact Wolfrom planetary ratio (`Z_s1=36, Z_p1=18, Z_r1=72, Z_p2=15, Z_r2=69` → `23.00:1`), checks `6× M6 Gr 12.9` bolts, verifies all 12 Rev 6.3 safety/sensor solids (`QDD_225B`, `PEL_127/128/129`, `THG_313`, `SHK_411`, `FT_512`, `FT_504B_*`) in both B-Rep scripts and `PRINT_3DP_MANIFEST.json` (`watertight == fits_250mm == exported_stl_files`). |
| **`SL-2`** | **`Firmware ↔ PCB` Port & `7/7` DRC Parity** | Ensures `cuff_fit_safety_interlock.h` ↔ `J_CUFF_FIT` (`PelvicHub-8L`) and `paralytic_shoe_foot_contact.h` ↔ `J_HEEL_CUP` (`FootGRF-4L`) stay physically wired, and all 7 `*_drc.json` reports have `err=0, unc=0`. |
| **`SL-3`** | **PCB Keepout (`2×MOPP` / RF) Pad Clearance** | Pure-Python S-expression parser over all 7 `.kicad_pcb` files verifying zero copper pads lie inside any track-prohibited keepout rectangle (with KiCad Y-down rotation transform). |
| **`SL-4`** | **Clinical Safety Constants SSOT** | Checks `CUFF_FSR_MIN_KPA = 2.5`, `CUFF_FSR_STATIC_MAX_KPA = 4.2` (`≤ 4.27 kPa / 32 mmHg` Landis capillary limit), `CUFF_FSR_MAX_KPA = 25.0`, `CUFF_STATIC_RELIEF_S = 1800.0` match identically between C99 firmware and MuJoCo simulator. |
| **`SL-5`** | **Zero-Heap C99 `-Werror` Compile** | Syntax-compiles all `samples/*/software/*.h` headers with `cc -std=c99 -Wall -Wextra -Werror`. |
| **`SL-6`** | **Clean-Room Originality & IP Hygiene** | Calls [`ip_cleanroom_auditor.py`](../skills/gait-robot-design-blender/scripts/ip_cleanroom_auditor.py) (`scan_repo` + `check_cleanroom_policies`), enforcing `0` competitor imitation or trademark closure lock-in violations. |
| **`SL-7`** | **Portable Repo-Relative Paths** | Scans tracked non-binary files (excluding `.github/workflows/ci.yml` and `samples/_archive/`) for hardcoded local home or OS temp-folder paths. |
| **`SL-8`** | **Markdown Link Integrity** | Verifies all relative Markdown hyperlinks across tracked `*.md` files resolve on disk. |
| **`SL-9`** | **Skill Python AST Bug Hygiene** | Scans all `skills/**/*.py` for `SyntaxWarning`/`SyntaxError`, duplicate top-level `def`/`class`, duplicate dict keys, mutable default arguments, bare `except:`, and undefined names. |
| **`SL-10`** | **Biomechanical Gait Motion Quality** | Audits all 6 gait profiles (`healthy_normal`, `complete_sci_exo`, `incomplete_sci_aan`, `stroke_hemiparesis`, `parkinsons_fog`, `cp_crouch`): `0.00 mm` stance-IK slip, `0` ROM violations, `C¹` loop, pelvis↔thorax counter-rot, VOR head stab, and shoulder→elbow→wrist follow-through lag ([`docs/37`](37-biomechanical-gait-naturalness-ik-fk-and-motion-audit.md)). |

---

## 3. Concrete Defects Caught & Fixed in `Rev 6.4`

1. **9 Simulation JSON Reports With Hardcoded Local Paths (CI Break):** All 9 reports under `samples/exo-12dof-sci-rehab/sim/` contained machine-specific absolute paths (`assets/...` and temp contact-sheet paths). All 9 JSONs were converted to portable repo-relative POSIX paths, and all **9 MuJoCo render scripts** under `skills/gait-robot-interactive-simulator/scripts/` were updated to emit relative paths permanently.
2. **`2×MOPP` Keepout Pre-Route Guard (`PelvicHub-8L` Class of Bug):** Prevents placing any SMD/TH pad inside a `tracks not_allowed` rule area before invoking Kelvin autorouting (the exact root cause of the earlier `D_CUFF_ESD` `unc=1` routing stall in `Rev 6.3`).
3. **12 Bugs Eliminated Across All 28 Skills (`SL-9` AST & CLI Audit):**
   - **3 AST/silent bugs fixed:** shadowed duplicate `'mech_fatigue'` key in `medical_cert_gap_auditor.py`, missing `import math` in `ai_pcb_artwork_planner.py`, and stale undefined `qpos_a` reference in `render_myosuite_foot_sensor_failure_fallback.py`.
   - **6 CLI `--help` crashes fixed:** moved `argparse.parse_args()` before `from PIL import ...` in 6 `render_*.py` scripts under `skills/gait-robot-interactive-simulator/scripts/`.
   - **3 CLI `--demo` failures fixed:** made `--demo` runnable standalone with safe defaults (`tempfile` output dirs) in `assembly_guide_generator.py`, `lego_manual_booklet_generator.py`, and `iso_drawing_engine.py`.

---

## 4. Local Setup & CLI

```bash
# Install local Git pre-commit hook (runs all 8 gates automatically in < 1 s)
bash scripts/install_shift_left_hooks.sh

# Run manually anytime
uv run python skills/gait-robot-master-orchestrator/scripts/shift_left_contract_gate.py
```

> **Verification Boundary:** Passing `SL-1..SL-10` guarantees fast, repeatable digital contract integrity across CAD, eBOM, PCB, firmware, simulation, IP hygiene, and CI portability. Physical FEA, dynamometer HIL, `IEC 60601-1 / 80601-2-78` lab testing, `ISO 10993`, `ISO 14971`, and formal patent-attorney FTO remain separate mandatory gates prior to clinical or commercial deployment.
