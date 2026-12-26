# 02. 보우덴 케이블(Bowden Cable) 및 소프트 엑소슈트 동역학

하버드 Biodesign Lab (**Asbeck et al., 2013; 2015**)이 정립한 **소프트 엑소슈트**는 딱딱한 프레임 대신 **직물 앵커 + 원격 모터 + 보우덴 케이블**로 인장력만 전달해 원위부 질량과 관성을 획기적으로 줄입니다.

---

## 1. Capstan 마찰 모델 (케이블 효율)

케이블이 외피(sheath) 내부를 총 굴곡각 $\theta$ (`rad`)만큼 휘어질 때 마찰 계수 $\mu$에 의한 인장력 전달 효율:

$$T_{\text{out}} = T_{\text{in}} \cdot e^{-\mu \theta}, \qquad \eta_{\text{cable}} = e^{-\mu \theta}$$

- **설계 지침:**
  - PTFE(테프론) 라이너 + 스테인리스/Dyneema 와이어 조합 시 $\mu \approx 0.12\text{–}0.20$.
  - 총 굴곡각 $\theta$가 `180° (π rad)`를 넘으면 효율이 `53–68%` 수준까지 급락하므로, **케이블 라우팅 반경을 크게 하고 급격한 꺾임을 제거**해야 합니다.
  - 마찰 보상을 위해 앵커 측 **로드셀(Load cell) 폐루프 장력 제어**를 사용하면 $\theta$ 변동에 강건합니다.

---

## 2. 직렬 컴플라이언스 (케이블 + 인체 연부조직)

소프트 엑소슈트에서는 케이블 강성($k_{\text{cable}}$)보다 **피부·근육·직물 앵커의 직렬 강성($k_{\text{tissue}}$)**이 훨씬 낮아 전체 유효 강성을 지배합니다:

$$\frac{1}{k_{\text{eff}}} = \frac{1}{k_{\text{cable}}} + \frac{1}{k_{\text{tissue}}}$$

전달 장력 $T$에서 발생하는 총 탄성 늘음(elastic elongation / lost stroke):

$$\Delta L_{\text{loss}} = \frac{T}{k_{\text{eff}}}$$

- **예시:** $k_{\text{cable}} = 100{,}000\text{ N/m}$, $k_{\text{tissue}} = 3{,}000\text{ N/m}$ → $k_{\text{eff}} \approx 2{,}913\text{ N/m}$. 장력 `150 N` 인가 시 모터는 관절이 실제로 움직이기 전에 **`5.15 cm`의 슬랙/조직 압축 스트로크**를 먼저 당겨야 합니다!

---

## 3. 프리텐션(Pretension) 제어 및 앵커 미끄러짐 방지
- **Pretension (`5–15 N`):** 유각기 대기 중에도 최소 장력을 유지해 케이블 느슨함(slack)과 토크 펄스 지연을 방지합니다.
- **앵커 이동(Anchor Migration) 방지:** 힘의 방향이 뼈의 장축과 수직으로 어긋나면 직물 앵커가 피부를 따라 미끄러지므로, 대퇴·종아리 골격 곡률(boney landmarks)에 맞춘 다중 스트랩 경로를 설계합니다.

---

## 4. 검증된 참고 문헌
- Asbeck, A. T., Dyer, R. J., Larusson, A. F., & Walsh, C. J. (2013). *Biologically-inspired soft exosuit*. IEEE ICORR. DOI: `10.1109/ICORR.2013.6650455`
- Asbeck, A. T., De Rossi, S. M. M., Holt, K. G., & Walsh, C. J. (2015). *A Biologically Inspired Soft Exosuit for Walking Assistance*. IJRR. DOI: `10.1177/0278364914562476`

## 5. 실행 검증 코드
- [`scripts/bowden_cable_model.py`](../scripts/bowden_cable_model.py): Capstan 효율·입력 장력·직렬 강성·탄성 스트로크 손실 계산 `--demo`.
