# Heavy-Duty 100 kg Complete-SCI 12-DOF Vision + RL Exoskeleton

`gait-robotics-skills` **13개 전체 스킬(`v1.15.0`)**을 end-to-end로 실행해 설계·코드 생성·컴파일·검증·실시간 MuJoCo 4.2.0 3D 시뮬레이션·온보드 RGB-D 계단 인식 GIF 렌더링까지 완료한 **성인 `100 kg / 1.80 m` 완전마비(SCI AIS A/B) 12-DOF 보행재활 외골격 프로젝트**입니다.

> **의료·규제 면책 고지**: 모든 코드, URDF/MJCF, PCB/전장 설계, RL 정책, 시뮬레이션 결과는 **연구·교육·시뮬레이션·프로토타이핑 전용**이며 인증된 의료기기가 아닙니다. 인체 착용 전 구조 FEA, HIL 벤치 시험, 공인 시험기관의 **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / IEC 62304 / ISO 14971** 검증 및 규제 인허가가 필수입니다.

## 주요 사양
- **환자 인체 치수**: `100.0 kg`, `1.80 m`, 골반폭 `0.37 m`, 대퇴 `0.44 m`, 하퇴 `0.44 m`, 발목높이 `0.075 m`, 발 `0.28 × 0.105 m`
- **구동/제어**: `80:1` 하모닉 드라이브 + NC 홀딩 브레이크, `12-DOF` (Hip P/R/Y, Knee P, Ankle P/R × 2), `1 kHz` DOB + Ames HOCBF + Zero-heap C++20/C99
- **비전/RL**: 전면 골반 하향 `-35°` RealSense D435i RGB-D (`ego_rgbd_cam`, 프라이버시 보호), Layer-0 HOCBF/NaN/워치독 실드 적용 동결 가중치 MLP
- **전원/PCB**: `48 V` SELV (`15S4P LiFePO4`, `1152 Wh`, `54.8 V max < 60 V`), `15 A` 퓨즈, `AWG 16`, 6층 `3 oz` PCB + Cauer RC 발열 모델

## 폴더 구조
- `software/`: 멀티터레인 제어기(Python/C++20/C99), 0–100% 연속+피크 토크 LUT(`torque_lut/`), CTC/DOB/HZD(`active_control/`), RL 드메인 랜덤화/HOCBF 실드(`rl/`), ROS 2 + Gazebo + Vision 16파일 패키지(`ros2_vision/`), 통합 C++20/C99 검증(`verify/`)
- `models/`: 카메라 장착 12-DOF URDF/MJCF (`flat`, `stairs/`, `slope/`), Blender CAD 사양, 액추에이터 사이징
- `hardware/`: FOC/CAN-FD/전력열 예산(`firmware/`), 모듈형 PCB/BOM/KiCad DRC/Ngspice(`pcb/`), 4-노드 Cauer 발열(`pcb/thermal/`), AI 아트워크 제약/atopile(`pcb/ai_artwork/`), 시스템 전장/하네스/Mermaid(`electrical/`), `100 kg` 통합 코디자이너(`codesign_100kg/`)
- `reports/`: 13개 스킬 전체 검증 JSON (`ankle_triple_fusion.json`, `ros2_vision_validation.json`, `rl_shield_stress.json`, `mujoco_3d_verification.json`, `vv_fmea_gate.json`, `clinical_mcid.json`, `llm_guardrail.json`, `vision_camera_design.json` 등)
- `sim/`: 오프라인 60 FPS HTML5 시뮬레이터(`gait_simulator.html`), `demo_mujoco_3d_sim.gif`, `demo_vision_rgbd_stairs.gif`, 정적 키프레임 PNG, `showcase_summary.json`

## 빠른 실행
```bash
open sim/gait_simulator.html
./software/verify/verify_all_cpp20
./software/verify/verify_all_c99
python3 software/python/normal_gait_controller.py --simulate --terrain all
uv run --with mujoco --with pillow --with matplotlib python3 sim/render_showcase_gifs.py
```

## v2.0 Reconciled Lightweight & Safe Upgrade Summary
- **Master BOM v2:** [hardware/master_bom_v2_lightweight.json](./hardware/master_bom_v2_lightweight.json)
- **Cable & Fire `I²t` Audit (5/5 PASS):** [hardware/electrical/cable_fire_protection_audit.json](./hardware/electrical/cable_fire_protection_audit.json)
- **Medical Certification Gap Report (37.5% — `CONFIG_BOM_CONSISTENCY PASS`):** [reports/MEDICAL_CERTIFICATION_GAP_REPORT.md](./reports/MEDICAL_CERTIFICATION_GAP_REPORT.md)

| 항목 | v1.0 | v2.0 |
| :--- | :--- | :--- |
| **배터리 팩 BOM 정합성** | `15S2P` vs `15S4P` (**FAIL**) | **`15S4P` 통일 (`PASS`, `5.02 h` 런타임)** |
| **케이블 규격 & 분기 퓨즈** | `W4/W5` 비굴곡 기본값 / 분기 퓨즈 없음 | **`W1 AWG 10`, `W2/W3 AWG 12`, `W4/W5 AWG 18 + 5 A eFuse` (`UL 3135 200°C`, `5/5 PASS`)** |
| **DC-Link 프리차지 (`48 V`, `2,200 µF`)** | 미지정 (`800.0 A` 돌입전류) | **`20 Ω` 프리차지 (`2.4 A`, `220 ms`, `2.53 J` PASS)** |
| **구조 소재 (`100 kg` 기준)** | 일반 프레임 | **`CFRP T700 (QI)` (`167.0 g` 대퇴 / `126.7 g` 하퇴) + GFRP 절연 + `Ti-6Al-4V` 하우징** |
| **전력 반도체 (`40 kHz`)** | 일반 Si MOSFET | **`EPC2302` 100 V eGaN (`3.00 W/6-FET`, `Q_rr=0 W`) / `OptiMOS 6 100 V` 백업** |
| **의료기기 인증 준비도** | `31.2%` (`PASS 2 / FAIL 8`) | **`37.5%` (`PASS 3 / FAIL 7` — 잔여 항목은 실물 시험·QMS·임상)** |

