// Zero-heap C++20 Multi-Terrain Gait Controller (geriatric_frailty, joint=hip)
// Modes: kLevelWalk, kRampAscent (+8.0 deg), kRampDescent (-8.0 deg),
//        kStairAscent (riser 0.175 m), kStairDescent (riser 0.175 m)
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace gait_ctrl {

enum class TerrainMode : uint8_t {
  kLevelWalk = 0,
  kRampAscent = 1,
  kRampDescent = 2,
  kStairAscent = 3,
  kStairDescent = 4,
};

struct TerrainSpec {
  double torque_scale;
  double kp_scale;
  double kd_scale;
  double stride_freq_hz;
  double rom_min_rad;
  double rom_max_rad;
  bool regen_braking;
  std::array<double, 9> ref_rad;
};

class GeriatricFrailtyMultiTerrainController {
 public:
  static constexpr double kPi = 3.14159265358979323846;
  static constexpr double kBlendDurationS = 0.25;
  static constexpr std::array<double, 9> kPhaseGrid = { 0.00, 0.10, 0.25, 0.42, 0.55, 0.68, 0.80, 0.95, 1.00 };
  static constexpr std::array<TerrainSpec, 5> kTerrains = {{
  { 1.00, 1.00, 1.00, 0.85, -0.450, 1.200, false, { 0.43633, 0.38397, 0.08727, -0.17453, -0.08727, 0.26180, 0.48869, 0.47124, 0.43633 } },
  { 1.28, 1.15, 1.05, 0.78, -0.450, 1.320, false, { 0.62832, 0.55851, 0.27925, -0.06981, 0.06981, 0.41888, 0.69813, 0.66323, 0.62832 } },
  { 1.22, 1.10, 1.35, 0.80, -0.450, 1.200, true, { 0.34907, 0.27925, 0.03491, -0.17453, -0.03491, 0.20944, 0.43633, 0.38397, 0.34907 } },
  { 1.65, 1.35, 1.15, 0.62, -0.300, 1.420, false, { 1.01229, 0.83776, 0.48869, 0.20944, 0.24435, 0.73304, 1.15192, 1.08210, 1.01229 } },
  { 1.45, 1.20, 1.55, 0.65, -0.350, 1.250, true, { 0.31416, 0.24435, 0.17453, 0.24435, 0.45379, 0.66323, 0.55851, 0.38397, 0.31416 } },
  }};

  void reset() noexcept {
    cur_ = TerrainMode::kLevelWalk;
    prev_ = TerrainMode::kLevelWalk;
    blend_t_ = kBlendDurationS;
    dob_z_ = 0.0;
    prev_tau_ = 0.0;
  }

  void set_terrain(TerrainMode next) noexcept {
    if (next == cur_) return;
    prev_ = cur_;
    cur_ = next;
    blend_t_ = 0.0;
  }

  double reference_rad(double phase_0_1, TerrainMode mode) const noexcept {
    double p = std::fmod(phase_0_1, 1.0);
    if (p < 0.0) p += 1.0;
    const auto& arr = kTerrains[static_cast<size_t>(mode)].ref_rad;
    for (size_t i = 0; i < 8; ++i) {
      const double p0 = kPhaseGrid[i];
      const double p1 = kPhaseGrid[i + 1];
      if (p >= p0 && p <= p1) {
        const double u = (p - p0) / std::max(p1 - p0, 1e-6);
        const double w = 0.5 * (1.0 - std::cos(kPi * u));
        return arr[i] + w * (arr[i + 1] - arr[i]);
      }
    }
    return arr[0];
  }

  double step(double phase_0_1, double q, double qd, double dt, double cmd_age_s, uint32_t& flags) noexcept {
    flags = 0u;
    if (!std::isfinite(phase_0_1) || !std::isfinite(q) || !std::isfinite(qd) ||
        !std::isfinite(dt) || !std::isfinite(cmd_age_s) || dt <= 0.0 || dt > 0.05) {
      latched_flags_ |= (1u << 4);
      flags = latched_flags_ | (1u << 5);
      dob_z_ = 0.0;
      prev_tau_ = 0.0;
      return 0.0;
    }
    const auto& tc = kTerrains[static_cast<size_t>(cur_)];
    const auto& tp = kTerrains[static_cast<size_t>(prev_)];
    blend_t_ = std::min(kBlendDurationS, blend_t_ + dt);
    const double u_b = blend_t_ / kBlendDurationS;
    const double alpha = 0.5 * (1.0 - std::cos(kPi * u_b));

    const double q_ref = (1.0 - alpha) * reference_rad(phase_0_1, prev_) + alpha * reference_rad(phase_0_1, cur_);
    const double kp = 22.0 * ((1.0 - alpha) * tp.kp_scale + alpha * tc.kp_scale);
    const double kd = 3.4 * ((1.0 - alpha) * tp.kd_scale + alpha * tc.kd_scale);
    const double rom_min = (1.0 - alpha) * tp.rom_min_rad + alpha * tc.rom_min_rad;
    const double rom_max = (1.0 - alpha) * tp.rom_max_rad + alpha * tc.rom_max_rad;
    const double max_tau = 18.0 * ((1.0 - alpha) * tp.torque_scale + alpha * tc.torque_scale);
    const double max_rate = 160.0 * ((1.0 - alpha) * tp.torque_scale + alpha * tc.torque_scale);

    if (cmd_age_s > 0.01) {
      latched_flags_ |= (1u << 0);
      flags = latched_flags_;
      prev_tau_ = std::clamp(-1.5 * qd, -max_tau, max_tau);
      return prev_tau_;
    }
    if (latched_flags_ != 0u) {
      flags = latched_flags_ | (1u << 5);
      if ((latched_flags_ & (1u << 4)) != 0u) {
        prev_tau_ = 0.0;
        return 0.0;
      }
      prev_tau_ = std::clamp(-1.5 * qd, -max_tau, max_tau);
      return prev_tau_;
    }

    const double omega_q = 2.0 * kPi * 18.0;
    const double dz = -omega_q * dob_z_ + omega_q * (prev_tau_ + omega_q * 0.08 * qd - 0.15 * qd);
    dob_z_ += dz * dt;
    const double d_hat = omega_q * 0.08 * qd - dob_z_;

    const double ff_dyn = 3.0 * std::sin(q) + 0.15 * qd;
    double u = kp * (q_ref - q) - kd * qd + ff_dyn - 0.4 * d_hat;

    // 2nd-order Ames HOCBF filter adapted to active terrain ROM (incl. gravity + damping feedforward)
    const double a1 = 12.0, a2 = 8.0;
    const double u_max = ff_dyn + 0.08 * (a1 * a2 * (rom_max - q) - (a1 + a2) * qd);
    const double u_min = ff_dyn + 0.08 * (-(a1 + a2) * qd - a1 * a2 * (q - rom_min));
    if (u_min > u_max) {
      u = (q >= 0.5 * (rom_min + rom_max)) ? u_max : u_min;
      flags |= (1u << 1);
    } else {
      if (u > u_max) { u = u_max; flags |= (1u << 1); }
      if (u < u_min) { u = u_min; flags |= (1u << 1); }
    }

    const double max_step = max_rate * dt;
    if (std::fabs(u - prev_tau_) > max_step) {
      u = prev_tau_ + std::copysign(max_step, u - prev_tau_);
      flags |= (1u << 2);
    }
    u = std::clamp(u, -max_tau, max_tau);
    if (q >= rom_max && u > 0.0) { u = 0.0; flags |= (1u << 6); }
    else if (q <= rom_min && u < 0.0) { u = 0.0; flags |= (1u << 6); }
    prev_tau_ = u;
    return u;
  }

  bool clear_fault(bool sto_ok = true) noexcept {
    if (!sto_ok) return false;
    latched_flags_ = 0u;
    dob_z_ = 0.0;
    prev_tau_ = 0.0;
    return true;
  }

 private:
  TerrainMode cur_ = TerrainMode::kLevelWalk;
  TerrainMode prev_ = TerrainMode::kLevelWalk;
  double blend_t_ = kBlendDurationS;
  double dob_z_ = 0.0;
  double prev_tau_ = 0.0;
  uint32_t latched_flags_ = 0u;
};

}  // namespace gait_ctrl
