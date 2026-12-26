# 02. 3상 BLDC 모터 드라이버 회로 설계 수식 및 보호 소자

보행 로봇용 3상 BLDC/PMSM 드라이버는 **고토크 피크 전류**, **잦은 감속·회생 제동**, **피부 인접 저발열**, **단일 고장 안전(STO)** 조건을 동시에 만족해야 합니다.

---

## 1. MOSFET 선정 및 손실(Conduction / Switching) 계산

1. **내압 디레이팅 (Voltage Derating):**
   - 회생 제동 클램프 전압 $V_{\text{clamp}}$와 기생 인덕턴스 링잉을 고려해 최소 내압을 확보합니다.
   $$V_{DS,\text{rating}} \ge 1.5 \times V_{\text{clamp}}$$
   - 예: `24 V` 버스(`V_clamp ≈ 29 V`) → `60 V` MOSFET; `48 V` 버스(`V_clamp ≈ 56 V`) → `100 V` MOSFET.

2. **고온 도통 저항 및 전도 손실 (6개 FET 전체):**
   - 데이터시트의 `25°C` $R_{DS(\text{on})}$은 접합부 온도 `100°C`에서 약 **1.45배** 증가합니다.
   $$P_{\text{cond, 6FET}} \approx 3 \cdot I_{\text{phase, rms}}^2 \cdot \left(1.45 \cdot R_{DS(\text{on}), 25^\circ\text{C}}\right)$$

3. **스위칭 손실 (3상 하프브리지 근사):**
   $$P_{\text{sw, 6FET}} \approx 3 \cdot \left(\frac{1}{2} V_{\text{bus}} I_{\text{peak, eff}} f_{\text{sw}} (t_r + t_f)\right)$$
   - 실제 설계에서는 `t_r + t_f`를 `40–100 ns` 범위의 보수값으로 잡고, `PCB` 손실 및 바디 다이오드 역회복($Q_{rr}$) 손실을 추가 확인합니다.

4. **접합부 온도($T_j$) 확인:**
   $$T_j = T_{\text{amb}} + P_{\text{FET, single}} \cdot R_{\theta,ja,\text{eff}} \le 125^\circ\text{C}$$
   - `T_j > 125°C`이면 더 낮은 $R_{DS(\text{on})}$ MOSFET, 더 낮은 $f_{\text{sw}}$, 동박 두께 증설(`2→3 oz`), 또는 알루미늄 하우징 열전도 패드를 적용합니다.

---

## 2. 게이트 드라이버, $R_g$, 부트스트랩 및 Dead-Time

- **외부 게이트 저항($R_g$):** 과도한 $dV/dt$ 링잉과 EMI를 억제하면서 스위칭 손실을 줄이기 위해 `4.7–15 Ω` 범위로 조정합니다(예: $R_g = \frac{V_{\text{drv}}}{I_{g,\text{peak}}} - R_{\text{drv,int}}$).
- **평균 게이트 구동 전류 (6 FET):**
  $$I_{g,\text{avg}} = 6 \cdot Q_g \cdot f_{\text{sw}}$$
- **부트스트랩 커패시터($C_{\text{boot}}$):**
  $$C_{\text{boot}} \ge \frac{10 \cdot Q_g}{\Delta V_{\text{boot}}}$$
  - 허용 전압 강하 $\Delta V_{\text{boot}} \le 0.5\text{ V}$ 기준, 보통 `100 nF–1 µF` 저ESR X7R MLCC를 배치하고 부트스트랩 다이오드는 고속 쇼트키/울트라패스트 다이오드를 사용합니다.
- **데드타임(Dead-Time):** 하이사이드/로우사이드 동시 도통(shoot-through) 방지를 위해 **`100–300 ns`** 하드웨어 데드타임을 게이트 드라이버와 MCU 타이머에 이중 설정합니다.

---

## 3. 4선 켈빈(Kelvin) 전류 센싱 션트 및 증폭기(INA)

- **션트 전력 손실 및 디레이팅:**
  $$P_{\text{shunt}} = I_{\text{rms}}^2 \cdot R_{\text{shunt}}, \quad P_{\text{rating}} \ge 2.0 \times P_{\text{shunt}}$$
  - 예: `I_rms = 14 A`, `R_shunt = 2 mΩ` → `P_shunt = 0.392 W` → 최소 **`1 W` (`2512` 또는 `4-terminal` 메탈 스트립)** 저항 사용.
- **인라인(Inline) vs 로우사이드(Low-side):** FOC 전류 루프 대역폭과 듀티 100% 근처 정밀 제어가 중요한 재활 로봇은 **인라인(inline) 고CMRR 전류 센싱**을 우선 검토합니다.
- **증폭기 이득(INA Gain):** 피크 전류 $I_{\text{peak}}$에서 ADC 입력 여유(`±10%` 헤드룸)를 두도록 설정합니다:
  $$G_{\text{INA}} \le \frac{0.9 \cdot (V_{\text{ADC}} / 2)}{I_{\text{peak}} \cdot R_{\text{shunt}}}$$

---

## 4. DC-Link, RC 스너버, 브레이크 초퍼, STO 및 유지 브레이크

- **DC-Link 커패시터:** 대용량 알루미늄/폴리머 전해 커패시터(저ESR, 리플 전류 `I_ripple_rms ≈ 0.55 × I_cont` 이상)와 MOSFET 인접 `10–22 µF` X7R MLCC를 병렬 배치합니다.
- **RC 스너버:** 스위치 노드 링잉 억제를 위해 $R_s C_s$ 네트워크를 배치하고, $R_s$ 소비 전력($C_s V_{\text{bus}}^2 f_{\text{sw}}$) 정격을 확인합니다.
- **능동 브레이크 초퍼 & TVS:** `V_bus > V_clamp`에서 파워 저항 $R_{\text{chop}} \le V_{\text{clamp}}^2 / P_{\text{regen,peak}}$로 회생 에너지를 방출합니다.
- **하드웨어 STO (Safe Torque Off):** MCU 소프트웨어 정지와 독립적으로 **이중화 E-Stop 체인이 게이트 드라이버 `EN_GATE` / 전원 레일을 직접 차단**합니다.
- **24 V 기계식 유지 브레이크(완전마비 필수):** 솔레노이드 코일에 **플라이백 다이오드**를 병렬 연결하고, 풀인(pull-in) `100%` 듀티 후 유지(hold) 시 `30–50%` PWM으로 줄여 발열과 배터리 소모를 억제합니다.

---

## 5. 참고 표준
- **IPC-2221** (*Generic Standard on Printed Board Design*)
- **IEC 60601-1** / **IEC 60601-1-2** / **IEC 80601-2-78**
- Mohan, Undeland, Robbins, *Power Electronics: Converters, Applications, and Design* (Wiley)
