#include <math.h>
#include <stdio.h>
#include "c/stm32_joint_controller.h"
#include "c/stm32_multi_terrain_controller.h"
#include "c/stm32_asymmetric_load_support.h"
#include "../codesign/gait_torque_lut.h"

int main(void) {
  geriatricfrailty_state_t jc;
  geriatricfrailty_reset(&jc);
  uint32_t f_jc = 0u;
  double t_jc = geriatricfrailty_step(&jc, 0.25, 0.10, 0.0, 0.0, 0.20, 0.001, 0.01, &f_jc);

  geriatricfrailty_mt_state_t mt;
  geriatricfrailty_mt_reset(&mt);
  geriatricfrailty_mt_set_terrain(&mt, GERIATRICFRAILTY_MT_LEVEL_WALK);
  uint32_t f_mt = 0u;
  double t_mt = geriatricfrailty_mt_step(&mt, 0.35, 0.15, 0.05, 0.001, 0.001, &f_mt);
  double t_lut = gait_lut_sample_nm(gait_lut_hip_pitch_nm, 0.35);

  AsymLoadSupport als = {72.0f, 95.0f, 65.0f, 450.0f, 0.62f, 0.65f, 0.087266f, 18.0f, 180.0f, 22.0f, 0.001f, 0, 0, 0, 0};
  AsymLoadOutput ao = als_step(&als, 530.0f, 176.0f, 1.4f, 0.0f, -0.14f, -0.5f, 1);
  AsymLoadOutput ao_nan = als_step(&als, NAN, 176.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1);

  if (!isfinite(t_jc) || !isfinite(t_mt) || !isfinite(t_lut)) return 1;
  if (!isfinite(ao.tau_knee_ext_l) || !isfinite(ao.tau_hip_abd_l)) return 2;
  if (!(ao.alpha_l > 0.70f) || !ao.buckle_l || !ao.trendelenburg) return 3;
  if (!ao_nan.nan_fault) return 4;

  printf("GAITLITE_C99_OK   jc=%.3f mt=%.3f lut=%.3f alpha_L=%.2f knee_l=%.2f hip_abd_l=%.2f nan_fault=%d\n",
         t_jc, t_mt, t_lut, ao.alpha_l, ao.tau_knee_ext_l, ao.tau_hip_abd_l, ao_nan.nan_fault);
  return 0;
}
