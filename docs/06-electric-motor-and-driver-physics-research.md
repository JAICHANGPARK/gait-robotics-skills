# 06. 전동기(BLDC/PMSM) & 3상 모터드라이버 심화 물리학·동료심사 논문 리서치

본 문서는 보행 로봇용 **팬케이크/중공축 QDD BLDC·PMSM 전동기 설계**와 **3상 전력전자 모터드라이버(Si MOSFET / eGaN HEMT) 제어·회로 설계**의 이론적 토대를 검증된 동료 심사 논문 및 제조사 애플리케이션 노트를 기반으로 정리한 심화 리서치 모노그래프입니다.

> 실행 분석기: [`skills/gait-robot-pcb-hardware-design/scripts/motor_and_driver_physics_analyzer.py`](../skills/gait-robot-pcb-hardware-design/scripts/motor_and_driver_physics_analyzer.py)  
> 연계 스킬: Skill #4 [`gait-robot-design-blender`](../skills/gait-robot-design-blender/SKILL.md), Skill #5 [`gait-robot-electronics-firmware`](../skills/gait-robot-electronics-firmware/SKILL.md), Skill #6 [`gait-robot-pcb-hardware-design`](../skills/gait-robot-pcb-hardware-design/SKILL.md), Skill #17 [`gait-robot-opensource-cad-cae-web3d`](../skills/gait-robot-opensource-cad-cae-web3d/SKILL.md).

---

## Part 1. 전동기 전자기·열·감자(Demagnetization) 물리

### 1.1 핵심 동료 심사 논문 (QDD · 웨어러블 외골격)
| 논문 | 핵심 기여 및 정량 근거 |
| :--- | :--- |
| **Seok et al. (2015)**, *IEEE/ASME TMECH*, 20(3):1117–1129 (`10.1109/TMECH.2014.2339013`) | MIT Cheetah 4대 고효율 원칙: ① 고토크밀도 모터, ② 회생 전력전자, ③ 저손실 감속기, ④ 저하지관성 (`CoT = 0.5`). |
| **Wensing et al. (2017)**, *IEEE T-RO* (`10.1109/TRO.2016.2640183`) | 고유수용성(Proprioceptive) QDD 구동기 이론 — 대구경 공극 반경 + 저감속으로 역구동성·충격 흡수·전류 기반 토크 제어 정립. |
| **Yu et al. (2020)**, *IEEE/ASME TMECH*, 25(4):1794–1802 (`10.1109/TMECH.2020.2995134`) | 커스텀 외전형 팬케이크 QDD (`36` 슬롯 / `21` 극쌍 = **`36s42p` FSCW**, 공극 반경 `35–40 mm`), 정격 **`17.5 Nm`**, 역구동 토크 **`0.4 Nm`**, 대역폭 **`62.4 Hz`**, 양측 고관절 총 질량 **`3.4 kg`**. |

### 1.2 맥스웰 응력 텐서(Maxwell Stress Tensor) & 공극 전단 응력
로터 공극에서 발생하는 전자기 토크는 반경 $R_g$, 적층 길이 $L_{\text{stk}}$, 접선방향 전단 응력 $\sigma_{\text{tan}}$에 대해 다음과 같이 결정됩니다.

$$\tau = 2\pi R_g^2 L_{\text{stk}} \sigma_{\text{tan}}, \qquad \sigma_{\text{tan}} = \frac{1}{\mu_0} B_r B_\theta$$

- 자연대류/착용형 연속 운전: $\sigma_{\text{tan}} \approx 15\text{–}40\text{ kPa}$, 단시간 피크: $50\text{–}80\text{ kPa}$.
- 같은 질량이라면 길이를 늘리는 것보다 **공극 반경 $R_g$를 키우는 것($R_g^2$ 비례)**이 모터 상수 $K_m$과 토크 밀도에 절대적으로 유리합니다.

### 1.3 모터 상수 $K_m$ & 온도 의존 동손 (Copper Loss)
$$K_m(T) = \frac{K_t}{\sqrt{R_{\text{ph}}(T)}}, \qquad R_{\text{ph}}(T) = R_{20}\bigl[1 + 0.00393\,(T - 20)\bigr], \qquad P_{\text{Cu}}(T) = \frac{\tau^2}{K_m(T)^2}$$

