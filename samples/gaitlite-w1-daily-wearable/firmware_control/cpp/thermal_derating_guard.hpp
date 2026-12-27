#pragma once
#include "thermal_derating_guard.h"

namespace gait::safety {

class ThermalDeratingGuardNode {
public:
    explicit ThermalDeratingGuardNode(float dt_s = 0.001f) noexcept
        : state_{95.0f, 122.0f, 98.0f, 138.0f, 38.0f, 42.5f, 0.05f, 0.80f, 0.50f, dt_s, 0.0f, false} {}

    ThermalGuardOutput step(float t_j_c, float t_w_c, float t_skin_c,
                            float omega_rad_s, float tau_cmd_nm, float tau_peak_nm) noexcept {
        return tdg_step(&state_, t_j_c, t_w_c, t_skin_c, omega_rad_s, tau_cmd_nm, tau_peak_nm);
    }

private:
    ThermalGuardState state_;
};

} // namespace gait::safety
