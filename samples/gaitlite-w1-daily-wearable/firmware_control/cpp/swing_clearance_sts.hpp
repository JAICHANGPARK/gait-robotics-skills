#pragma once
#include "swing_clearance_sts.h"

namespace gait::control {

class SwingClearanceStsNode {
public:
    explicit SwingClearanceStsNode(float mass_kg = 75.0f, float dt_s = 0.001f) noexcept
        : state_{mass_kg, 0.43f, 0.42f, 0.07f, 0.20f, 0.042f, 0.015f,
                 0.10f, 0.15f, 0.70f, 48.0f, 45.0f, 28.0f, 400.0f,
                 6.0f, 0.06f, 65.0f, 0.120f, 0.12f, dt_s,
                 0.0f, 0.0f, 0.0f, false, 0.0f, 0.0f, 0.0f, 0.0f} {}

    SwingClearanceOutput step(
        float swing_phase, float grf_swing_n, float grf_stance_n,
        float q_hip_rad, float q_knee_rad, float q_ankle_df_rad,
        float dq_knee_rad_s, float meas_resist_torque_nm, float z_pelvis_m = 0.92f
    ) noexcept {
        return scs_step(&state_, swing_phase, grf_swing_n, grf_stance_n,
                        q_hip_rad, q_knee_rad, q_ankle_df_rad,
                        dq_knee_rad_s, meas_resist_torque_nm, z_pelvis_m);
    }

    float stsKneeTorqueNm(float chair_height_m = 0.46f, float trunk_lean_deg = 25.0f,
                          float crutch_unload_frac = 0.15f) const noexcept {
        return scs_sts_knee_torque_nm(
            state_.patient_mass_kg, state_.thigh_len_m, state_.shank_len_m,
            state_.ankle_height_m, chair_height_m, trunk_lean_deg, crutch_unload_frac, 1.2f);
    }

private:
    SwingClearanceState state_;
};

} // namespace gait::control