- 구리 온도계수 $\alpha_{\text{Cu}} \approx 0.00393\text{ /}^\circ\text{C}$로 인해 권선이 `20°C → 120°C`로 상승하면 동손이 약 **`+39%` 증가**합니다.
- 절연 등급 한계: **Class F (`155°C`)**, **Class H (`180°C`)** (실제 착용 로봇 표면 온도는 `IEC 60601-1` `≤ 41–43°C` 별도 제약).

### 1.4 분수슬롯 집중권 (FSCW — Zhu & Howe) 및 코깅 토크
집중권(FSCW)은 짧은 엔드와인딩·높은 슬롯 점적률($k_{\text{fill}}$)로 외골격 팬케이크 모터의 표준이지만, 풍부한 MMF 공간 고조파가 자석 와전류 손실을 유발하므로 조합 선정이 핵심입니다.

| 슬롯/극 조합 | 극쌍수 $p$ | 기본파 권선계수 $k_w$ | 코깅 주기 $\text{LCM}(S, P)$ | 특징 |
| :---: | :---: | :---: | :---: | :--- |
| **`12s14p`** | `7` | **`0.933`** | **`84`** | 가장 널리 쓰이는 고효율 저코깅 FSCW |
| **`18s20p`** | `10` | `0.945` | **`180`** | 얇은 요크, 저진동·다상 확장 유리 |
| **`24s28p`** | `14` | **`0.933`** | **`168`** | 중대구경 중공축 관절 드라이브 균형형 |
| **`36s42p`** | `21` | **`0.933`** | **`252`** | **Yu et al. (2020)** 팬케이크 QDD 대표 조합 |

- 코깅 토크 저감 기법: 자석 스큐(skewing), 슬롯 개구부 폭 최적화, 폴아크 비(pole-arc ratio) 조정.

### 1.5 철손 분리 물리 모델 — Bertotti (1988)
- **Bertotti (1988)**, *IEEE Trans. Magn.*, 24(1):621–630: 비정현파 자속 밀도($B(t)$)에서 단순 Steinmetz 식의 오차를 보완하기 위해 철손을 **3개의 물리 성분**으로 분리합니다.

$$P_{\text{fe}} = \underbrace{k_h f B_m^\alpha}_{\text{히스테리시스}} + \underbrace{k_c f^2 B_m^2}_{\text{고전 와전류}} + \underbrace{k_e f^{1.5} B_m^{1.5}}_{\text{이상(과잉) 와전류}}$$

- `0.20–0.35 mm` 규소강판(`NO20`, `M270-35A`)을 사용하면 고속/고극수 전기 주파수($f_e = p \cdot f_m$)에서의 와전류 손실($\propto f^2$)을 크게 억제할 수 있습니다.

### 1.6 NdFeB 영구자석 열감자(Thermal Demagnetization)
| 자석 등급 | 최대 사용 온도 | 잔류자속 $B_r$ (20°C) | 고유보자력 $H_{cJ}$ (20°C) | 설계 권고 |
| :---: | :---: | :---: | :---: | :--- |
| **`N42SH`** | **`150°C`** | `~1.30 T` | `~1,592 kA/m` | 일반 서보 / 저열 부하 |
| **`N45UH`** | **`180°C`** | `~1.34 T` | `~1,990 kA/m` | **고출력 외골격 권장** (피크 전류 내성) |
| **`N42EH`** | **`200°C`** | `~1.29 T` | `~2,387 kA/m` | 극한 열환경 / 3상 단락 고내성 |

- 온도 상승 시 $B_r(T)$는 약 `-0.11%/°C`, **$H_{cJ}(T)$는 약 `-0.55%/°C`**로 급감하므로, 최대 운전 온도 + 피크 $d$-축 감자 전류 조건에서 $B$-$H$ 곡선의 **knee point 위**에 동작점이 머무르는지 **Pyleecan / Elmer FEM**으로 반드시 검증합니다.

### 1.7 `d-q` 축 PMSM 방정식 & SVPWM 전압 타원 한계
$$v_d = R_s i_d + L_d \frac{di_d}{dt} - \omega_e L_q i_q, \qquad v_q = R_s i_q + L_q \frac{di_q}{dt} + \omega_e (L_d i_d + \lambda_m), \qquad \sqrt{v_d^2 + v_q^2} \le \frac{V_{\text{dc}}}{\sqrt{3}}$$

---

## Part 2. 3상 모터드라이버 전력전자 & 제어 물리

### 2.1 DC-Link 커패시터 RMS 리플 전류 — Kolar & Round (2006)
- **Kolar & Round (2006)**, *IEE Proc. Electric Power Applications*, 153(4):535–543: 정현파 출력 전류·일정 DC 링크 가정 하의 **해석적 커패시터 RMS 전류 식**.

