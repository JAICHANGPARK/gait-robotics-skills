/* Embedded C99 Multi-Terrain Gait Controller (geriatric_frailty, joint=hip) */
/* Terrains: 0=LEVEL, 1=RAMP_UP (+8.0 deg), 2=RAMP_DOWN (-8.0 deg), 3=STAIR_UP (0.175 m), 4=STAIR_DOWN */
#ifndef GERIATRICFRAILTY_MT_H
#define GERIATRICFRAILTY_MT_H

#include <math.h>
#include <stdint.h>

typedef enum {
  GERIATRICFRAILTY_MT_LEVEL_WALK = 0,
  GERIATRICFRAILTY_MT_RAMP_ASCENT = 1,
  GERIATRICFRAILTY_MT_RAMP_DESCENT = 2,
  GERIATRICFRAILTY_MT_STAIR_ASCENT = 3,
  GERIATRICFRAILTY_MT_STAIR_DESCENT = 4
} geriatricfrailty_mt_terrain_t;

typedef struct {
  double torque_scale;
  double kp_scale;
  double kd_scale;
  double rom_min_rad;
  double rom_max_rad;
  double ref_rad[9];
} geriatricfrailty_mt_spec_t;

typedef struct {
  geriatricfrailty_mt_terrain_t cur;
  geriatricfrailty_mt_terrain_t prev;
  double blend_t;
  double dob_z;
  double prev_tau;
  uint32_t latched_flags;
} geriatricfrailty_mt_state_t;

static const double geriatricfrailty_mt_phase_grid[9] = { 0.00, 0.10, 0.25, 0.42, 0.55, 0.68, 0.80, 0.95, 1.00 };
static const geriatricfrailty_mt_spec_t geriatricfrailty_mt_terrains[5] = {
  { 1.00, 1.00, 1.00, -0.450, 1.200, { 0.43633, 0.38397, 0.08727, -0.17453, -0.08727, 0.26180, 0.48869, 0.47124, 0.43633 } },
  { 1.28, 1.15, 1.05, -0.450, 1.320, { 0.62832, 0.55851, 0.27925, -0.06981, 0.06981, 0.41888, 0.69813, 0.66323, 0.62832 } },
  { 1.22, 1.10, 1.35, -0.450, 1.200, { 0.34907, 0.27925, 0.03491, -0.17453, -0.03491, 0.20944, 0.43633, 0.38397, 0.34907 } },
  { 1.65, 1.35, 1.15, -0.300, 1.420, { 1.01229, 0.83776, 0.48869, 0.20944, 0.24435, 0.73304, 1.15192, 1.08210, 1.01229 } },
  { 1.45, 1.20, 1.55, -0.350, 1.250, { 0.31416, 0.24435, 0.17453, 0.24435, 0.45379, 0.66323, 0.55851, 0.38397, 0.31416 } },
};

static inline void geriatricfrailty_mt_reset(geriatricfrailty_mt_state_t* s) {
  s->cur = GERIATRICFRAILTY_MT_LEVEL_WALK;
  s->prev = GERIATRICFRAILTY_MT_LEVEL_WALK;
  s->blend_t = 0.25;
  s->dob_z = 0.0;
  s->prev_tau = 0.0;
  s->latched_flags = 0u;
}

static inline int geriatricfrailty_mt_clear_fault(geriatricfrailty_mt_state_t* s, int sto_ok) {
  if (!sto_ok) return 0;
  s->latched_flags = 0u;
  s->dob_z = 0.0;
  s->prev_tau = 0.0;
  return 1;
}

static inline void geriatricfrailty_mt_set_terrain(geriatricfrailty_mt_state_t* s, geriatricfrailty_mt_terrain_t next) {
  if (next == s->cur || (int)next < 0 || (int)next > 4) return;
  s->prev = s->cur;
  s->cur = next;
  s->blend_t = 0.0;
}

static inline double geriatricfrailty_mt_ref_rad(double phase_0_1, geriatricfrailty_mt_terrain_t mode) {
  double p = fmod(phase_0_1, 1.0);
  if (p < 0.0) p += 1.0;
  const double* arr = geriatricfrailty_mt_terrains[(int)mode].ref_rad;
  for (int i = 0; i < 8; ++i) {
    double p0 = geriatricfrailty_mt_phase_grid[i];
    double p1 = geriatricfrailty_mt_phase_grid[i + 1];
    if (p >= p0 && p <= p1) {
      double denom = (p1 - p0 > 1e-6) ? (p1 - p0) : 1e-6;
      double u = (p - p0) / denom;
      double w = 0.5 * (1.0 - cos(3.14159265358979323846 * u));
      return arr[i] + w * (arr[i + 1] - arr[i]);
    }
  }
  return arr[0];
}

