# 16대 오픈소스 휴머노이드 강화학습 · Sim-to-Real · VLA 생태계 (`docs/07`)

> 보행 장애 재활·보조 외골격(`gait-robot-rl-sim2real`)에 직접 응용할 수 있는 **16개 핵심 오픈소스 휴머노이드 RL / Sim-to-Real / 모션 리타게팅 / 파운데이션 모델(VLA) 저장소**를 파이프라인 단계별로 정리한 레퍼런스입니다.  
> 출처: **Martin (`@0x_meden`, 2026-12-26)** *"16 open-source repos to train your own humanoid robot"* 및 리소스 허브 `https://freerobotics.vercel.app`.

---

## 1. 파이프라인 단계별 16개 오픈소스 저장소

### Stage 1 — GPU 물리 시뮬레이터 & 표준 MJCF 모델 (3개)

| # | 저장소 | 핵심 역할 | 하체 보행 외골격 응용 포인트 |
| :-: | :--- | :--- | :--- |
| **1** | [`isaac-sim/IsaacLab`](https://github.com/isaac-sim/IsaacLab) | 차세대 GPU 병렬 로봇 학습 프레임워크 (`4096+` 병렬 환경) | 신규 외골격 RL 학습 기본 권장 백엔드 (계단/경사 커리큘럼 + pHRI Domain Randomization) |
| **2** | [`google-deepmind/mujoco_playground`](https://github.com/google-deepmind/mujoco_playground) | JAX/MJX 기반 GPU MuJoCo Sim-to-Real (Colab 친화적) | 빠른 보행 정책 프로토타이핑 및 `gait-robot-design-blender` MJCF 직결 검증 |
| **3** | [`google-deepmind/mujoco_menagerie`](https://github.com/google-deepmind/mujoco_menagerie) | 검증된 고품질 로봇 MJCF 모델 컬렉션 | 관성/접촉/액추에이터 XML 구조 벤치마크 및 외골격 커프-지면 접촉 파라미터 참조 |

### Stage 2 — RL 로코모션 & 모방학습 벤치마크 (5개)

| # | 저장소 | 핵심 역할 | 상태 / 주의사항 |
| :-: | :--- | :--- | :--- |
| **4** | [`leggedrobotics/legged_gym`](https://github.com/leggedrobotics/legged_gym) | RL 보행 제어 + 지형 커리큘럼 표준 레퍼런스 | **Legacy Isaac Gym** — 신규 프로젝트는 `IsaacLab` 이식 권장 |
| **5** | [`unitreerobotics/unitree_rl_gym`](https://github.com/unitreerobotics/unitree_rl_gym) | Unitree G1 보행 정책 고속 학습 템플릿 | **Legacy Isaac Gym** — 보상 항·관측 설계 레퍼런스 활용 |
| **6** | [`roboterax/humanoid-gym`](https://github.com/roboterax/humanoid-gym) | Zero-shot Sim-to-Real 휴머노이드 RL 프레임워크 | **Legacy Isaac Gym** — 주기적 위상 시계(phase clock)·보상 설계 참조 |
| **7** | [`carlosferrazza/HumanoidBench`](https://github.com/carlosferrazza/HumanoidBench) | 전신 27개 태스크 벤치마크 (`walk, reach, lift`) | 보행-조작 복합 균형 평가 태스크 설계 참조 |
| **8** | [`robfiras/loco-mujoco`](https://github.com/robfiras/loco-mujoco) | MuJoCo 기반 모방학습(IL) 로코모션 벤치마크 | 정상 보행 데이터(Rancho Los Amigos / AMP) 모방 보상 구축에 직결 |

### Stage 3 — 모션 리타게팅, 낙상/기립 복구 & 물리 정렬 (3개)

| # | 저장소 | 핵심 역할 | 하체 보행 외골격 응용 포인트 |
| :-: | :--- | :--- | :--- |
| **9** | [`YanjieZe/GMR`](https://github.com/YanjieZe/GMR) | General Motion Retargeting (인간 모션 -> 로봇) | 정상인/환자 보행 모션캡처 데이터를 개인별 대퇴/하퇴 길이에 맞춰 리타게팅 |
| **10** | [`ZhengyiLuo/PHC`](https://github.com/ZhengyiLuo/PHC) | Perpetual Humanoid Control (모션 추적 & 기립 복구) | 앉기→서기(STS) 및 외란 회복 모션 추적 정책 참조 (※ **사람 착용 시 급격한 기립 복구 금지!**) |
| **11** | [`LeCAR-Lab/ASAP`](https://github.com/LeCAR-Lab/ASAP) | Aligning Simulation and Real Physics (고동적 Sim2Real 정렬) | 실측 액추에이터·마찰 오차를 보정하는 residual delta-action 모델링 기법 적용 |

### Stage 4 — 전신 원격조종, 다중 모드 제어 & End-to-End 배포 (3개)

| # | 저장소 | 핵심 역할 | 하체 보행 외골격 응용 포인트 |
| :-: | :--- | :--- | :--- |
| **12** | [`LeCAR-Lab/human2humanoid`](https://github.com/LeCAR-Lab/human2humanoid) | 실시간 전신 원격조종(Teleop) 파이프라인 | 치료사 시범·실시간 목표 궤적 추종 보조 모드 연구에 활용 |
| **13** | [`NVlabs/HOVER`](https://github.com/NVlabs/HOVER) | 다중 모드 전신 컨트롤러 (`loco / teleop / whole-body`) | 평지·경사·계단·STS 모드 간 매끄러운 블렌딩 구조 참조 |
| **14** | [`amazon-far/holosoma`](https://github.com/amazon-far/holosoma) | 휴머노이드 학습 + 실기 배포 End-to-End 스택 | `gait-robot-rl-sim2real`의 C++20/C99 배포 파이프라인 아키텍처 벤치마크 |

### Stage 5 — 휴머노이드 파운데이션 모델(VLA) & 실기 SDK (2개)

| # | 저장소 | 핵심 역할 | 하체 보행 외골격 응용 포인트 |
| :-: | :--- | :--- | :--- |
| **15** | [`NVIDIA/Isaac-GR00T`](https://github.com/NVIDIA/Isaac-GR00T) | 휴머노이드 파운데이션 모델 (Vision-Language-Action) | **Layer 2(`1–10 Hz`)** 고수준 의도/지형 해석 참조 — **저수준 토크 직결 금지!** |
| **16** | [`unitreerobotics/unitree_sdk2`](https://github.com/unitreerobotics/unitree_sdk2) | 실물 하드웨어 제어 SDK (`stand()/walk()` 저수준/고수준 API) | `ros2_control` + 저수준 CAN-FD/EtherCAT 안전 래퍼 API 패턴 비교 참조 |

---

## 2. 휴머노이드 RL vs 환자 착용형 보행 외골격의 필수 안전 차이

> **핵심 불변 규칙 (`gait-robot-rl-sim2real`):**  
> 이족 휴머노이드 로봇은 **넘어진 뒤 격렬하게 기립 복구(`PHC` 등)** 할 수 있지만, **완전·불완전마비 환자가 착용한 의료용 외골격**에서는 급격한 토크 스파이크가 골절·탈구·관절 과신전으로 직결됩니다.

1. **Legacy Isaac Gym 경고 (#4–#6):** `legged_gym`, `unitree_rl_gym`, `humanoid-gym`은 구버전 Isaac Gym에 의존합니다. **새 프로젝트는 `IsaacLab` 또는 `mujoco_playground`** 위에서 학습하세요.
2. **Layer-0 결정론적 안전 실드 필수:** 모든 RL/VLA 출력은 **Layer 1(`50–200 Hz`) 잔차 토크(`±max_residual_nm`)** 로 제한하고, **Layer 0(`1 kHz`) Ames 2nd-order HOCBF + `NaN`/`Inf` 거부 + Watchdog(`<= 15 ms`) + 슬루율/피크 토크 클램프** 안에서만 실행합니다.
3. **고정 가중치(Locked Weights) 원칙:** 임상·인체 착용 중 **온라인 RL 가중치 업데이트는 엄격히 금지**됩니다 (`IEC 62304 / ISO 14971 / IEC 80601-2-78`).
4. **연계 스크립트:**
   - [rl_env_and_dr_builder.py](../skills/gait-robot-rl-sim2real/scripts/rl_env_and_dr_builder.py) — pHRI/액추에이터/지형 Domain Randomization 빌더
   - [rl_policy_shield_and_export.py](../skills/gait-robot-rl-sim2real/scripts/rl_policy_shield_and_export.py) — Layer-0 HOCBF 실드 + Zero-Heap C++20/C99 MLP 내보내기

---

## 3. 참고 링크

- FreeRobotics Hub: `https://freerobotics.vercel.app`
- 관련 딥리서치: [04-advanced-control-neurointerfaces-and-ai.md](./04-advanced-control-neurointerfaces-and-ai.md)
- 관련 스킬: [gait-robot-rl-sim2real](../skills/gait-robot-rl-sim2real/SKILL.md)
