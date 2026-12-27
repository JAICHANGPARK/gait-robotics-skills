#pragma once
// Zero-heap C++20 IMU mounting alignment, shock-gated Madgwick, ZUPT & trunk-tilt compensator.
#include <array>
#include <cmath>

namespace gait::imu {

struct ImuOutput {
    float roll_rad{0.0f};
    float pitch_rad{0.0f};
    float yaw_rad{0.0f};
    float tau_hip_pitch_nm{0.0f};
    float tau_hip_roll_nm{0.0f};
    bool shock_gated{false};
};

class ImuMotionCompensator {
public:
    static constexpr float kG = 9.80665f;
    static constexpr float kBetaNom = 0.06f;
    static constexpr float kBetaMin = 0.002f;
    static constexpr float kMaxTorqueNm = 35.000f;

    std::array<float, 9> r_sb{{0.97814760f, -0.02893571f, 0.20588831f, 0.00000000f, 0.99026807f, 0.13917310f, -0.20791169f, -0.13613183f, 0.96862834f}};
    std::array<float, 4> q{{1.0f, 0.0f, 0.0f, 0.0f}};
    std::array<float, 3> gyro_bias{{0.0f, 0.0f, 0.0f}};

    ImuOutput update(float ax, float ay, float az, float gx, float gy, float gz, float dt, bool stance_zupt) noexcept {
        ImuOutput out{};
        if (dt <= 0.0f || !std::isfinite(ax) || !std::isfinite(ay) || !std::isfinite(az) ||
            !std::isfinite(gx) || !std::isfinite(gy) || !std::isfinite(gz)) {
            return out;
        }
        const float abx = r_sb[0]*ax + r_sb[1]*ay + r_sb[2]*az;
        const float aby = r_sb[3]*ax + r_sb[4]*ay + r_sb[5]*az;
        const float abz = r_sb[6]*ax + r_sb[7]*ay + r_sb[8]*az;
        const float wbx = r_sb[0]*gx + r_sb[1]*gy + r_sb[2]*gz;
        const float wby = r_sb[3]*gx + r_sb[4]*gy + r_sb[5]*gz;
        const float wbz = r_sb[6]*gx + r_sb[7]*gy + r_sb[8]*gz;

        const float a_norm = std::sqrt(abx*abx + aby*aby + abz*abz);
        const float w_norm = std::sqrt(wbx*wbx + wby*wby + wbz*wbz);
        const float delta_g = std::fabs((a_norm / kG) - 1.0f);

        if (stance_zupt || (w_norm < 0.12f && delta_g < 0.08f)) {
            gyro_bias[0] = 0.99f * gyro_bias[0] + 0.01f * wbx;
            gyro_bias[1] = 0.99f * gyro_bias[1] + 0.01f * wby;
            gyro_bias[2] = 0.99f * gyro_bias[2] + 0.01f * wbz;
        }
        const float wx = wbx - gyro_bias[0];
        const float wy = wby - gyro_bias[1];
        const float wz = wbz - gyro_bias[2];

        float beta = kBetaNom;
        if (delta_g >= 0.35f) {
            beta = kBetaMin;
            out.shock_gated = true;
        } else if (delta_g > 0.15f) {
            beta = kBetaNom + ((delta_g - 0.15f) / 0.20f) * (kBetaMin - kBetaNom);
            out.shock_gated = true;
        }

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
            const float sn = std::sqrt(s0*s0 + s1*s1 + s2*s2 + s3*s3);
            if (sn > 1e-12f) {
                const float inv_s = beta / sn;
                qd0 -= s0 * inv_s; qd1 -= s1 * inv_s; qd2 -= s2 * inv_s; qd3 -= s3 * inv_s;
            }
        }
        q[0] += qd0 * dt; q[1] += qd1 * dt; q[2] += qd2 * dt; q[3] += qd3 * dt;
        const float qn = std::sqrt(q[0]*q[0] + q[1]*q[1] + q[2]*q[2] + q[3]*q[3]);
        if (qn > 1e-12f) { q[0] /= qn; q[1] /= qn; q[2] /= qn; q[3] /= qn; }

        out.roll_rad  = std::atan2(2.0f*(q[0]*q[1] + q[2]*q[3]), 1.0f - 2.0f*(q[1]*q[1] + q[2]*q[2]));
        const float sp = std::fmax(-1.0f, std::fmin(1.0f, 2.0f*(q[0]*q[2] - q[3]*q[1])));
        out.pitch_rad = std::asin(sp);
        out.yaw_rad   = std::atan2(2.0f*(q[0]*q[3] + q[1]*q[2]), 1.0f - 2.0f*(q[2]*q[2] + q[3]*q[3]));

        const float tp = -120.0f * out.pitch_rad - 18.0f * wy;
        const float tr = -100.0f * out.roll_rad  - 15.0f * wx;
        out.tau_hip_pitch_nm = std::fmax(-kMaxTorqueNm, std::fmin(kMaxTorqueNm, tp));
        out.tau_hip_roll_nm  = std::fmax(-kMaxTorqueNm, std::fmin(kMaxTorqueNm, tr));
        return out;
    }
};

} // namespace gait::imu
