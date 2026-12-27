#ifndef IMU_MOTION_COMPENSATOR_H
#define IMU_MOTION_COMPENSATOR_H
/* Zero-heap C99 IMU mounting alignment, shock-gated Madgwick, ZUPT & trunk-tilt compensator. */
#include <math.h>
#include <stdbool.h>

typedef struct {
    float r_sb[9];
    float q[4];
    float gyro_bias[3];
    float max_torque_nm;
} GaitImuCompensator;

typedef struct {
    float roll_rad;
    float pitch_rad;
    float yaw_rad;
    float tau_hip_pitch_nm;
    float tau_hip_roll_nm;
    bool shock_gated;
} GaitImuOutput;

static inline void gait_imu_init(GaitImuCompensator *st) {
    static const float init_r[9] = {0.97814760f, -0.02893571f, 0.20588831f, 0.00000000f, 0.99026807f, 0.13917310f, -0.20791169f, -0.13613183f, 0.96862834f};
    for (int i = 0; i < 9; ++i) { st->r_sb[i] = init_r[i]; }
    st->q[0] = 1.0f; st->q[1] = 0.0f; st->q[2] = 0.0f; st->q[3] = 0.0f;
    st->gyro_bias[0] = 0.0f; st->gyro_bias[1] = 0.0f; st->gyro_bias[2] = 0.0f;
    st->max_torque_nm = 35.000f;
}

static inline GaitImuOutput gait_imu_update(
    GaitImuCompensator *st, float ax, float ay, float az,
    float gx, float gy, float gz, float dt, bool stance_zupt) {
    GaitImuOutput out = {0.0f, 0.0f, 0.0f, 0.0f, 0.0f, false};
    if (dt <= 0.0f || !isfinite(ax) || !isfinite(ay) || !isfinite(az) ||
        !isfinite(gx) || !isfinite(gy) || !isfinite(gz)) {
        return out;
    }
    const float kG = 9.80665f;
    const float abx = st->r_sb[0]*ax + st->r_sb[1]*ay + st->r_sb[2]*az;
    const float aby = st->r_sb[3]*ax + st->r_sb[4]*ay + st->r_sb[5]*az;
    const float abz = st->r_sb[6]*ax + st->r_sb[7]*ay + st->r_sb[8]*az;
    const float wbx = st->r_sb[0]*gx + st->r_sb[1]*gy + st->r_sb[2]*gz;
    const float wby = st->r_sb[3]*gx + st->r_sb[4]*gy + st->r_sb[5]*gz;
    const float wbz = st->r_sb[6]*gx + st->r_sb[7]*gy + st->r_sb[8]*gz;

    const float a_norm = sqrtf(abx*abx + aby*aby + abz*abz);
    const float w_norm = sqrtf(wbx*wbx + wby*wby + wbz*wbz);
    const float delta_g = fabsf((a_norm / kG) - 1.0f);

    if (stance_zupt || (w_norm < 0.12f && delta_g < 0.08f)) {
        st->gyro_bias[0] = 0.99f * st->gyro_bias[0] + 0.01f * wbx;
        st->gyro_bias[1] = 0.99f * st->gyro_bias[1] + 0.01f * wby;
        st->gyro_bias[2] = 0.99f * st->gyro_bias[2] + 0.01f * wbz;
    }
    const float wx = wbx - st->gyro_bias[0];
    const float wy = wby - st->gyro_bias[1];
    const float wz = wbz - st->gyro_bias[2];

    float beta = 0.06f;
    if (delta_g >= 0.35f) {
        beta = 0.002f;
        out.shock_gated = true;
    } else if (delta_g > 0.15f) {
        beta = 0.06f + ((delta_g - 0.15f) / 0.20f) * (0.002f - 0.06f);
        out.shock_gated = true;
    }

    float *q = st->q;
    float qd0 = 0.5f * (-q[1]*wx - q[2]*wy - q[3]*wz);
    float qd1 = 0.5f * ( q[0]*wx + q[2]*wz - q[3]*wy);
    float qd2 = 0.5f * ( q[0]*wy - q[1]*wz + q[3]*wx);
    float qd3 = 0.5f * ( q[0]*wz + q[1]*wy - q[2]*wx);

    if (a_norm > 1e-6f) {
        const float anx = abx / a_norm, any_ = aby / a_norm, anz = abz / a_norm;
        const float f1 = 2.0f * (q[1]*q[3] - q[0]*q[2]) - anx;
        const float f2 = 2.0f * (q[0]*q[1] + q[2]*q[3]) - any_;
        const float f3 = 2.0f * (0.5f - q[1]*q[1] - q[2]*q[2]) - anz;
        const float s0 = -2.0f*q[2]*f1 + 2.0f*q[1]*f2;
        const float s1 =  2.0f*q[3]*f1 + 2.0f*q[0]*f2 - 4.0f*q[1]*f3;
        const float s2 = -2.0f*q[0]*f1 + 2.0f*q[3]*f2 - 4.0f*q[2]*f3;
        const float s3 =  2.0f*q[1]*f1 + 2.0f*q[2]*f2;
        const float sn = sqrtf(s0*s0 + s1*s1 + s2*s2 + s3*s3);
        if (sn > 1e-12f) {
            const float inv_s = beta / sn;
            qd0 -= s0 * inv_s; qd1 -= s1 * inv_s; qd2 -= s2 * inv_s; qd3 -= s3 * inv_s;
        }
    }
    q[0] += qd0 * dt; q[1] += qd1 * dt; q[2] += qd2 * dt; q[3] += qd3 * dt;
    const float qn = sqrtf(q[0]*q[0] + q[1]*q[1] + q[2]*q[2] + q[3]*q[3]);
    if (qn > 1e-12f) { q[0] /= qn; q[1] /= qn; q[2] /= qn; q[3] /= qn; }

    out.roll_rad  = atan2f(2.0f*(q[0]*q[1] + q[2]*q[3]), 1.0f - 2.0f*(q[1]*q[1] + q[2]*q[2]));
    const float sp = fmaxf(-1.0f, fminf(1.0f, 2.0f*(q[0]*q[2] - q[3]*q[1])));
    out.pitch_rad = asinf(sp);
    out.yaw_rad   = atan2f(2.0f*(q[0]*q[3] + q[1]*q[2]), 1.0f - 2.0f*(q[2]*q[2] + q[3]*q[3]));

    const float tp = -120.0f * out.pitch_rad - 18.0f * wy;
    const float tr = -100.0f * out.roll_rad  - 15.0f * wx;
    out.tau_hip_pitch_nm = fmaxf(-st->max_torque_nm, fminf(st->max_torque_nm, tp));
    out.tau_hip_roll_nm  = fmaxf(-st->max_torque_nm, fminf(st->max_torque_nm, tr));
    return out;
}

#endif /* IMU_MOTION_COMPENSATOR_H */