## Rev 5.0 Hardware & Clinical Control Upgrades
- **5-Board KiCad 10 + Kelvin Suite (`695 FPs · 0 DRC / 0 ERC / 0 MNN / 0 Unconnected / 0 Unmapped BOM · Min Via 0.20 mm`):**
  - `gait_exo_pelvic_hub_8l` (`235 FPs`): `STM32H743VIT6` exact DS12110 pins + `LAN9252 TQFP-64-1EP` (3×3 thermal vias) + `TPS563201DDCR` 3A buck + `LM5164DDAR` (`SOIC-8-1EP`) + `SS34` USB backfeed OR + `MDBT50Q-1MV2` + `BSC070N10LS5`/`TLV431DBZ` active regen chopper + dual NC fail-safe STO.
  - `gait_exo_joint_ring_6l` (`145 FPs`): `DRV8353RS` + `6× ISC036N10NM6` + `MKDS-3 45A` terminals + `BAT54A` HW STO diode-AND isolation + `STM32G474CEU6` exact pins + 3× phase RC snubbers + `FB_5V_PI` LC Pi-filter.
  - `gait_exo_bms_charger_4l` (`155 FPs`, `BQ76952 TQFP-48` + `BQ25756` + `SRP1245A` + `JST-XH` 250V + `STM32G431`), `gait_exo_foot_grf_4l` (`101 FPs`, `ADS1256 SSOP-28`), `gait_exo_crutch_ui_2l` (`59 FPs`, `STM32G031G8U6`).
- **Clinical Anti-Foot-Drag & 100 kg STS Firmware (`software/{c,cpp}/swing_clearance_sts.{h,hpp}`, `-Wall -Wextra -Werror` PASS):**
  - Pre-swing unloading gate (`GRF_swing < 10% BW`), DOB spasticity boost (`-33.5 → +54.4 mm` clearance), MAS 4 safe spasm yield (`> 65 Nm, 120 ms`).
  - Verified `100 kg` STS seat-off margin: **`1.42×`** (25° lean + 15% crutch) / **`1.39×`** (30° lean unassisted) against `120 Nm` QDD peak.

## Rev 7.1 Full 1:1 SSOT Synchronization (CAD ↔ eBOM ↔ URDF ↔ MuJoCo MJCF)
- **Complete Mechanical & Clinical Parity (`Rev 7.1`):** Integrated full clinical `ASM-500` foot hardware directly into [`hardware/brep_assemblies/exo12dof_full_assembly.py`](./hardware/brep_assemblies/exo12dof_full_assembly.py) — continuous `EPDM 65A` `15°/12°` rocker outsole, `4× 17-4PH` shear-beam GRF load cells + `4×` concentric `Ti-6Al-4V` `0.25 mm` overload stopper rings, full-length `ISO 10993` `EVA/Poron` footbed, coaxial forward-open heel cup + `FT-512` seated FSR, slotted forefoot width wings, and external `IP54` `FootGRF-4L` sensor pod.
- **Exact `eBOM` Split (`ASM-200B ×4` + `ASM-200C ×2`):** Updated both [`hardware/master_assembly_cad/master_assembly_ebom.json`](./hardware/master_assembly_cad/master_assembly_ebom.json) and [`release_dossier/stages/B_mech_ebom/master_assembly_ebom.json`](./release_dossier/stages/B_mech_ebom/master_assembly_ebom.json) to split `ASM-200B` (`Ø96 / THK RB6013 ×4`: Hip Yaw + Ankle DF) and **`ASM-200C` (`Ø68 / THK RB4010 ×2`: coaxial subtalar Ankle Inv/Ev)** — **`8` modules · `203` unique PNs · `2,164` parts · `1,154` ISO fasteners · `all_checks_ok: true`**.
- **Exact `URDF` + `3× MuJoCo MJCF` Kinematic Order (`flat`/`stairs`/`slope`):** Reordered parent→child joints to **`hip_roll → hip_pitch → hip_yaw → knee_pitch → ankle_pitch → ankle_roll`** matching `Rev 7.1` CAD 1:1 (`nq=25, nv=24, nu=12`, verified stepping in MuJoCo).
- **Real Full-Solid OCCT & SymPy Verification:** **`204` solids · `0` invalid · `1` connected component · `266` solid-pair intersection checks (`0` collisions) · `36/36` OCCT interface PASS (`2.000 mm` QDD gap across all 12 actuators + `THK` CRBs) · `91:1` Wolfrom PASS · `51.65 kg` · `9.337 MB` STEP** ([`exo12dof_full_assembly_audit.json`](./hardware/brep_assemblies/exo12dof_full_assembly_audit.json), [`exo12dof_interface_audit.json`](./hardware/brep_assemblies/exo12dof_interface_audit.json)).
- **Visual & Web Viewer Artifacts:** [`hardware/brep_assemblies/exo12dof_studio_cycles_showcase.png`](./hardware/brep_assemblies/exo12dof_studio_cycles_showcase.png) (Blender 5.3.1 Cycles/Embree PBR w/ translucent `100 kg` mannequin) · [`hardware/brep_assemblies/exo12dof_web_viewer.glb`](./hardware/brep_assemblies/exo12dof_web_viewer.glb) (`2.537 MB`, `0 errors / 0 warnings`).
