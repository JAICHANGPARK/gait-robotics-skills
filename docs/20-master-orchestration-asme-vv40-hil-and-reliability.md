# 20 — 통합 마스터 오케스트레이터 · ASME V&V 40 16-코너 불확실성 검증 · HIL 잔차 감사 & 27종 신뢰성 보증 (`v1.46.0`)

본 문서는 `gait-robotics-skills`의 **4대 현실적 한계**(원샷 통합 오케스트레이션 부재, 제조·노화·환자 변동 불확실성, 실물 HIL 잔차 비교, 출하 전 인간 사인오프 경계)를 해결하는 **Skill #27 [`gait-robot-master-orchestrator`](../skills/gait-robot-master-orchestrator/SKILL.md)**와 CI 상시 신뢰성 게이트를 정리합니다.

---

## 1. 단일 명령 End-to-End 파이프라인 (SSOT → Group A–E → 신뢰성 게이트)

1. **SSOT 파라미터 도출 (`build_robot_ssot`):** 6종 제품 프로파일(`complete_sci_12dof`, `stroke_hemiparesis_6dof`, `foot_drop_afo`, `parkinsons_fog_hip`, `cp_crouch_knee`, `lightweight_daily_hip`)에 대해 Winter (2009) 인체 치수, 감속비, 정격 전압(`48 V` / `21.6 V`), 피부 온도 한계(`41.0°C`), IEC 62304 등급을 단일 JSON으로 생성합니다.
2. **실제 서브프로세스 일괄 실행 (Groups A–E):** `generate_gait_software.py`(+ROS 2), 구조/피로·생체역학·조립 가이드(경량 시 벨트·DFM 포함), 전장 하네스·배터리/BMS·통신 SI·PrimePCB 20-Gate·발열 스트레스, BLE GATT(`56` UUID)·EMC/KC, MuJoCo 5대 시나리오·해부학 pHRI/MyoSuite·의료 인증 16-게이트·IEC 62304 10파일 생성 및 12-게이트 감사를 순차 실행합니다.
3. **ASME V&V 40-2018 16-코너 최악 공차 스윕 ($2^4 = 16$):** `{고온 구리권선 105°C, EOL 배터리 ESR ×1.25, 감속기 효율 ×0.92, 환자 체중 +10%}` 전 조합에서 `SVPWM ≤ 92%`, `V_bus_min ≥ cutoff`, `T_skin ≤ 41.0°C`, `P_skin ≤ 35.0 kPa`, `SF_static ≥ 2.0`을 검증합니다.
4. **HIL 다이나모미터 검증 프로토콜 & 잔차 비교기:** `hil_bench_protocol.json` (8대 시험), `hil_bench_template.csv` 자동 생성 및 `audit_sim_vs_hil_residuals(...)` (`Torque/Current RMSE ≤ 5%`, `V_bus 오차 ≤ 3%`, `E-Stop ≤ 5.0 ms`, `T_skin ≤ 41.0°C`)를 제공합니다.
5. **10대 교차 도메인 정합성 게이트 & SHA-256 무결성 매니페스트:** 모든 산출물의 SHA-256 체크섬을 `robot_ssot_manifest.json`에 기록하고, 실물/인간/공인시험소 필수 항목을 담은 `PRE_ORDER_HUMAN_SIGNOFF_CHECKLIST.md`를 자동 생성합니다.
6. **CI 상시 27-스킬 신뢰성 인증 (`verify_all_skills_reliability.py`):** 매 푸시/PR마다 27개 스킬 frontmatter, `py_compile`, 순수 stdlib 격리, 5종 매니페스트 버전 일치, 대표 2종(`complete_sci_12dof`, `lightweight_daily_hip`) 실전 End-to-End 오케스트레이션 통과, HIL 자체 검증 및 `rules/AGENTS.md` Rule 1–13 유무를 강제 검사합니다.

---

## 2. 실행 명령 (`uv`-First)

```bash
# 1) 완전마비 12-DOF 전신 재활 외골격 원샷 풀스택 패키지 생성
uv run python skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py \
  --profile complete_sci_12dof --height-cm 175 --mass-kg 95 --foot-eu 42 \
  --markets MFDS,FDA,EU_MDR --out-dir ./sci_robot_package

# 2) 초경량 일상 보행보조 로봇(< 3 kg) 원샷 풀스택 패키지 생성
uv run python skills/gait-robot-master-orchestrator/scripts/master_robot_orchestrator.py \
  --profile lightweight_daily_hip --height-cm 170 --mass-kg 70 --foot-eu 40 \
  --out-dir ./gaitlite_package

# 3) ASME V&V 40 16-코너 스윕 & 실측 HIL CSV 잔차 검증
uv run python skills/gait-robot-master-orchestrator/scripts/reliability_and_hil_trust_auditor.py \
  --profile complete_sci_12dof --out-dir ./hil_out --demo

# 4) 저장소 전체 27-스킬 신뢰성 인증 게이트 (CI 동일)
uv run python skills/gait-robot-master-orchestrator/scripts/verify_all_skills_reliability.py
```

---

## 3. 정직한 한계 및 인간/공인시험소 경계

이 파이프라인이 모든 디지털 게이트(`10/10` 교차 정합성, `16/16` ASME V&V 40, `12/12` IEC 62304 CM)를 통과하더라도 **공인 의료기기 인증을 대신하지는 않습니다.** SMT 발주 전 데이터시트 1:1 핀맵/재고 대조, 하우징 간섭 최종 검수, 실물 HIL 다이나모미터 측정, `10^6` 사이클 구조 피로 시험, 공인 챔버 EMC 및 식약처(MFDS)/FDA/EU MDR 인허가 시험·임상 IRB 승인은 반드시 인간 엔지니어와 공인 시험소를 통해 수행해야 합니다.
