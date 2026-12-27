// Zero-heap C++20 Locked-Weights RL MLP + Layer-0 Ames HOCBF Safety Shield
// Profile: complete_sci_12dof (NO dynamic allocation, noexcept)
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace gait_rl {

class ShieldedRLPolicy {
 public:
  static constexpr int kInDim = 12;
  static constexpr int kH1Dim = 16;
  static constexpr int kH2Dim = 16;
  static constexpr int kOutDim = 3;
  static constexpr double kMaxResidualNm = 18.0000;
  static constexpr double kMaxTorqueNm = 70.0000;
  static constexpr double kMaxSlewNmS = 350.0000;
  static constexpr double kSafeDamping = 18.0000;
  static constexpr double kRomMinRad = -0.4500;
  static constexpr double kRomMaxRad = 1.2000;
  static constexpr double kJNom = 0.2500;

  static constexpr uint32_t kFlagNanGuard = 1u << 0;
  static constexpr uint32_t kFlagTimeout = 1u << 1;
  static constexpr uint32_t kFlagHocbf = 1u << 2;
  static constexpr uint32_t kFlagSlew = 1u << 3;

  static constexpr std::array<std::array<double, kInDim>, kH1Dim> kW1 = {{
  { -0.19044, 0.00126, 0.00591, 0.18000, -0.19868, -0.13836, 0.05052, 0.02828, 0.14169, 0.02391, 0.11527, 0.13406 },
  { 0.12551, 0.04326, -0.13003, 0.05710, -0.19463, 0.15838, -0.02517, 0.15738, 0.09259, 0.08969, -0.14489, -0.12424 },
  { 0.23996, 0.21466, 0.15257, 0.24983, 0.00679, -0.21184, -0.07980, 0.02873, -0.10394, -0.02128, 0.18824, 0.10199 },
  { 0.03871, -0.23763, 0.10543, -0.06823, -0.03889, -0.05061, 0.04286, -0.00077, -0.19178, 0.00318, 0.12507, 0.05008 },
  { -0.00448, 0.20838, -0.12068, -0.04002, 0.21312, -0.01041, 0.00899, -0.23731, -0.13774, -0.18550, -0.22556, 0.10233 },
  { 0.19341, -0.19871, 0.06115, -0.01498, -0.00894, -0.13554, 0.19296, 0.06334, -0.02160, -0.01530, 0.21473, 0.24361 },
  { 0.02282, 0.02990, 0.08488, -0.09619, 0.14990, 0.00095, -0.01055, 0.19223, -0.03347, -0.10281, -0.11548, -0.23345 },
  { 0.07782, 0.04864, -0.02089, 0.01144, -0.00524, 0.21075, -0.11994, -0.00722, 0.00563, 0.16309, 0.15398, 0.02892 },
  { 0.20363, 0.16570, -0.09167, 0.20841, -0.20081, 0.09467, 0.14254, 0.00759, -0.02354, 0.23263, 0.23363, 0.17122 },
  { -0.01043, -0.21785, -0.11677, -0.00079, -0.20167, 0.12378, -0.04434, -0.02530, -0.24298, -0.24989, 0.04032, 0.21609 },
  { -0.20847, 0.14689, -0.12608, 0.06054, 0.12593, 0.22818, 0.08424, 0.06770, -0.17262, -0.09328, 0.04153, 0.13476 },
  { 0.22497, -0.00401, 0.11024, -0.18257, -0.13854, 0.04397, 0.22914, 0.18800, 0.00236, -0.20778, 0.08428, 0.21753 },
  { 0.14172, 0.20751, -0.09700, -0.04398, 0.15400, 0.01002, -0.15165, -0.24293, -0.19693, 0.19389, -0.22431, -0.07649 },
  { -0.07330, 0.13477, -0.23710, 0.00519, -0.08612, -0.09816, -0.08698, -0.18931, 0.22439, 0.03581, 0.15247, -0.17305 },
  { 0.00981, -0.03320, -0.08179, 0.04911, 0.08925, -0.21525, -0.05042, -0.15225, 0.21073, -0.22738, 0.02238, 0.16949 },
  { -0.02409, 0.12735, -0.15574, 0.10547, 0.18891, -0.18543, 0.01497, 0.14270, 0.00843, 0.22829, -0.16980, 0.17219 }
}};
  static constexpr std::array<double, kH1Dim> kB1 = { -0.01100, -0.00746, -0.00859, -0.04213, -0.01951, -0.01559, -0.02366, -0.00024, 0.02802, -0.00843, -0.00323, -0.01742, -0.00179, -0.03799, 0.02966, 0.02967 };
  static constexpr std::array<std::array<double, kH1Dim>, kH2Dim> kW2 = {{
  { 0.13911, 0.15306, -0.11821, 0.19962, 0.16659, 0.06410, -0.04048, 0.12466, 0.15378, 0.07498, 0.20293, -0.06514, -0.15103, 0.02728, 0.03183, 0.01689 },
  { -0.17173, 0.09505, 0.02455, 0.02994, -0.12565, -0.09033, -0.10204, 0.02452, -0.17536, -0.10397, 0.20015, -0.14464, 0.08120, 0.11401, 0.09784, -0.13838 },
  { 0.05724, 0.00292, -0.09821, 0.14845, -0.09194, -0.08158, -0.10522, -0.19233, -0.03888, 0.17514, 0.12178, -0.03761, -0.21321, -0.17756, -0.20989, -0.16587 },
  { 0.08176, 0.03365, 0.19189, -0.06586, 0.12309, 0.04719, 0.06808, 0.05066, 0.18689, -0.08093, -0.12512, -0.01643, 0.21081, 0.16650, 0.08204, 0.15897 },
  { 0.07982, 0.18644, -0.04882, 0.19671, -0.06322, 0.10357, -0.02783, -0.20959, 0.08593, -0.09260, 0.20165, 0.13193, -0.16618, 0.11787, -0.07969, 0.17730 },
  { 0.01855, -0.06931, 0.02678, 0.09754, -0.17046, 0.05235, -0.16796, -0.16470, -0.06422, 0.06507, 0.06855, -0.20733, 0.03438, -0.06337, -0.05099, -0.11471 },
  { -0.03477, -0.12339, -0.16491, 0.01889, 0.07109, 0.19125, 0.08085, -0.04538, -0.10781, -0.15502, -0.20972, -0.09819, -0.00931, -0.10392, -0.08151, 0.19546 },
  { 0.04121, 0.14940, 0.02331, 0.06609, 0.20297, 0.00618, -0.10330, 0.05852, 0.11199, -0.08030, 0.06946, -0.21498, 0.21038, -0.01296, 0.20689, 0.07882 },
  { 0.15933, 0.18798, 0.17866, -0.04441, 0.20952, 0.19844, -0.11769, 0.14478, -0.06878, -0.13157, -0.06199, 0.06029, 0.02147, -0.01141, 0.12700, 0.03546 },
  { -0.13732, 0.05633, -0.15234, 0.17327, 0.19819, 0.13805, 0.14743, 0.08903, 0.12996, 0.06121, -0.18295, -0.05597, 0.10164, -0.15930, 0.10539, 0.21948 },
  { -0.21192, -0.12447, 0.15343, 0.03625, 0.03196, 0.20044, -0.05254, 0.20378, 0.00730, 0.06338, -0.15046, 0.00386, -0.18236, 0.10233, -0.07321, -0.10496 },
  { -0.20170, 0.04080, 0.12639, -0.14863, -0.09112, 0.01811, -0.06282, 0.20801, -0.13697, 0.10868, -0.21584, 0.04662, -0.00879, -0.03403, 0.13734, 0.17694 },
  { 0.21077, 0.21860, -0.14481, 0.00712, -0.14097, 0.01720, -0.14787, 0.17036, 0.00660, 0.16822, 0.06310, -0.21912, -0.05519, -0.05808, -0.12488, -0.15214 },
  { 0.04841, -0.16433, 0.21341, -0.00679, 0.16455, 0.09971, -0.05227, 0.05146, 0.06492, -0.06697, 0.18018, -0.16679, 0.00834, 0.14460, 0.08075, -0.01939 },
  { 0.03754, -0.18368, 0.12278, -0.18134, -0.00228, -0.08271, 0.11145, -0.12054, -0.07700, 0.00276, -0.07405, 0.17913, 0.09849, 0.15719, -0.04265, -0.14223 },
  { 0.13481, -0.12312, 0.08323, -0.06664, 0.12636, -0.03973, 0.13343, -0.05208, -0.15207, 0.10693, 0.06901, -0.16386, -0.10224, 0.14768, -0.07918, 0.15012 }
}};
  static constexpr std::array<double, kH2Dim> kB2 = { -0.00556, -0.03546, 0.01269, -0.02657, 0.04722, 0.00613, -0.03768, -0.02065, -0.00419, -0.00988, -0.04783, 0.02165, 0.01741, -0.01632, 0.01792, 0.04229 };
  static constexpr std::array<std::array<double, kH2Dim>, kOutDim> kW3 = {{
  { 0.20427, 0.17368, 0.22636, 0.08381, 0.02321, -0.14504, -0.07392, -0.08478, 0.21145, 0.11222, -0.24474, 0.02946, -0.12391, -0.08299, 0.07218, -0.04269 },
  { 0.13910, -0.01203, 0.19459, -0.08063, -0.23125, -0.14006, -0.18958, 0.17595, -0.11568, -0.24111, -0.14539, -0.02143, -0.11155, 0.06508, -0.21051, 0.09622 },
  { 0.01948, -0.24430, -0.20220, -0.08501, -0.14030, -0.01827, 0.05304, -0.16461, -0.09528, 0.03381, 0.10591, 0.09057, 0.02958, -0.19597, -0.11456, -0.04023 }
}};
  static constexpr std::array<double, kOutDim> kB3 = { -0.01259, 0.00937, 0.01954 };

  void reset() noexcept { prev_tau_ = 0.0; }

  std::array<double, kOutDim> forward(const std::array<double, kInDim>& obs) const noexcept {
    std::array<double, kH1Dim> h1{};
    std::array<double, kH2Dim> h2{};
    std::array<double, kOutDim> out{};
    for (int i = 0; i < kH1Dim; ++i) {
      double s = kB1[static_cast<size_t>(i)];
      for (int j = 0; j < kInDim; ++j) s += kW1[static_cast<size_t>(i)][static_cast<size_t>(j)] * obs[static_cast<size_t>(j)];
      h1[static_cast<size_t>(i)] = std::tanh(s);
    }
    for (int i = 0; i < kH2Dim; ++i) {
      double s = kB2[static_cast<size_t>(i)];
      for (int j = 0; j < kH1Dim; ++j) s += kW2[static_cast<size_t>(i)][static_cast<size_t>(j)] * h1[static_cast<size_t>(j)];
      h2[static_cast<size_t>(i)] = std::tanh(s);
    }
    for (int i = 0; i < kOutDim; ++i) {
      double s = kB3[static_cast<size_t>(i)];
      for (int j = 0; j < kH2Dim; ++j) s += kW3[static_cast<size_t>(i)][static_cast<size_t>(j)] * h2[static_cast<size_t>(j)];
      out[static_cast<size_t>(i)] = kMaxResidualNm * std::tanh(s);
    }
    return out;
  }

  double step(
      const std::array<double, kInDim>& obs,
      double nominal_tau_nm,
      double q_rad,
      double qd_rad_s,
      double dt_s,
      double policy_age_ms,
      uint32_t& flags) noexcept {
    flags = 0u;
    for (double v : obs) {
      if (!std::isfinite(v)) {
        flags |= kFlagNanGuard;
        prev_tau_ = std::clamp(-kSafeDamping * (std::isfinite(qd_rad_s) ? qd_rad_s : 0.0), -kMaxTorqueNm, kMaxTorqueNm);
        return prev_tau_;
      }
    }
    if (!std::isfinite(nominal_tau_nm) || !std::isfinite(q_rad) || !std::isfinite(qd_rad_s)) {
      flags |= kFlagNanGuard;
      prev_tau_ = std::clamp(-kSafeDamping * (std::isfinite(qd_rad_s) ? qd_rad_s : 0.0), -kMaxTorqueNm, kMaxTorqueNm);
      return prev_tau_;
    }
    if (policy_age_ms > 15.0) {
      flags |= kFlagTimeout;
      prev_tau_ = std::clamp(-kSafeDamping * qd_rad_s, -kMaxTorqueNm, kMaxTorqueNm);
      return prev_tau_;
    }
    const double raw_rl = forward(obs)[0];
    if (!std::isfinite(raw_rl)) {
      flags |= kFlagNanGuard;
      prev_tau_ = std::clamp(-kSafeDamping * qd_rad_s, -kMaxTorqueNm, kMaxTorqueNm);
      return prev_tau_;
    }
    double u = nominal_tau_nm + std::clamp(raw_rl, -kMaxResidualNm, kMaxResidualNm);
    const double u_max = kJNom * (96.0 * (kRomMaxRad - q_rad) - 20.0 * qd_rad_s);
    const double u_min = kJNom * (-20.0 * qd_rad_s - 96.0 * (q_rad - kRomMinRad));
    if (u > u_max) { u = u_max; flags |= kFlagHocbf; }
    if (u < u_min) { u = u_min; flags |= kFlagHocbf; }
    const double max_step = kMaxSlewNmS * dt_s;
    if (std::fabs(u - prev_tau_) > max_step) {
      u = prev_tau_ + std::copysign(max_step, u - prev_tau_);
      flags |= kFlagSlew;
    }
    u = std::clamp(u, -kMaxTorqueNm, kMaxTorqueNm);
    prev_tau_ = u;
    return u;
  }

 private:
  double prev_tau_ = 0.0;
};

}  // namespace gait_rl
