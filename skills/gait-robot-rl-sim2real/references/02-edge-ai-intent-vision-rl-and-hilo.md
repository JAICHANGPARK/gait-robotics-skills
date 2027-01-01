# 02. Edge AI(의도·비전·RL·HiLO) 추론 예산 및 HOCBF 래핑

**Layer 1 (20–200 Hz)**에서는 실시간성이 보장되는 경량 딥러닝/강화학습 모델을 배치합니다. 핵심은 **주기 내 70% 이하 추론 시간(여유 30%+)**, **열·전력 예산 준수**, 그리고 **결정론적 안전 필터(HOCBF) 내부 래핑**입니다.

---

## 1. 대표 Edge AI 적용 분야

1. **보행 의도·지형·FOG 전조 예측 (TCN / Tiny Transformer):**
   - IMU·엔코더·sEMG 시계열 윈도우에서 **다음 보행 모드(평지/경사/계단)**와 **파킨슨 보행동결(FOG) 전조**를 선제 감지합니다.
   - 출력은 **클래스 확률 + 신뢰도(confidence ≥ 0.75)**이며, `150–250 ms` 히스테리시스 후 [`09-multi-terrain-walking-ramps-and-stairs.md`](../../gait-robotics-algorithms/references/09-multi-terrain-walking-ramps-and-stairs.md)의 **C1 코사인 블렌딩**을 호출합니다.
2. **RGB-D 비전 지형 선행 인식 (Vision Look-Ahead):**
   - 허리/대퇴부 소형 깊이 카메라로 **1–2보 앞 계단 단차·경사각·장애물**을 추론해 발이 닿기 전에 ROM과 토크 배율을 선제 전환합니다.
   - 특히 **완전마비(SCI 12-DOF)** 환자의 계단 코 걸림(trip) 방지에 효과적입니다.
3. **Sim-to-Real 강화학습 (RL) & HiLO 개인화:**
   - **Luo et al. (2024, *Nature*)**처럼 시뮬레이션에서 학습된 고관절 보조 정책을 온디바이스에 탑재하되, **정책 출력은 반드시 `Layer 0`의 Ames 2차 HOCBF·슬루율·토크 클램프 안쪽**을 통과해야 합니다.
   - 착용 후에는 **베이지안 최적화 / Contextual Bandit (HiLO)**로 소수 파라미터(피크 타이밍·강도·강성)만 환자 개인별로 미세 조정합니다.

---

## 2. 타깃 엣지 하드웨어 예산 비교

| 하드웨어 타깃 | 가용 RAM (AI 예산) | 대표 열/전력 예산 | 권장 모델 배치 |
| :--- | :---: | :---: | :--- |
| **`stm32n6_npu`** | `~4 MB` (INT8 SRAM) | `~1.5 W` | 초경량 TCN 의도·FOG·5모드 분류기 (카메라 없음) |
| **`jetson_orin_nano`** | `~4096 MB` | `~10–15 W` | TCN + RGB-D 비전 지형 선행 + RL 정책 + 소형 로컬 LLM |
| **`rpi5_cpu`** | `~2048 MB` | `~6–8 W` | 경량 TCN + RL 정책(ONNX) + 음성 STT 전처리 |

- **합격 기준:** `intent_ms + vision_ms + rl_ms <= 0.70 * control_period_ms` (`100 Hz` 주기 `10 ms` 기준 **`≤ 7.0 ms`**).
- [`scripts/edge_ai_and_clinical_report.py`](../scripts/edge_ai_and_clinical_report.py)로 즉시 예산 초과 여부를 검증할 수 있습니다.
