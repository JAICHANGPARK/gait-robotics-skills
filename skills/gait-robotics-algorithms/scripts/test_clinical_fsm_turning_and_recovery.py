#!/usr/bin/env python3
"""Unit tests for clinical_fsm_turning_and_recovery_controller.py (incl. live C99 & C++20)."""

from __future__ import annotations

import math
import pathlib
import shutil
import subprocess
import tempfile
import unittest

import sys

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from clinical_fsm_turning_and_recovery_controller import (
    ClinicalMasterFSM,
    ClinicalState,
    ClonusAndFatigueFilter,
    CommandSource,
    FSMTelemetry,
    TreadmillOvergroundAdapter,
    TripSlipAndFallRecoveryController,
    compute_turn_and_backward_step,
    export_cpp20_and_c99_headers,
    plan_online_icp_recovery_step,
)


class TestClinicalFSMTurningAndRecovery(unittest.TestCase):
    def test_fsm_priority_arbiter_hw_estop_and_ble_guard(self) -> None:
        fsm = ClinicalMasterFSM()
        self.assertTrue(fsm.request_transition(ClinicalState.SEATED, CommandSource.THERAPIST_PENDANT).accepted)
        self.assertFalse(
            fsm.request_transition(
                ClinicalState.STAND_PREP,
                CommandSource.BLE_APP,
                FSMTelemetry(calibrated=True),
            ).accepted
        )
        self.assertTrue(
            fsm.request_transition(
                ClinicalState.STAND_PREP,
                CommandSource.THERAPIST_PENDANT,
                FSMTelemetry(calibrated=True),
            ).accepted
        )
        self.assertTrue(
            fsm.request_transition(
                ClinicalState.STANDING,
                CommandSource.THERAPIST_PENDANT,
                FSMTelemetry(calibrated=True, double_stance=True),
            ).accepted
        )
        # BLE cannot command locomotion
        self.assertFalse(
            fsm.request_transition(
                ClinicalState.WALK_FORWARD,
                CommandSource.BLE_APP,
                FSMTelemetry(calibrated=True, double_stance=True),
            ).accepted
        )
        # HW E-Stop preempts unconditionally
        self.assertTrue(fsm.request_transition(ClinicalState.STANDING, CommandSource.HW_ESTOP).accepted)
        self.assertEqual(fsm.state, ClinicalState.ESTOP_LATCHED)
        # BLE or crutch cannot clear E-Stop
        self.assertFalse(fsm.clear_estop(CommandSource.BLE_APP, sto_ok=True).accepted)
        self.assertFalse(fsm.clear_estop(CommandSource.CRUTCH_UI, sto_ok=True).accepted)
        # Therapist with STO not ok cannot clear
        self.assertFalse(fsm.clear_estop(CommandSource.THERAPIST_PENDANT, sto_ok=False).accepted)
        # Therapist with STO ok clears to SEATED
        self.assertTrue(fsm.clear_estop(CommandSource.THERAPIST_PENDANT, sto_ok=True).accepted)
        self.assertEqual(fsm.state, ClinicalState.SEATED)

    def test_fsm_blocks_uncalibrated_sts_and_walk_to_seated(self) -> None:
        fsm = ClinicalMasterFSM()
        fsm.request_transition(ClinicalState.SEATED, CommandSource.THERAPIST_PENDANT)
        self.assertFalse(
            fsm.request_transition(
                ClinicalState.STAND_PREP,
                CommandSource.THERAPIST_PENDANT,
                FSMTelemetry(calibrated=False),
            ).accepted
        )
        self.assertTrue(
            fsm.request_transition(
                ClinicalState.STAND_PREP,
                CommandSource.THERAPIST_PENDANT,
                FSMTelemetry(calibrated=True),
            ).accepted
        )
        self.assertTrue(
            fsm.request_transition(
                ClinicalState.STANDING,
                CommandSource.THERAPIST_PENDANT,
                FSMTelemetry(calibrated=True, double_stance=True),
            ).accepted
        )
        self.assertTrue(
            fsm.request_transition(
                ClinicalState.WALK_FORWARD,
                CommandSource.CRUTCH_UI,
                FSMTelemetry(calibrated=True, double_stance=True),
            ).accepted
        )
        # Direct jump from locomotion to SEATED or OFF blocked
        self.assertFalse(
            fsm.request_transition(ClinicalState.SEATED, CommandSource.THERAPIST_PENDANT).accepted
        )
        self.assertFalse(
            fsm.request_transition(ClinicalState.OFF, CommandSource.THERAPIST_PENDANT).accepted
        )

    def test_fsm_requires_double_stance_and_low_speed_for_mode_switch(self) -> None:
        fsm = ClinicalMasterFSM(state=ClinicalState.WALK_FORWARD)
        self.assertFalse(
            fsm.request_transition(
                ClinicalState.TURN_LEFT,
                CommandSource.CRUTCH_UI,
                FSMTelemetry(calibrated=True, double_stance=False, com_vel_m_s=0.05),
            ).accepted
        )
        self.assertFalse(
            fsm.request_transition(
                ClinicalState.TURN_LEFT,
                CommandSource.CRUTCH_UI,
                FSMTelemetry(calibrated=True, double_stance=True, com_vel_m_s=0.45),
            ).accepted
        )
        self.assertTrue(
            fsm.request_transition(
                ClinicalState.TURN_LEFT,
                CommandSource.CRUTCH_UI,
                FSMTelemetry(calibrated=True, double_stance=True, com_vel_m_s=0.10),
            ).accepted
        )
        self.assertEqual(fsm.state, ClinicalState.TURN_LEFT)

    def test_curved_turn_outer_gt_inner_and_centripetal_zmp(self) -> None:
        left = compute_turn_and_backward_step("curved_left", nominal_step_length_m=0.40, turn_radius_m=1.2)
        self.assertGreater(left["right_step_length_m"], left["left_step_length_m"])
        self.assertGreater(left["centripetal_zmp_shift_y_m"], 0.0)
        self.assertGreater(left["hip_yaw_step_rad"], 0.0)

        right = compute_turn_and_backward_step("curved_right", nominal_step_length_m=0.40, turn_radius_m=1.2)
        self.assertGreater(right["left_step_length_m"], right["right_step_length_m"])
        self.assertLess(right["centripetal_zmp_shift_y_m"], 0.0)
        self.assertLess(right["hip_yaw_step_rad"], 0.0)

    def test_pivot_turn_zero_stride_and_yaw_clamp(self) -> None:
        piv = compute_turn_and_backward_step("pivot_right", yaw_step_deg=35.0)
        self.assertEqual(piv["left_step_length_m"], 0.0)
        self.assertEqual(piv["right_step_length_m"], 0.0)
        self.assertAlmostEqual(piv["hip_yaw_step_deg"], -20.0, places=3)
        self.assertGreaterEqual(piv["target_clearance_m"], 0.052)

    def test_backward_step_clamped_and_extra_clearance(self) -> None:
        back = compute_turn_and_backward_step(
            "backward",
            nominal_step_length_m=0.55,
            foot_len_m=0.28,
            speed_m_s=0.90,
            base_clearance_m=0.042,
        )
        self.assertLess(back["left_step_length_m"], 0.0)
        self.assertGreaterEqual(back["left_step_length_m"], -0.30)
        self.assertGreaterEqual(back["speed_cmd_m_s"], -0.45)
        self.assertGreaterEqual(back["target_clearance_m"], 0.057)
        self.assertGreater(back["ankle_df_offset_rad"], 0.05)

    def test_trip_early_elevating_vs_late_lowering(self) -> None:
        ctrl = TripSlipAndFallRecoveryController()
        early = ctrl.evaluate(0.25, 0.010, 22.0, 0.0, 0.02, 0.0, 0.05)
        self.assertEqual(early.strategy, "TRIP_ELEVATING")
        self.assertGreater(early.target_clearance_m, 0.080)
        self.assertFalse(early.fast_touchdown)

        late = ctrl.evaluate(0.72, 0.010, 22.0, 0.0, 0.02, 0.0, 0.05)
        self.assertEqual(late.strategy, "TRIP_LOWERING")
        self.assertTrue(late.fast_touchdown)
        self.assertEqual(late.propulsion_scale, 0.0)

    def test_slip_brake_and_fall_mitigation_priority(self) -> None:
        ctrl = TripSlipAndFallRecoveryController()
        slip = ctrl.evaluate(0.30, 0.040, 25.0, 0.42, 0.05, 0.0, 0.02, mass_kg=80.0)
        self.assertEqual(slip.strategy, "SLIP_BRAKE")
        self.assertTrue(slip.fast_touchdown)

        fall = ctrl.evaluate(0.30, 0.010, 25.0, 0.42, 0.55, 0.0, -0.25, mass_kg=100.0)
        self.assertEqual(fall.strategy, "FALL_MITIGATION")
        self.assertEqual(fall.target_fsm_state, ClinicalState.FALL_MITIGATION)
        self.assertEqual(fall.propulsion_scale, 0.0)
        self.assertGreater(fall.viscous_knee_damping_nm_s_rad, 30.0)

    def test_clonus_notch_attenuates_6_5hz_preserves_1hz(self) -> None:
        fs = 200.0
        filt_hi = ClonusAndFatigueFilter(f0_hz=6.5, q_factor=2.0, fs_hz=fs)
        in_hi, out_hi = [], []
        active_seen = False
        for k in range(600):
            x = math.sin(2.0 * math.pi * 6.5 * k / fs)
            y, _, _, active = filt_hi.step_notch(x)
            if k >= 300:
                in_hi.append(x * x)
                out_hi.append(y * y)
                active_seen = active_seen or active
        atten_6_5_db = -10.0 * math.log10(max(1e-12, sum(out_hi) / sum(in_hi)))
        self.assertGreaterEqual(atten_6_5_db, 12.0, f"Expected >= 12 dB notch, got {atten_6_5_db:.2f} dB")
        self.assertTrue(active_seen)

        filt_lo = ClonusAndFatigueFilter(f0_hz=6.5, q_factor=2.0, fs_hz=fs)
        in_lo, out_lo = [], []
        for k in range(800):
            x = math.sin(2.0 * math.pi * 1.0 * k / fs)
            y, _, _, _ = filt_lo.step_notch(x)
            if k >= 400:
                in_lo.append(x * x)
                out_lo.append(y * y)
        loss_1_db = -10.0 * math.log10(max(1e-12, sum(out_lo) / sum(in_lo)))
        self.assertLessEqual(loss_1_db, 1.5, f"Expected <= 1.5 dB loss at 1 Hz, got {loss_1_db:.2f} dB")

    def test_semg_mdf_fatigue_scales_aan_1_0_to_1_35(self) -> None:
        filt = ClonusAndFatigueFilter(mdf_baseline_hz=100.0, max_fatigue_scale=1.35, max_scale_rate_per_s=0.25)
        fi0, s0 = filt.update_fatigue_aan_scale(100.0, 0.5)
        self.assertAlmostEqual(fi0, 0.0, places=6)
        self.assertAlmostEqual(s0, 1.0, places=6)

        fi1, s1 = filt.update_fatigue_aan_scale(55.0, 0.5)
        self.assertAlmostEqual(fi1, 1.0, places=6)
        self.assertAlmostEqual(s1, 1.125, places=6)  # rate limited

        for _ in range(10):
            _, s_final = filt.update_fatigue_aan_scale(55.0, 0.5)
        self.assertAlmostEqual(s_final, 1.35, places=6)

    def test_online_icp_replan_clamped_and_treadmill_bws_adapter(self) -> None:
        icp = plan_online_icp_recovery_step(
            com_x=0.15,
            com_vx=1.20,
            current_zmp_x=0.0,
            remaining_swing_s=0.35,
            thigh_len_m=0.42,
            shank_len_m=0.42,
            swing_tau=0.5,
        )
        self.assertTrue(icp["was_clamped"])
        self.assertLessEqual(abs(icp["target_clamped_m"]), icp["max_reach_m"] + 1e-6)
        self.assertGreater(icp["swing_z_m"], 0.05)

        tm = TreadmillOvergroundAdapter(mode="treadmill", belt_speed_m_s=0.75, bws_pct=40.0).compute_scaling(0.10)
        self.assertAlmostEqual(tm["stance_torque_scale"], 0.60, places=4)
        self.assertAlmostEqual(tm["swing_torque_scale"], 1.0, places=4)
        self.assertAlmostEqual(tm["v_effective_m_s"], 0.85, places=4)

        tm_hi = TreadmillOvergroundAdapter(mode="treadmill", belt_speed_m_s=0.50, bws_pct=85.0).compute_scaling(0.0)
        self.assertAlmostEqual(tm_hi["stance_torque_scale"], 0.40, places=4)

    def test_c99_and_cpp20_headers_live_compile_and_run(self) -> None:
        clang = shutil.which("clang")
        clangpp = shutil.which("clang++")
        with tempfile.TemporaryDirectory() as tmp:
            paths = export_cpp20_and_c99_headers(tmp)
            td = pathlib.Path(tmp)
            self.assertTrue(pathlib.Path(paths["c99_header"]).exists())
            self.assertTrue(pathlib.Path(paths["cpp20_header"]).exists())

            if clang:
                c_drv = td / "drv.c"
                c_drv.write_text(
                    """
#include <assert.h>
#include <math.h>
#include "gait_master_fsm_and_recovery.h"
int main(void) {
  gait_master_fsm_t fsm;
  gait_master_fsm_init(&fsm);
  assert(gait_master_fsm_request(&fsm, GAIT_STATE_SEATED, GAIT_SRC_THERAPIST_PENDANT, 0, 1, 0.0));
  assert(!gait_master_fsm_request(&fsm, GAIT_STATE_STAND_PREP, GAIT_SRC_THERAPIST_PENDANT, 0, 1, 0.0));
  assert(gait_master_fsm_request(&fsm, GAIT_STATE_STAND_PREP, GAIT_SRC_THERAPIST_PENDANT, 1, 1, 0.0));
  assert(gait_master_fsm_request(&fsm, GAIT_STATE_STANDING, GAIT_SRC_THERAPIST_PENDANT, 1, 1, 0.0));
  assert(!gait_master_fsm_request(&fsm, GAIT_STATE_WALK_FORWARD, GAIT_SRC_BLE_APP, 1, 1, 0.0));
  assert(gait_master_fsm_request(&fsm, GAIT_STATE_WALK_FORWARD, GAIT_SRC_CRUTCH_UI, 1, 1, 0.0));
  assert(!gait_master_fsm_request(&fsm, GAIT_STATE_SEATED, GAIT_SRC_THERAPIST_PENDANT, 1, 1, 0.0));
  assert(gait_master_fsm_request(&fsm, GAIT_STATE_STANDING, GAIT_SRC_HW_ESTOP, 1, 1, 0.0));
  assert(fsm.state == GAIT_STATE_ESTOP_LATCHED);
  assert(!gait_master_fsm_clear_estop(&fsm, GAIT_SRC_BLE_APP, 1));
  assert(gait_master_fsm_clear_estop(&fsm, GAIT_SRC_THERAPIST_PENDANT, 1));

  gait_clonus_fatigue_t cf;
  gait_clonus_fatigue_init(&cf);
  double pin = 0.0, pout = 0.0;
  for (int k = 0; k < 600; ++k) {
    double x = sin(2.0 * 3.14159265358979323846 * 6.5 * k / 200.0);
    double damp = 0.0; int act = 0;
    double y = gait_clonus_notch_step(&cf, x, &damp, &act);
    if (k >= 300) { pin += x * x; pout += y * y; }
  }
  assert(-10.0 * log10(pout / pin) >= 12.0);
  assert(gait_eval_recovery(0.25, 0.010, 22.0, 0.0, 0.0, 0.0, 0.0) == GAIT_REC_TRIP_ELEVATING);
  assert(gait_eval_recovery(0.70, 0.010, 22.0, 0.0, 0.0, 0.0, 0.0) == GAIT_REC_TRIP_LOWERING);
  assert(gait_eval_recovery(0.30, 0.040, 0.0, 0.0, 0.55, 0.0, -0.25) == GAIT_REC_FALL_MITIGATION);
  assert(fabs(gait_bws_stance_scale(30.0) - 0.70) < 1e-6);
  return 0;
}
""",
                    encoding="utf-8",
                )
                c_bin = td / "drv_c"
                subprocess.run([clang, "-std=c99", "-Wall", "-Wextra", "-Werror", str(c_drv), "-lm", "-o", str(c_bin)], check=True)
                subprocess.run([str(c_bin)], check=True)

            if clangpp:
                cpp_drv = td / "drv.cpp"
                cpp_drv.write_text(
                    """
#include <cassert>
#include <cmath>
#include "gait_master_fsm_and_recovery.hpp"
int main() {
  gait_master::ClinicalMasterFSM fsm;
  assert(fsm.request(gait_master::ClinicalState::kSeated, gait_master::CommandSource::kTherapistPendant, false, true, 0.0));
  assert(!fsm.request(gait_master::ClinicalState::kStandPrep, gait_master::CommandSource::kTherapistPendant, false, true, 0.0));
  assert(fsm.request(gait_master::ClinicalState::kStandPrep, gait_master::CommandSource::kTherapistPendant, true, true, 0.0));
  assert(fsm.request(gait_master::ClinicalState::kStanding, gait_master::CommandSource::kTherapistPendant, true, true, 0.0));
  assert(!fsm.request(gait_master::ClinicalState::kWalkForward, gait_master::CommandSource::kBleApp, true, true, 0.0));
  assert(fsm.request(gait_master::ClinicalState::kWalkForward, gait_master::CommandSource::kCrutchUi, true, true, 0.0));
  assert(fsm.request(gait_master::ClinicalState::kStanding, gait_master::CommandSource::kHwEstop, true, true, 0.0));
  assert(fsm.state() == gait_master::ClinicalState::kEstopLatched);
  assert(fsm.clear_estop(gait_master::CommandSource::kTherapistPendant, true));

  gait_master::ClonusAndFatigueFilter cf;
  double pin = 0.0, pout = 0.0;
  for (int k = 0; k < 600; ++k) {
    double x = std::sin(2.0 * 3.14159265358979323846 * 6.5 * k / 200.0);
    double damp = 0.0; bool act = false;
    double y = cf.step_notch(x, damp, act);
    if (k >= 300) { pin += x * x; pout += y * y; }
  }
  assert(-10.0 * std::log10(pout / pin) >= 12.0);
  assert(gait_master::eval_recovery(0.25, 0.010, 22.0, 0.0, 0.0, 0.0, 0.0) == gait_master::RecoveryStrategy::kTripElevating);
  assert(gait_master::eval_recovery(0.70, 0.010, 22.0, 0.0, 0.0, 0.0, 0.0) == gait_master::RecoveryStrategy::kTripLowering);
  assert(gait_master::eval_recovery(0.30, 0.040, 0.0, 0.0, 0.55, 0.0, -0.25) == gait_master::RecoveryStrategy::kFallMitigation);
  assert(std::abs(gait_master::bws_stance_scale(30.0) - 0.70) < 1e-6);
  return 0;
}
""",
                    encoding="utf-8",
                )
                cpp_bin = td / "drv_cpp"
                subprocess.run([clangpp, "-std=c++20", "-Wall", "-Wextra", "-Werror", str(cpp_drv), "-o", str(cpp_bin)], check=True)
                subprocess.run([str(cpp_bin)], check=True)


if __name__ == "__main__":
    unittest.main()
