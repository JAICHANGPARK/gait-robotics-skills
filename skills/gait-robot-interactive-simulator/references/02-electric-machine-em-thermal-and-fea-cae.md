# 02. 전동기 전자기·열전달·구조해석 CAE (`Pyleecan` · `Elmer FEM` · `CalculiX`)

CAD 형상이 완성되고 **재료·토크·전류·주위온도**가 확정되면, 시각적 렌더링과 완전히 분리된 실제 물리 솔버로 성능을 검증합니다.

---

## 1. 3대 오픈소스 CAE 도구 역할

| 도구 | 물리 영역 | 플랫폼 / 주의사항 |
| :--- | :--- | :--- |
| **Pyleecan** | BLDC/PMSM/유도기 슬롯·권선·자석·토크 리플·효율 | Python 모델링. **FEMM 워크플로우는 Windows에 FEMM 별도 설치 필요** (macOS/Linux는 Gmsh/Elmer 경로 사용) |
| **Elmer FEM** | 전자기장(EM), 와전류·철손, 정상/과도 열전달, PCB 기생 | OpenPE/FreeCAD 연동 가능, 멀티피직스 해석 |
| **CalculiX** | 선형/비선형 구조 FEA (응력, 변형, 고유진동수) | **`.inp` 텍스트 덱**으로 중공축 비틀림·하우징 플랜지 안전계수 계산 |

---

## 2. 중공축 비틀림 해석적 사전 점검(Pre-Check) vs 실제 FEA
CalculiX 실행 전, 1차 물리 검산으로 극관성모멘트($J$)와 최대 전단응력($\tau_{\max}$), von Mises 등가응력($\sigma_{\text{vm}}$)을 확인합니다.

$$J = \frac{\pi}{32}(d_o^4 - d_i^4), \qquad \tau_{\max} = \frac{T \cdot (d_o / 2)}{J}, \qquad \sigma_{\text{vm}} = \sqrt{3}\,\tau_{\max}$$

- **엄격한 라벨링 규칙:** 위 해석적 수식은 반드시 `solver_status: "analytic_precheck_only_run_calculix_for_fea"`로 표시합니다. **키홈(keyway)·스플라인·필렛 응력집중·굽힘 복합 하중**은 반드시 실제 **CalculiX** 메쉬 FEA로 재검증해야 합니다.

---

## 3. 시각 효과와 시뮬레이션 결과의 분리 원칙
- Three.js의 투명 하우징·와이프·은색 셰이더·색상 매핑은 **프레젠테이션(시각 효과)**입니다.
- **실제 온도장·자속밀도·von Mises 응력 컨투어**는 반드시 **Elmer / Pyleecan / CalculiX** 출력 파일(`.vtu`/`.frd`/`.csv`)에서 온 경우에만 `Simulation Result` 배지를 표시합니다.
