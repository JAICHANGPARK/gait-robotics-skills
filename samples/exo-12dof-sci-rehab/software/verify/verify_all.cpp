#include <cmath>
#include <cstdio>
#include "../cpp/multi_terrain_gait_controller.hpp"
#include "../cpp/asymmetric_load_support.hpp"
#include "../torque_lut/gait_torque_lut.hpp"
#include "../rl/rl_shielded_policy.hpp"

int main() {
  gait_ctrl::CompleteSciMultiTerrainController mt; mt.reset();
  mt.set_terrain(gait_ctrl::TerrainMode::kStairAscent);
  uint32_t f_mt = 0;
  double t_mt = mt.step(0.49, 0.45, 0.1, 0.001, 0.001, f_mt);
  double t_lut = gait_lut::TorqueProfileLUT::sample_nm(gait_lut::TorqueProfileLUT::kAnklePitchNm, 0.49);

  gait_rl::ShieldedRLPolicy rl; rl.reset();
  std::array<double, 12> obs = {0.2, 0.9, -0.01, 0.03, 0.25, 0.1, 0.4, -0.05, -0.02, 0.0, 0.65, 0.0};
  uint32_t f_rl = 0;
  double t_rl = rl.step(obs, t_mt, 0.25, 0.1, 0.001, 5.0, f_rl);
  obs[0] = NAN;
  uint32_t f_nan = 0;
  double t_nan = rl.step(obs, t_mt, 0.25, 0.1, 0.001, 5.0, f_nan);

  gait::control::AsymmetricLoadSupportNode als(102.0f, 0.001f);
  AsymLoadOutput ao = als.step(750.0f, 250.0f, 1.5f, 0.0f, -0.15f, -0.4f, 1);
  AsymLoadOutput ao_nan = als.step(NAN, 250.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1);

  if (!std::isfinite(t_mt) || !std::isfinite(t_lut) || !std::isfinite(t_rl) || !std::isfinite(t_nan)) return 1;
  if (!(f_nan & 1u)) return 2;
  if (!(ao.alpha_l > 0.70f) || !ao.buckle_l || !ao.trendelenburg || !ao_nan.nan_fault) return 3;
  std::printf("CPP20_STACK_OK mt=%.3fNm lut=%.3fNm rl=%.3fNm nan_guard_tau=%.3fNm alpha_L=%.2f knee_l=%.2fNm\n",
              t_mt, t_lut, t_rl, t_nan, ao.alpha_l, ao.tau_knee_ext_l);
  return 0;
}