$$I_{C,\text{rms}} = I_{\text{ph,rms}} \sqrt{2 M \left[\frac{\sqrt{3}}{4\pi} + \cos^2\phi \left(\frac{\sqrt{3}}{\pi} - \frac{9}{16} M\right)\right]}$$

*(변조지수 $M = \frac{2\hat{V}_{\text{ph}}}{V_{\text{dc}}}$, 역률 $\cos\phi$)* — 발열 수명($P_C = I_{C,\text{rms}}^2 \cdot \text{ESR}$)이 커패시터 정격 리플 이하인지 계산합니다.

### 2.2 모델 기반 FOC 전류 제어 대역폭 — Harnefors & Nee (1998)
- **Harnefors & Nee (1998)**, *IEEE Trans. Industry Applications*, 34(1):133–141 (IMC 기법):

$$K_p = \omega_{\text{bw}} L_s, \qquad K_i = \omega_{\text{bw}} R_s, \qquad \text{PM} \approx 90^\circ - \omega_{\text{bw}} (1.5\,T_s) \cdot \frac{180^\circ}{\pi}$$

- 디지털 연산 + PWM 업데이트에 따른 **`1.5 T_s` 지연**을 반영해 **위상 여유 `PM ≥ 45°–60°`**를 확보하며, 고속 시 $\pm \omega_e L i_{q,d}$ 비간섭(decoupling) 피드포워드를 결합합니다.

### 2.3 Si MOSFET vs eGaN HEMT 6대 손실 & 데드타임 물리 (TI / Infineon 앱노트)
3상 인버터 총 손실은 ① 도통손($P_{\text{cond}}$), ② 스위칭 교차손($P_{\text{sw}}$), ③ **역회복손($P_{Q_{rr}}$ — eGaN은 `0`)**, ④ 출력 커패시턴스 손실($P_{E_{oss}}$), ⑤ 게이트 구동손($P_{\text{gate}}$), ⑥ **3사분면 데드타임 손실($P_{\text{dt}} = 2 V_{\text{sd}} I_{\text{ph}} t_{\text{dt}} f_{\text{sw}}$)**의 합입니다.

- **핵심 차이:** eGaN은 $Q_{rr} = 0$이지만 역방향 도통 전압 강하($V_{\text{sd}} \approx 1.8\text{–}2.5\text{ V}$)가 Si 바디 다이오드(`~0.8 V`)보다 큽니다. 따라서 **eGaN에 `300 ns` 같은 긴 Si 데드타임을 쓰면 손실이 폭증**하므로 **`15–50 ns` 데드타임**이 필수입니다.
- **데드타임 전압 왜곡:** $\Delta V_{\text{dt}} = \frac{t_{\text{dt}} + t_{\text{on}} - t_{\text{off}}}{T_{\text{sw}}} V_{\text{dc}} \cdot \operatorname{sign}(i_{\text{ph}})$ — 저속 보행 시 토크 리플을 유발하므로 펌웨어에서 보상합니다.

### 2.4 밀러(Miller) $C_{gd}\cdot dV/dt$ 오점호 & `DRV8353` / `INA240` 실무
$$V_{gs,\text{spike}} \approx R_{g,\text{off}} \cdot C_{gd} \cdot \frac{dV}{dt} < V_{GS,\text{th}}(T_j)$$

- **`DRV8353` `IDRIVE` 튜닝:** 너무 높으면 링잉·밀러 오점호 위험, 너무 낮으면 $P_{\text{sw}}$ 발열 급증.
- **억제 대책:** 비대칭 게이트 저항($R_{g,\text{on}} > R_{g,\text{off}}$ + 쇼트키 다이오드), 액티브 밀러 클램프, 필요 시 음전압 턴오프(`-1 ~ -3 V`), 그리고 `INA240` 전류 센스 입력의 **4선 켈빈 + 대칭 차동/공통모드 RC 필터**.

---

## 주의 및 규제 범위
본 문서와 분석 스크립트는 **교육·연구·시뮬레이션·초기 프로토타이핑**용입니다. 실제 양산 및 의료기기 적용 전에는 **Pyleecan / Elmer FEM / OpenPE / Ngspice** 상세 시뮬레이션, 오실로스코프·열화상 계측 및 **IEC 60601-1 / 60601-1-2 / 80601-2-78** 공인 시험이 필수입니다.
