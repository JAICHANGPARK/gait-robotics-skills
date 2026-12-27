# 13. Real-Time Gait Odometry, Walking Speed, Stride Length & Cadence Estimation

This reference defines the mathematical foundations for online spatiotemporal gait measurement on powered exoskeletons (`6–12 DOF`) and lightweight daily-wear hip/soft-exosuit robots (`< 3 kg`), implemented in [`../scripts/gait_odometry_and_spatiotemporal_estimator.py`](../scripts/gait_odometry_and_spatiotemporal_estimator.py).

---

## 1. Stance-Foot 2-Link Kinematic Odometry (FK)

When joint encoders and pelvis pitch are healthy, anchor the **stance foot** as the zero-velocity ground reference frame and measure horizontal/vertical foot span in the sagittal plane (`+X` forward, `+Z` up):

$$x_{\text{foot}} = L_t \sin(\theta_p + q_h) + L_s \sin(\theta_p + q_h - q_k)$$
$$z_{\text{foot}} = -L_t \cos(\theta_p + q_h) - L_s \cos(\theta_p + q_h - q_k)$$

At each validated heel-strike (`HS`), step length and elevation delta follow immediately without double-integration drift:

$$\Delta x_{\text{FK}} = \max\!\bigl(0,\; x_{\text{lead}} - x_{\text{trail}}\bigr), \qquad \Delta z_{\text{FK}} = z_{\text{lead}} - z_{\text{trail}}$$

---

## 2. Foot-IMU ZUPT Strapdown INS + Linear Velocity Detrending

For lightweight wearables without ankle/knee encoders (or during encoder dropout), integrate gravity-removed world accelerations across each swing window $[t_{\text{TO}}, t_{\text{HS}}]$ (**Skog et al., 2010** SHOE ZUPT; **Foxlin, 2005** linear drift reset):

1. Trapezoidal integration gives raw swing velocity $v_{\text{raw}}[k]$.
2. Enforcing zero velocity at mid-stance removes constant accelerometer bias $b_a$ **exactly**:
   $$v_{\text{corr}}[k] = v_{\text{raw}}[k] - \frac{k}{N - 1}\, v_{\text{raw}}[N - 1]$$
3. Integrating $v_{\text{corr}}[k]$ yields full **stride** displacement $(\Delta x_{\text{stride}}, \Delta z_{\text{stride}})$ and swing foot clearance. On alternating bilateral gait, per-step advance is $\Delta x_{\text{ZUPT,step}} = \tfrac{1}{2}\,\Delta x_{\text{stride}}$.

---

## 3. Adaptive Fusion, False-Step Rejection & Fault Fallbacks

| Sensor Health | Active Mode | Step Length Fusion |
| :--- | :---: | :--- |
| Encoders OK & IMU OK | `FUSED` | `0.72 * dx_fk + 0.28 * dx_zupt_step` (flags `divergence_alerts` if `|dx_fk - dx_zupt_step| > 0.20 m`) |
| Encoders OK, IMU fault | `FK_ONLY` | `dx_fk` |
| Encoder fault, IMU OK | `ZUPT_ONLY` | `dx_zupt_step` |
| Both unavailable / `NaN` | `HOLD` | Reject sample, increment `nan_faults`, keep prior totals intact |

- **False-step gate:** Reject candidate step if `dt_step < 0.25 s` or `dx_fused < 0.08 m` (blocks marching-in-place, seated fidgeting, and tremor spikes).

---

## 4. Spatiotemporal Metrics & Clinical Tests

- **Cadence:** $\text{cadence} = 60 / \Delta t_{\text{step}}$ (`steps/min`, instantaneous + session mean).
- **Walking Speed:** $v_{\text{inst}} = \Delta x_{\text{fused}} / \Delta t_{\text{step}}$, $v_{\text{mean}} = D_{\text{total}} / t_{\text{walk}}$ (`m/s`).
- **Robinson Symmetry Index (SI %):**
  $$\text{SI} = \frac{|L - R|}{0.5\,(L + R)} \times 100\%$$
- **Automated `10MWT` (flying start):** Linearly interpolates exact crossing times at `2.0 m` and `12.0 m` → `10.0 / (t_12 - t_2)`.
- **Automated `6MWT`:** Projects `mean_speed * 360 s` before 6 min and locks actual distance once `t >= 360 s`.

---

## 5. References

1. **Foxlin, E. (2005).** Pedestrian tracking with shoe-mounted inertial sensors. *IEEE Computer Graphics and Applications*, 25(6), 38–46.
2. **Skog, I., Händel, P., Nilsson, J.-O., & Rantakokko, J. (2010).** Zero-velocity detection — An algorithm evaluation. *IEEE Trans. Biomed. Eng.*, 57(11), 2657–2666.
3. **Robinson, R. O., Herzog, W., & Nigg, B. M. (1987).** Use of force platform variables to quantify the effects of chiropractic manipulation on gait symmetry. *J. Manipulative Physiol. Ther.*, 10(4), 172–176.
4. **Perera, S. et al. (2006).** Meaningful change and responsiveness in common physical performance measures in older adults. *J. Am. Geriatr. Soc.*, 54(5), 743–749 (`10MWT` MCID: `0.05 / 0.10 m/s`).
