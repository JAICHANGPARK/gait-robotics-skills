#include <cmath>
#include <cstdio>
#include "cpp/active_joint_controller.hpp"
#include "cpp/multi_terrain_gait_controller.hpp"
#include "cpp/asymmetric_load_support.hpp"
#include "../codesign/gait_torque_lut.hpp"

int main() {
  gait_ctrl::GeriatricFrailtyController jc;
  jc.reset();
  uint32_t f_jc = 0;
  double t_jc = jc.step(0.25, 0.10, 0.0, 0.0, 0.20, 0.001, 0.01, f_jc);

  gait_ctrl::GeriatricFrailtyMultiTerrainController mt;
  mt.reset();
  mt.set_terrain(gait_ctrl::TerrainMode::kLevelWalk);
  uint32_t f_mt = 0;
  double t_mt = mt.step(0.35, 0.15, 0.05, 0.001, 0.001, f_mt);
  double t_lut = gait_lut::TorqueProfileLUT::sample_nm(gait_lut::TorqueProfileLUT::kHipPitchNm, 0.35);

  gait::control::AsymmetricLoadSupportNode als(72.0f, 0.001f);
  AsymLoadOutput ao = als.step(530.0f, 176.0f, 1.4f, 0.0f, -0.14f, -0.5f, 1);
  AsymLoadOutput ao_nan = als.step(NAN, 176.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1);

  if (!std::isfinite(t_jc) || !std::isfinite(t_mt) || !std::isfinite(t_lut)) return 1;
  if (!std::isfinite(ao.tau_knee_ext_l) || !std::isfinite(ao.tau_hip_abd_l)) return 2;
  if (!(ao.alpha_l > 0.70f) || !ao.buckle_l || !ao.trendelenburg) return 3;
  if (!ao_nan.nan_fault) return 4;

  std::printf("GAITLITE_CPP20_OK jc=%.3f mt=%.3f lut=%.3f alpha_L=%.2f knee_l=%.2f hip_abd_l=%.2f nan_fault=%d\n",
              t_jc, t_mt, t_lut, ao.alpha_l, ao.tau_knee_ext_l, ao.tau_hip_abd_l, ao_nan.nan_fault);
  return 0;
}
