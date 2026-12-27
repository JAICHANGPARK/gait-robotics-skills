# arXiv Paper — Gait Robotics Full-Stack Suite (`v1.49.0`)

`gait-robotics-skills` **28개 풀스택 스킬 스위트**의 임상 배경(보행장애·완전마비·불완전마비), **4계층 실시간 소프트웨어/제어 알고리즘**(CTC·Tustin DOB·RK4 ESO·HZD Bézier·Ames HOCBF·AAN·골반 추진/15-IMU 융합·ROS 2·Zero-Heap C99/C++20), 개인화(HiLO), 보드별 열 센싱(`TMP117`/`TMP1075`/`CAN-FD`), **ASME V&V 40-2018 16-코너 최악 공차 스윕**, 듀얼 플래그십 사례 연구(`EXO-12DOF` vs. `GaitLite-W1`), 실측 결함 적발 교훈 및 의료 규제 경계를 정리한 **arXiv 제출용 LaTeX 논문 패키지**입니다.

---

## 파일 구성 (Files)

| 파일 | 설명 |
| :--- | :--- |
| [`main.tex`](./main.tex) | 전체 영문 논문 원고 (`cs.RO`, `cs.SE`, `eess.SY`, `cs.AI` — 8개 섹션 + Clinical Background, TikZ 아키텍처 다이어그램 2종, 9개 정량 표, 8개 그림) |
| [`references.bib`](./references.bib) | Crossref + DataCite 100% HTTP 200 검증 **92건** 참고문헌 (동료심사 논문/교과서/arXiv **79건** + 국제 안전/설계/규제 표준 **13건**) |
| [`arxiv.sty`](./arxiv.sty) | `pdfLaTeX` 및 `XeTeX`/`Tectonic` 양쪽 호환 arXiv 프리프린트 스타일 파일 |
| [`main.pdf`](./main.pdf) | 컴파일 완료된 최종 PDF 논문 |

---

## 컴파일 방법 (Build Instructions)

### 1. Tectonic (권장, macOS/Linux)
```bash
cd docs/paper
tectonic main.tex
```

### 2. 표준 TeX Live (`pdflatex` + `bibtex`, arXiv 서버 동일)
```bash
cd docs/paper
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

### 3. arXiv 제출용 소스 아카이브 패키징
참고: `main.tex`는 저장소 내 고해상도 이미지를 `\graphicspath{{../../assets/}}`로 참조합니다. arXiv 업로드 시에는 참조되는 PNG 6개만 로컬 `figures/`로 복사하고 `\graphicspath{{./figures/}}`로 바꾼 뒤 `.tar.gz`로 묶으면 됩니다.

```bash
mkdir -p /tmp/arxiv_pkg/figures
cp docs/paper/{main.tex,arxiv.sty,references.bib} /tmp/arxiv_pkg/
cp assets/{system_master_blueprint,pcb_layer_by_layer_breakdown,motor_voltage_current_torque_135kg,disorder_and_anthropometry_verification,myosuite_80muscle_cosim_verification,airflow_cfd_heatsink_simulation}.png /tmp/arxiv_pkg/figures/
# (필요 시 main.tex 내 \graphicspath{{../../assets/}} -> \graphicspath{{./figures/}})
tar -czf gait-robotics-suite-arxiv.tar.gz -C /tmp/arxiv_pkg .
```

> **주의:** 본 논문과 소프트웨어 스위트는 교육·연구·시뮬레이션·초기 프로토타이핑 목적이며, 공인 의료기기 인증을 대체하지 않습니다.
