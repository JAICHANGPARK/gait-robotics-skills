#pragma once
#include "../c/stm32_asymmetric_load_support.h"

namespace gait::control {

class AsymmetricLoadSupportNode {
public:
    explicit AsymmetricLoadSupportNode(float mass_kg = 75.0f, float dt_s = 0.001f) noexcept
        : state_{mass_kg, 95.0f, 65.0f, 450.0f, 0.62f, 0.65f, 0.087266f, 18.0f, 180.0f, 22.0f, dt_s, 0, 0, 0, 0} {}

    AsymLoadOutput step(float grf_l, float grf_r, float dq_k_l, float dq_k_r,
                        float roll_rad, float roll_vel, int weak_side = 2) noexcept {
        return als_step(&state_, grf_l, grf_r, dq_k_l, dq_k_r, roll_rad, roll_vel, weak_side);
    }

private:
    AsymLoadSupport state_;
};

} // namespace gait::control
