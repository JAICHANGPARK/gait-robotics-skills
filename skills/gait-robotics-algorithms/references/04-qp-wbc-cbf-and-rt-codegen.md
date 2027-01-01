# 04. QP 전신 제어(WBC) · HOCBF 안전 필터 · C++20/C99 실시간 코드 생성

연구실 Python 알고리즘을 실제 로봇(1 kHz `ros2_control` 또는 STM32 ISR)에 배포하려면 **수학적 안전 필터(HOCBF)**와 **동적 메모리 할당이 전혀 없는(zero-heap) 실시간 코드 생성 파이프라인**이 필요합니다.

---

## 1. QP 기반 전신 제어(WBC) + HOCBF 통합 정식화

다자유도 자립균형 외골격(완전마비)에서는 **동역학·토크 한계·마찰 원뿔·관절 가동범위(HOCBF)**를 단일 이차 계획법(QP)으로 동시에 해결합니다:

$$\min_{\ddot{q},\, \tau,\, f_c} \; w_t \|J_t \ddot{q} + \dot{J}_t \dot{q} - \ddot{x}_d^*\|^2 + w_\tau \|\tau\|^2$$

$$\text{s.t.}\quad \begin{cases}
M(q)\ddot{q} + C\dot{q} + G = S^T \tau + J_c^T f_c \\
\tau_{\min} \le \tau \le \tau_{\max} \\
|f_{c,x}| \le \mu f_{c,z},\quad f_{c,z} \ge 0 \\
\ddot{h}_j(q,\dot{q},\ddot{q}) + (\alpha_1 + \alpha_2)\dot{h}_j + \alpha_1 \alpha_2 h_j \ge 0 \quad (\text{Ames 2019 HOCBF})
\end{cases}$$

단일 관절 `1 kHz` 슬레이브 MCU에서는 QP 솔버 없이도 해석적 닫힌 해(closed-form clamp)로 2차 HOCBF를 **`< 1 µs`** 만에 실행할 수 있습니다.

---

## 2. 결정론적 실시간 코드 생성 (`active_controller_codegen.py`)

검증된 JSON 파라미터(`j_nom`, `b_nom`, `m_l_g`, `coulomb_nm`, `dob_cutoff_hz`, `kp_base`, `kd_base`, `rom_min/max_rad`, `max_torque_nm`, `max_rate_nm_s`, `watchdog_s`)로부터 두 가지 프로덕션 헤더를 자동 생성합니다:

| 출력 타깃 | 실행 환경 | 실시간 보장 특성 |
| :--- | :--- | :--- |
| **C++20 Header (`ros2_control`)** | Linux `RT-PREEMPT` SBC (`1 kHz`) | `noexcept`, zero heap allocation, `-Wall -Wextra -Werror` 클린 컴파일 |
| **Embedded C99 Header (`STM32`)** | STM32G4/H7 FreeRTOS/Bare-metal (`1–4 kHz` ISR) | `static inline`, 순수 `float`/`double` 연산, 표준 `<math.h>/<stdint.h>`만 사용 |

### 생성된 제어기 내부 파이프라인 (순서 엄수)
1. **Watchdog Check** (`cmd_age_s > watchdog_s` → 점성 감쇠 폴백)
2. **Gravity + Smooth Friction Feedforward** ($m l g \sin q + b_n \dot{q} + \tau_c \tanh(\dot{q}/v_0)$)
3. **Velocity-Form Q-Filter DOB** (미지의 외란/마찰 오차 상쇄)
4. **Impedance Torque** ($K_p (q_d - q) + K_d (\dot{q}_d - \dot{q}) + \tau_{\text{ff}}$)
5. **2nd-Order Ames HOCBF ROM Filter** (속도 고려 사전 감속)
6. **IEC 80601-2-78 Slew-Rate Limiter & Hard Torque Clamp**

---

## 3. 검증된 참고 문헌 및 표준

| 저자 / 표준 | 연도 | 제목 / 매체 | DOI / 식별자 |
| :--- | :--- | :--- | :--- |
| Ohnishi, K., Shibata, M., & Murakami, T. | 1996 | *Motion Control for Advanced Mechatronics*, IEEE/ASME TMECH, 1(1):56–67 | `10.1109/3516.491410` |
| Westervelt, E. R., Grizzle, J. W., & Koditschek, D. E. | 2003 | *Hybrid zero dynamics of planar biped walkers*, IEEE TAC | `10.1109/TAC.2002.806653` |
| Kong, K., Bae, J., & Tomizuka, M. | 2009 | *Control of Rotary Series Elastic Actuator for Ideal Force-Mode Actuation*, IEEE/ASME TMECH, 14(1):105–118 | `10.1109/TMECH.2008.2004561` |
| Kong, K., & Tomizuka, M. | 2009 | *Control of Exoskeletons Inspired by Fictitious Gain in Human Model*, IEEE/ASME TMECH, 14(6):689–698 | `10.1109/TMECH.2009.2032685` |
| Han, J. | 2009 | *From PID to Active Disturbance Rejection Control*, IEEE TIE | `10.1109/TIE.2008.2011621` |
| Kong, K., Bae, J., & Tomizuka, M. | 2012 | *A Compact Rotary Series Elastic Actuator for Human Assistive Systems*, IEEE/ASME TMECH, 17(2):288–297 | `10.1109/TMECH.2010.2100046` |
| Harib, O., et al. | 2018 | *Feedback Control of an Exoskeleton for Paraplegics*, IEEE CSM | `10.48550/arXiv.1802.08322` |
| Ames, A. D., et al. | 2019 | *Control Barrier Functions: Theory and Applications*, ECC | `10.23919/ECC.2019.8796030` |
| **IEC 80601-2-78** | 2019 + AMD1:2024 | *Medical robots for rehabilitation, assessment, compensation or alleviation* | International Standard |