static inline double geriatricfrailty_mt_step(geriatricfrailty_mt_state_t* s, double phase_0_1, double q, double qd, double dt, double cmd_age_s, uint32_t* flags) {
  *flags = 0u;
  if (!isfinite(phase_0_1) || !isfinite(q) || !isfinite(qd) ||
      !isfinite(dt) || !isfinite(cmd_age_s) || dt <= 0.0 || dt > 0.05) {
    s->latched_flags |= 16u;
    *flags = s->latched_flags | 32u;
    s->dob_z = 0.0;
    s->prev_tau = 0.0;
    return 0.0;
  }
  const geriatricfrailty_mt_spec_t* tc = &geriatricfrailty_mt_terrains[(int)s->cur];
  const geriatricfrailty_mt_spec_t* tp = &geriatricfrailty_mt_terrains[(int)s->prev];
  s->blend_t += dt;
  if (s->blend_t > 0.25) s->blend_t = 0.25;
  double alpha = 0.5 * (1.0 - cos(3.14159265358979323846 * (s->blend_t / 0.25)));

  double q_ref = (1.0 - alpha) * geriatricfrailty_mt_ref_rad(phase_0_1, s->prev) + alpha * geriatricfrailty_mt_ref_rad(phase_0_1, s->cur);
  double kp = 22.0 * ((1.0 - alpha) * tp->kp_scale + alpha * tc->kp_scale);
  double kd = 3.4 * ((1.0 - alpha) * tp->kd_scale + alpha * tc->kd_scale);
  double rom_min = (1.0 - alpha) * tp->rom_min_rad + alpha * tc->rom_min_rad;
  double rom_max = (1.0 - alpha) * tp->rom_max_rad + alpha * tc->rom_max_rad;
  double max_tau = 18.0 * ((1.0 - alpha) * tp->torque_scale + alpha * tc->torque_scale);
  double max_rate = 160.0 * ((1.0 - alpha) * tp->torque_scale + alpha * tc->torque_scale);

  if (cmd_age_s > 0.01) {
    s->latched_flags |= 1u;
    *flags = s->latched_flags;
    double wd = -1.5 * qd;
    if (wd > max_tau) wd = max_tau;
    if (wd < -max_tau) wd = -max_tau;
    s->prev_tau = wd;
    return wd;
  }
  if (s->latched_flags != 0u) {
    *flags = s->latched_flags | 32u;
    if ((s->latched_flags & 16u) != 0u) {
      s->prev_tau = 0.0;
      return 0.0;
    }
    double wd = -1.5 * qd;
    if (wd > max_tau) wd = max_tau;
    if (wd < -max_tau) wd = -max_tau;
    s->prev_tau = wd;
    return wd;
  }

  double omega_q = 6.283185307179586 * 18.0;
  double dz = -omega_q * s->dob_z + omega_q * (s->prev_tau + omega_q * 0.08 * qd - 0.15 * qd);
  s->dob_z += dz * dt;
  double d_hat = omega_q * 0.08 * qd - s->dob_z;
  double ff_dyn = 3.0 * sin(q) + 0.15 * qd;
  double u = kp * (q_ref - q) - kd * qd + ff_dyn - 0.4 * d_hat;

  double u_max = ff_dyn + 0.08 * (96.0 * (rom_max - q) - 20.0 * qd);
  double u_min = ff_dyn + 0.08 * (-20.0 * qd - 96.0 * (q - rom_min));
  if (u_min > u_max) {
    u = (q >= 0.5 * (rom_min + rom_max)) ? u_max : u_min;
    *flags |= 2u;
  } else {
    if (u > u_max) { u = u_max; *flags |= 2u; }
    if (u < u_min) { u = u_min; *flags |= 2u; }
  }

  double max_step = max_rate * dt;
  double delta = u - s->prev_tau;
  if (fabs(delta) > max_step) {
    u = s->prev_tau + (delta >= 0.0 ? max_step : -max_step);
    *flags |= 4u;
  }
  if (u > max_tau) u = max_tau;
  if (u < -max_tau) u = -max_tau;
  if (q >= rom_max && u > 0.0) { u = 0.0; *flags |= 64u; }
  else if (q <= rom_min && u < 0.0) { u = 0.0; *flags |= 64u; }
  s->prev_tau = u;
  return u;
}

#endif /* GERIATRICFRAILTY_MT_H */
