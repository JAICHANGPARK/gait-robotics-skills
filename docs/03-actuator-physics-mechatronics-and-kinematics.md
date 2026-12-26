# 03. 구동기 물리, 메카트로닉스 및 관절 정렬 오차(Misalignment) 보상

고성능 보행 로봇의 하드웨어는 **전자기 스케일링 법칙(출력 밀도 vs 발열)**, **반사 관성(역구동성)**, **기구학적 정렬 호환성**의 삼각 균형으로 설계합니다.

---

## 1. 전자기 스케일링 법칙과 QDD / SEA 구동기 물리

### 공극 반경(Gap Radius) 스케일링
BLDC 모터의 발생 토크는 전단 응력($\sigma$), 공극 반경($r_{\text{gap}}$), 적층 길이($L$)에 대해:

$$\tau \propto r_{\text{gap}}^2 \cdot L$$

- **설계 결론:** 같은 질량이라면 가늘고 긴 모터보다 **지름이 크고 얇은 팬케이크형 아웃러너(large gap radius)**가 모터 상수 $K_m = K_t / \sqrt{R}$ 및 토크/질량 밀도가 훨씬 높습니다.
- **동손과 감속비 트레이드오프:**
  $$P_{\text{cu}} = \left(\frac{\tau_{\text{joint}}}{N \cdot \eta \cdot K_m}\right)^2, \qquad J_{\text{ref}} = N^2 \cdot J_{\text{rotor}}$$
  - 감속비 $N$을 높이면 동손은 $1/N^2$로 줄지만, **반사 관성 $J_{\text{ref}}$는 $N^2$로 폭증**해 역구동성과 충격 흡수력이 무너집니다.
- **핵심 문헌:**
  - **Pratt & Williamson (1995, *IROS*):** Series Elastic Actuators (DOI: `10.1109/IROS.1995.525827`) — 직렬 스프링으로 충격 절연 및 정밀 힘 제어.
  - **Wensing et al. (2017, *IEEE T-RO*):** Proprioceptive Actuator Design (DOI: `10.1109/TRO.2016.2640183`) — 대구경 모터 + 저감속(QDD)으로 높은 역구동성·충격 내성·전류 기반 토크 제어 달성.
  - **Yu et al. (2020, *IEEE/ASME TMECH*):** Lightweight QDD Hip Exoskeleton (DOI: `10.1109/TMECH.2020.2995134`) — 초경량 고관절 외골격에서의 QDD 실용성 입증.

---

## 2. 관절 정렬 오차(Misalignment) 보상 분류체계: Näf et al. (2019)

*Misalignment Compensation for Full Human-Exoskeleton Kinematic Compatibility: State of the Art and Evaluation* (*Applied Mechanics Reviews*, DOI: `10.1115/1.4042523`)는 정렬 오차 보상 기구를 **4가지 범주**로 체계화합니다.

| 보상 전략 | 기구 방식 | 장점 | 단점 / 주의점 |
| :--- | :--- | :--- | :--- |
| **1. 수동 정렬(Manual Alignment)** | 착용 전 텔레스코픽·슬롯 조정 | 단순, 경량, 저렴 | 착용 중 ICR 이동/커프 슬립 미보상 |
| **2. 순응성/소프트 요소(Compliant Elements)** | 탄성 직물/엘라스토머/보우덴 케이블 | 극경량, 높은 착용감 | 토크 전달 손실·지연(Yandell 2017: ~25%) |
| **3. 수동 자유도 추가(Passive DOFs)** | `1R+1P`, `2R+1P`, Oldham/Schmidt 커플링 | 과구속 해소, 착용 오차 자동 흡수 | 측면 부피·질량·기구 복잡도 증가 |
| **4. 원격 회전 중심(RCM / Polycentric)** | 다절 링크로 생체 다중심 궤적 근사 | 해부학 궤적 일치도 최상 | 가공 공차 민감, 링크 간섭 관리 필요 |

> **설계 원칙:** 병원용 **완전마비 고강성 프레임**은 `1R+1P` 수동 자유도 + 정밀 텔레스코픽 조정으로 관절 부하를 줄이고, **일상 경량 보조기**는 순응성 커프와 짧은 링크(또는 보우덴 케이블)로 무게와 부피를 줄이는 것이 최적입니다.

---

## 3. 완전마비 자립균형 다자유도 메카트로닉스 사례 연구

- **Atalante (Wandercraft) — Harib et al. (2018, *IEEE CSM*):** DOI/arXiv: `10.48550/arXiv.1802.08322`
  - 12자유도(양측 고관절 3DOF, 슬관절 1DOF, 족관절 2DOF) 구조를 갖추고 목발 없는 **핸즈프리 동적 보행**을 제어 이론(HZD)과 통합.
- **WalkON Suit (KAIST / 엔젤로보틱스) — Kong et al.:**
  - `10.1109/MRA.2017.2752285`, `10.1109/MIE.2021.3113267`, `10.1109/ICRA48506.2021.9561619`
  - 높은 토크 밀도, 핵심 부품(모터·감속기·드라이버) 국산화, 전면 자가 착용(도킹) 및 외란 강인성을 결합한 시스템 공학 사례.
