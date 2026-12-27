# 22. 사용자별 개인화 · HiLO (Human-in-the-Loop Optimization) · Locked-Weight RMA & 다회차 재활 감량 (`v1.47.0`)

> **요약:** 본 문서는 보행로봇이 **건강한 일반 보행자**와 **6대 보행장애 환자** 모두에게 개인별 최적 보조를 제공할 수 있도록 구축한 **28번째 스킬 [`gait-robot-user-personalization-hilo`](../skills/gait-robot-user-personalization-hilo/SKILL.md)** 의 개념, 수학적 모델, 안전·규제 설계(`FDA AI/ML PCCP`, `IEC 62304`, `IEC 80601-2-78`)를 정리한 문서입니다.

---

## 1. HiLO (Human-in-the-Loop Optimization)란?

**HiLO**는 **“사람을 최적화 루프 안에 직접 넣어(Human-in-the-Loop), 착용한 채로 걸어보며 나에게 가장 잘 맞는 보조 설정을 자동으로 찾아가는 기술”**입니다.

- **쉬운 비유:** 운동화나 안경을 맞출 때 한 번에 모든 사람을 만족시키는 단일 제품 대신, 전문가가 **"조금 더 일찍 밀어줄까요? 세기는 10% 낮출까요?"** 를 10~20번 빠르게 조정해 가장 편하고 걷기 쉬운 조합을 찾는 과정과 같습니다.
- **실제 동작:**
  1. 로봇이 **6개의 안전한 물리 파형 파라미터** $\theta = [t_{\text{onset}}, t_{\text{peak}}, t_{\text{rise}}, t_{\text{fall}}, \tau_{\text{peak}}, r_{L/R}]$ 로 보조를 제공합니다.
  2. 사용자가 1~2분 걸으면 센서가 **종합 비용 $J(\theta)$**(힘·에너지 추정치 + 좌우 비대칭 `Robinson SI` + 발 끌림 `MTC` 페널티 + 불편감)를 계산합니다.
  3. **베이지안 최적화(GP-BO)** 또는 **CMA-ES**가 Layer-0 안전 상자 안에서 다음 후보 파라미터를 제안하고, 불편·ROM 위반·발 끌림·피부 온도 `> 41°C`가 감지되면 **즉시 최적 안전 설정으로 롤백(`SAFETY_ROLLBACK`)** 합니다.

### 왜 착용 중 온라인 강화학습(Online RL) 대신 HiLO를 쓰나요?
| 비교 | 착용 중 Online RL (신경망 가중치 변경) | **HiLO + Locked-Weight RMA (권장)** |
| :--- | :--- | :--- |
| **안전성** | 탐색 중 예측 불가 과토크·낙상 위험 | **물리 상·하한 박스 + 1회 변화량 제한 + 즉시 롤백** |
| **의료기기 규제 (`IEC 62304`, `FDA PCCP`)** | 버전·재현성 상실로 승인 불가 | **신경망 가중치 SHA-256 동결 → 규제 친화적** |
| **수렴 속도** | 수백~수천 회 시행 필요 (환자 피로) | **10~20회 짧은 보행(5~15분)으로 수렴** |

---

## 2. 검증된 핵심 논문 성과
- **Zhang et al. (2017, *Science*, `10.1126/science.aal5054`):** **CMA-ES HiLO**로 발목 외골격 대사 비용 **`-24.2%`**
- **Ding et al. (2018, *Sci. Robotics*, `10.1126/scirobotics.aar5438`):** **Bayesian Optimization HiLO**로 소프트 고관절 외골격 타이밍·세기 개인화
- **Slade et al. (2022, *Nature*, `10.1038/s41586-022-05191-1`):** 병원 밖 실세계 휴대형 개인화 발목 외골격 **`-17%`**

---

## 3. 7개 지원 프로파일 (`healthy_daily_walk` + 6대 질환)
- **`healthy_daily_walk`** (`min_assist_floor = 10%`): 일반인의 보폭·속도에 맞춘 `< 3 kg` 일상 보행보조
- **`complete_sci`** (**`min_assist_floor = 60%` 잠금**): 붕괴 방지 하한 강제
- **`stroke_hemiparesis`**, **`foot_drop`**, **`cp_crouch`**, **`parkinsons_fog`**, **`geriatric_frailty`**

---

## 4. `uv` CLI 실행 예시

```bash
# 뇌졸중 편마비 환자 GP-BO 개인화 + C99/C++20 프로파일 출력
uv run python skills/gait-robot-user-personalization-hilo/scripts/hilo_personalization_engine.py \
  --demo --profile stroke_hemiparesis --optimizer bo --trials 18 --out-dir ./user_profile_out

# 건강한 일반 보행자 CMA-ES 개인화
uv run python skills/gait-robot-user-personalization-hilo/scripts/hilo_personalization_engine.py \
  --demo --profile healthy_daily_walk --optimizer cmaes --trials 24
```

> **면책 고지:** 본 엔진과 생성된 C99/C++20 프로파일은 연구·시뮬레이션·초기 프로토타이핑 목적이며, 실제 임상 적용 전 `IEC 80601-2-78` / `IEC 62304` / `ISO 14971` 검증 및 규제 당국 인허가가 필수입니다.
