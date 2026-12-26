# 02. 전원 트리, 회생 제동 클램프, IEC 60601-1 절연 및 열 설계

보행 로봇은 입각기 체중 수용 및 내리막 보행 시 **발전기(회생 제동)**로 동작하며, 피부와 직접 접촉하는 전자기기는 **의료기기 수준의 감전·화상 방호**가 필수입니다.

---

## 1. 전원 트리(Power Tree) 및 돌입 전류 방지

```text
[Battery Pack (24–48 V Li-ion / LiFePO4 + Smart BMS)]
   ├── Hardware E-Stop / Main Contactor (Pre-charge Resistor + Bypass FET)
   ├── Active Brake Chopper (TVS + Power Resistor) ──▶ Overvoltage Clamp
   ├── Isolated / High-Efficiency DC-DC (12 V / 24 V) ──▶ Holding Brakes / SBC
   ├── Low-Noise Buck (5 V / 3.3 V) ──▶ MCU / Encoders / IMU / CAN-FD PHY
   └── Medical-Grade Isolated DC-DC (2×MOPP) ──▶ Type BF sEMG / Skin Sensor AFE
```

- **Pre-charge 회로:** `1000–4700 µF` 대용량 DC-Link 커패시터를 직결하면 수백 암페어 돌입 전류로 커넥터·FET가 소손됩니다. `10–47 Ω` 프리차지 저항으로 `50–150 ms` 충전 후 바이패스 MOSFET을 켭니다.

---

## 2. 회생 제동(Regenerative Braking) 과전압 클램프

감속·내리막 보행 시 역전력 $P_{\text{regen}} > 0$가 DC-Link 커패시터 $C_{\text{bus}}$로 유입되면 버스 전압이 급등해 드라이버 IC(`60 V` 또는 `80 V` 정격)를 파괴합니다.

- **능동 브레이크 초퍼(Active Brake Chopper):** `V_bus > V_clamp` (예: `48 V` 버스에서 `52–54 V`) 감지 시 파워 저항 $R_{\text{chop}}$에 FET를 PWM 펄스 스위칭해 잉여 에너지를 열로 방출.
- 저항 크기 기준:
  $$R_{\text{chop}} \le \frac{V_{\text{clamp}}^2}{P_{\text{regen, peak}}}$$
- 추가 1차 서지 보호로 `V_clamp`보다 높은 항복전압의 **단방향/양방향 TVS 다이오드**를 병렬 배치합니다.

---

## 3. 환자 감전 보호: IEC 60601-1 `2×MOPP` 및 Type BF

- **MOPP (Means of Patient Protection):** 환자 보호 수단으로 위험 충전부와 환자 접촉부 사이에 **2×MOPP**(강화 절연, 충분한 연면·공간 거리)를 확보합니다.
- **Applied Part Type BF (Body Floating):** 피부에 직접 부착하는 **sEMG 전극·전기자극·피부 센서**는 대지(earth) 및 주 전원부로부터 플로팅 절연(절연 DC-DC + 디지털 아이솔레이터)시켜 단일 고장 조건에서도 누설 전류가 안전 기준을 넘지 않도록 설계합니다.
- 배터리 단독 구동 시에도 **유선 충전기 연결 중 사용 금지(인터록)** 또는 **의료용 인증 충전기(`2×MOPP`)** 적용이 필수입니다.

---

## 4. 열 저항 네트워크 및 피부 접촉 온도 제한

정상 상태 접합부 온도($T_j$) 및 외함 피부 접촉 온도($T_{\text{skin}}$):

$$T_j = T_{\text{amb}} + P_{\text{loss}} \left(R_{\theta,jc} + R_{\theta,cs} + R_{\theta,sa}\right) \le 125^\circ\text{C}$$

$$T_{\text{skin}} = T_{\text{amb}} + P_{\text{loss}} \cdot R_{\theta,\text{skin}} \le 41^\circ\text{C}$$

- 의료/일상 접촉면의 화상 방지 기준(`≤ 41–43°C`)을 만족하려면 **단열 에어갭/실리콘 패드**, **연속 전류 열적 디레이팅(thermal derating)**, **NTC 서미스터 2중 모니터링**을 조합합니다.

---

## 5. 실행 검증 코드
- [`scripts/power_thermal_budget.py`](../scripts/power_thermal_budget.py): 시스템 소비전력 트리, 회생 제동 초퍼 저항/전력 계산, $T_j$ 및 $T_{\text{skin}}$ 열 한계 점검 `--demo`.
