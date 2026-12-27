#include <math.h>
#include <stdio.h>
#include "../c/stm32_multi_terrain_controller.h"
#include "../c/stm32_asymmetric_load_support.h"
#include "../torque_lut/gait_torque_lut.h"
#include "../rl/rl_shielded_policy.h"

int main(void) {
  completesci_mt_state_t mt; completesci_mt_reset(&mt);
  completesci_mt_set_terrain(&mt, COMPLETESCI_MT_STAIR_ASCENT);
  uint32_t f_mt = 0u;
  double t_mt = completesci_mt_step(&mt, 0.49, 0.45, 0.1, 0.001, 0.001, &f_mt);
  double t_lut = gait_lut_sample_nm(gait_lut_ankle_pitch_nm, 0.49);

  gait_rl_state_t rl; gait_rl_reset(&rl);
  double obs[12] = {0.2, 0.9, -0.01, 0.03, 0.25, 0.1, 0.4, -0.05, -0.02, 0.0, 0.65, 0.0};
  uint32_t f_rl = 0u;
  double t_rl = gait_rl_step(&rl, obs, t_mt, 0.25, 0.1, 0.001, 5.0, &f_rl);
  obs[0] = NAN;
  uint32_t f_nan = 0u;
  double t_nan = gait_rl_step(&rl, obs, t_mt, 0.25, 0.1, 0.001, 5.0, &f_nan);

  AsymLoadSupport als = {102.0f, 120.0f, 80.0f, 450.0f, 0.62f, 0.65f, 0.087266f, 24.0f, 180.0f, 22.0f, 0.001f, 0, 0, 0, 0};
  AsymLoadOutput ao = als_step(&als, 750.0f, 250.0f, 1.5f, 0.0f, -0.15f, -0.4f, 1);
  AsymLoadOutput ao_nan = als_step(&als, NAN, 250.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1);

  if (!isfinite(t_mt) || !isfinite(t_lut) || !isfinite(t_rl) || !isfinite(t_nan)) return 1;
  if (!(f_nan & 1u)) return 2;
  if (!(ao.alpha_l > 0.70f) || !ao.buckle_l || !ao.trendelenburg || !ao_nan.nan_fault) return 3;
  printf("C99_STACK_OK   mt=%.3fNm lut=%.3fNm rl=%.3fNm nan_guard_tau=%.3fNm alpha_L=%.2f knee_l=%.2fNm\n",
         t_mt, t_lut, t_rl, t_nan, ao.alpha_l, ao.tau_knee_ext_l);
  return 0;
}
