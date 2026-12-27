# 07. 검증된 참고 문헌 및 표준 목록 (Verified References)

본 문서에 수록된 모든 논문·국제 표준·교과서는 실제 서지 및 DOI/표준 번호가 검증된 자료만 포함합니다.

---

## 1. 제어 아키텍처 및 보행 생체역학

| 저자 / 표준 | 연도 | 제목 / 매체 | DOI / 식별자 | 매핑 문서·스크립트 |
| :--- | :--- | :--- | :--- | :--- |
| Tucker, M. R., et al. | 2015 | *Control strategies for active lower extremity prosthetics and orthotics: a review*, J. NeuroEngineering Rehabil., 12:1 | `10.1186/1743-0003-12-1` | `01-biomechanics-and-control-hierarchy.md`, `SKILL.md` |
| Perry, J., & Burnfield, J. M. | 2010 | *Gait Analysis: Normal and Pathological Function* (2nd ed.), SLACK Incorporated | Textbook (ISBN) | `01`, `02`, `gait_control_bridge.ts` |
| Winter, D. A. | 2009 | *Biomechanics and Motor Control of Human Movement* (4th ed.), Wiley | Textbook (ISBN) | `01`, `06` |

## 2. 센서 융합 및 연속 보행 위상 추정

| 저자 | 연도 | 제목 / 매체 | DOI | 매핑 문서·스크립트 |
| :--- | :--- | :--- | :--- | :--- |
| Madgwick, S. O. H., Harrison, A. J. L., & Vaidyanathan, R. | 2011 | *Estimation of IMU and MARG Orientation Using a Gradient Descent Algorithm*, IEEE ICORR, 1–7 | `10.1109/ICORR.2011.5975346` | `02-perception-and-gait-phase-estimation.md` |
| Ronsse, R., et al. | 2011 | *Human–robot synchrony: flexible assistance using adaptive oscillators*, IEEE Trans. Biomed. Eng., 58(4), 1001–1012 | `10.1109/TBME.2010.2089629` | `02`, `gait_phase_estimator.py` |
| Qian, Y., Yu, H., & Fu, C. | 2022 | *Adaptive Oscillator-Based Assistive Torque Control for Gait Asymmetry Correction With a nSEA-Driven Hip Exoskeleton*, IEEE TNSRE, 30, 2906–2915 | `10.1109/TNSRE.2022.3213810` | `02` |
| Villarreal, D. J., Poonawala, H. A., & Gregg, R. D. | 2017 | *A Robust Parameterization of Human Gait Patterns Across Phase-Shifting Perturbations*, IEEE TNSRE, 25(3), 265–278 | `10.1109/TNSRE.2016.2569019` | `02`, `gait_phase_estimator.py` |
| Villarreal, D. J., Quintero, D., & Gregg, R. D. | 2017 | *Piecewise and Unified Phase Variables in the Control of a Powered Prosthetic Leg*, 2017 IEEE ICORR, 1425–1430 | `10.1109/ICORR.2017.8009448` | `02`, `gait_phase_estimator.py` |

## 3. 완전마비 동적 균형 및 궤적 계획 (LIPM / ZMP / ICP / MPC)

| 저자 | 연도 | 제목 / 매체 | DOI | 매핑 문서·스크립트 |
| :--- | :--- | :--- | :--- | :--- |
| Kajita, S., et al. | 2003 | *Biped walking pattern generation by using preview control of zero-moment point*, IEEE ICRA | `10.1109/ROBOT.2003.1241826` | `03`, `balance_and_mpc.py` |
| Pratt, J., Carff, J., Drakunov, S., & Goswami, A. | 2006 | *Capture Point: A Step toward Humanoid Push Recovery*, IEEE-RAS Humanoids, 200–207 | `10.1109/ICHR.2006.321385` | `03`, `balance_and_mpc.py` |
| Wieber, P.-B. | 2006 | *Trajectory Free Linear Model Predictive Control for Stable Walking in the Presence of Strong Perturbations*, IEEE-RAS Humanoids, 137–142 | `10.1109/ICHR.2006.321375` | `03`, `balance_and_mpc.py` |

## 4. 불완전마비 상호작용 제어, AAN 및 생체신호(sEMG) 모델링

| 저자 | 연도 | 제목 / 매체 | DOI | 매핑 문서·스크립트 |
| :--- | :--- | :--- | :--- | :--- |
| Hogan, N. | 1985 | *Impedance Control: An Approach to Manipulation: Part I—Theory*, ASME J. Dyn. Sys., Meas., Control | `10.1115/1.3140702` | `04`, `aan_impedance_controller.py` |
| Emken, J. L., Benitez, R., & Reinkensmeyer, D. J. | 2007 | *Human-robot cooperative movement training: learning a novel sensory motor transformation during walking with robotic assistance-as-needed*, JNER, 4:8 | `10.1186/1743-0003-4-8` | `04`, `aan_impedance_controller.py` |
| Sartori, M., Reggiani, M., Farina, D., & Lloyd, D. G. | 2012 | *EMG-driven forward-dynamic estimation of muscle force and joint moment about multiple degrees of freedom in the human lower extremity*, PLoS ONE, 7(12), e52618 | `10.1371/journal.pone.0052618` | `04` |
| Durandau, G., Farina, D., Asín-Prieto, G., Dimbwadyo-Terrer, I., Lerma-Lara, S., Pons, J. L., Moreno, J. C., & Sartori, M. | 2019 | *Voluntary control of wearable robotic exoskeletons by patients with paresis via neuromechanical modeling*, JNER | `10.1186/s12984-019-0559-z` | `04` |

## 5. 강화학습(Sim-to-Real), AMP 및 Human-in-the-Loop 최적화

| 저자 | 연도 | 제목 / 매체 | DOI | 매핑 문서·스크립트 |
| :--- | :--- | :--- | :--- | :--- |
| Zhang, J., et al. | 2017 | *Human-in-the-loop optimization of exoskeleton assistance during walking*, Science | `10.1126/science.aal5054` | `05` |
| Peng, X. B., Ma, Z., Abbeel, P., Levine, S., & Kanazawa, A. | 2021 | *AMP: Adversarial Motion Priors for Stylized Physics-Based Character Control*, ACM TOG (SIGGRAPH 2021), 40(4), Article 31 | `10.1145/3450626.3459670` | `05` |
| Slade, P., Kochenderfer, M. J., Delp, S. L., & Collins, S. H. | 2022 | *Personalizing exoskeleton assistance while walking in the real world*, Nature | `10.1038/s41586-022-05191-1` | `05` |
| Luo, S., et al. | 2024 | *Experiment-free exoskeleton assistance via learning in simulation*, Nature | `10.1038/s41586-024-07382-4` | `05` |

## 6. 의료 로봇 안전 국제 표준

| 표준 번호 | 판/개정 | 제목 | 매핑 문서·스크립트 |
| :--- | :--- | :--- | :--- |
| **IEC 80601-2-78** | 2019 + AMD1:2024 | *Medical electrical equipment – Part 2-78: Particular requirements for basic safety and essential performance of medical robots for rehabilitation, assessment, compensation or alleviation* | `06`, `aan_impedance_controller.py`, `gait_control_bridge.ts` |
