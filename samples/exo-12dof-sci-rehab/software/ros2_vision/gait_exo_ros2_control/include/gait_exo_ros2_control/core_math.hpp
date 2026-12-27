// Standalone zero-heap C++20 active control core (no ROS dependencies).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace gait_exo_core {

struct JointParams {
  double j_nom = 0.14;
  double b_nom = 0.22;
  double m_l_g = 5.0;
  double coulomb_nm = 0.18;
  double omega_q = 94.2477796;  // 2*pi*15 Hz
  double kp = 22.0;
  double kd = 2.4;
  double rom_min_rad = -0.45;
  double rom_max_rad = 1.20;
  double max_torque_nm = 35.0;
  double max_rate_nm_s = 250.0;
  double safe_damping = 2.2;
  double watchdog_s = 0.008;
  double cbf_a1 = 12.0;
  double cbf_a2 = 8.0;
};

struct SafetyFlags {
  static constexpr uint32_t kWatchdog = (1u << 0);
  static constexpr uint32_t kCbf      = (1u << 1);
  static constexpr uint32_t kSlew     = (1u << 2);
  static constexpr uint32_t kClamp    = (1u << 3);
};

class JointActiveCore {
 public:
  explicit JointActiveCore(const JointParams& p = JointParams{}) noexcept : p_(p) {}

  void reset() noexcept {
    dob_z_ = 0.0;
    prev_tau_ = 0.0;
    last_d_hat_ = 0.0;
  }

  double step(double q, double q_dot, double q_d, double q_d_dot,
              double tau_ff, double dt, double cmd_age_s,
              uint32_t& flags) noexcept {
    flags = 0u;
    if (cmd_age_s > p_.watchdog_s) {
      flags |= SafetyFlags::kWatchdog;
      return finalize(-p_.safe_damping * q_dot, dt, flags);
    }

    const double dz = -p_.omega_q * dob_z_ +
                      p_.omega_q * (prev_tau_ + p_.omega_q * p_.j_nom * q_dot - p_.b_nom * q_dot);
    dob_z_ += dz * dt;
    last_d_hat_ = p_.omega_q * p_.j_nom * q_dot - dob_z_;

    const double g_ff = p_.m_l_g * std::sin(q);
    const double f_ff = p_.b_nom * q_dot + p_.coulomb_nm * std::tanh(q_dot / 0.05);
    double u = p_.kp * (q_d - q) + p_.kd * (q_d_dot - q_dot) + tau_ff + g_ff + f_ff - 0.5 * last_d_hat_;

    const double u_max_cbf = p_.j_nom * (p_.cbf_a1 * p_.cbf_a2 * (p_.rom_max_rad - q) - (p_.cbf_a1 + p_.cbf_a2) * q_dot);
    const double u_min_cbf = p_.j_nom * (-(p_.cbf_a1 + p_.cbf_a2) * q_dot - p_.cbf_a1 * p_.cbf_a2 * (q - p_.rom_min_rad));
    const double u_cbf = std::clamp(u, u_min_cbf, u_max_cbf);
    if (std::abs(u_cbf - u) > 1e-9) {
      flags |= SafetyFlags::kCbf;
    }
    return finalize(u_cbf, dt, flags);
  }

 private:
  double finalize(double tau, double dt, uint32_t& flags) noexcept {
    const double max_step = p_.max_rate_nm_s * dt;
    const double delta = tau - prev_tau_;
    if (std::abs(delta) > max_step) {
      flags |= SafetyFlags::kSlew;
      tau = prev_tau_ + std::copysign(max_step, delta);
    }
    const double clamped = std::clamp(tau, -p_.max_torque_nm, p_.max_torque_nm);
    if (clamped != tau) {
      flags |= SafetyFlags::kClamp;
    }
    prev_tau_ = clamped;
    return clamped;
  }

  JointParams p_;
  double dob_z_ = 0.0;
  double prev_tau_ = 0.0;
  double last_d_hat_ = 0.0;
};

}  // namespace gait_exo_core
