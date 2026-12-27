#!/usr/bin/env python3
"""Clinical Master FSM, turning/backward stepping, trip/slip/fall recovery,
5-8 Hz clonus biquad notch + sEMG MDF fatigue-adaptive AAN, online ICP
footstep replanner, treadmill/BWS mode adapter, and zero-heap C99/C++20 export.

Zero-dependency (Python 3 stdlib only). Extends swing_clearance_and_sts_controller.py
(toe-clearance/foot-drag prevention) with perturbation recovery strategies
(Eng et al., 1994 elevating/lowering), Hof et al. (2005) / Pratt et al. (2006)
online capture-point replanning, and IEC 80601-2-78 guarded mode arbitration.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Dict, List, Optional, Tuple


class CommandSource(IntEnum):
    """Priority order: higher numeric value always preempts lower."""

    BLE_APP = 1
    CRUTCH_UI = 2
    THERAPIST_PENDANT = 3
    HW_ESTOP = 4


class ClinicalState(str, Enum):
    """15 clinical master states (14 operational + latched ESTOP)."""

    OFF = "OFF"
    CALIBRATING = "CALIBRATING"
    SEATED = "SEATED"
    STAND_PREP = "STAND_PREP"
    STANDING = "STANDING"
    WALK_FORWARD = "WALK_FORWARD"
    TURN_LEFT = "TURN_LEFT"
    TURN_RIGHT = "TURN_RIGHT"
    PIVOT_LEFT = "PIVOT_LEFT"
    PIVOT_RIGHT = "PIVOT_RIGHT"
    WALK_BACKWARD = "WALK_BACKWARD"
    STAIR_RAMP = "STAIR_RAMP"
    TRIP_SLIP_RECOVERY = "TRIP_SLIP_RECOVERY"
    FALL_MITIGATION = "FALL_MITIGATION"
    ESTOP_LATCHED = "ESTOP_LATCHED"


LOCOMOTION_STATES = frozenset(
    {
        ClinicalState.WALK_FORWARD,
        ClinicalState.TURN_LEFT,
        ClinicalState.TURN_RIGHT,
        ClinicalState.PIVOT_LEFT,
        ClinicalState.PIVOT_RIGHT,
        ClinicalState.WALK_BACKWARD,
        ClinicalState.STAIR_RAMP,
    }
)

EMERGENCY_STATES = frozenset(
    {
        ClinicalState.TRIP_SLIP_RECOVERY,
        ClinicalState.FALL_MITIGATION,
        ClinicalState.ESTOP_LATCHED,
    }
)


@dataclass
class FSMTelemetry:
    calibrated: bool = False
    double_stance: bool = True
    com_vel_m_s: float = 0.0
    sto_ok: bool = True
    bws_active: bool = False


@dataclass
class TransitionResult:
    accepted: bool
    prev_state: ClinicalState
    new_state: ClinicalState
    source: CommandSource
    reason: str


@dataclass
class ClinicalMasterFSM:
    """Guarded clinical master state machine with strict command arbitration."""

    state: ClinicalState = ClinicalState.OFF
    allow_ble_locomotion: bool = False
    max_switch_vel_m_s: float = 0.15
    max_stop_vel_m_s: float = 0.08
    last_source: CommandSource = CommandSource.THERAPIST_PENDANT
    history: List[str] = field(default_factory=list)

    def _record(self, prev: ClinicalState, nxt: ClinicalState, src: CommandSource, reason: str) -> TransitionResult:
        accepted = prev != nxt or reason == "already_in_state"
        if accepted and prev != nxt:
            self.state = nxt
            self.last_source = src
            self.history.append(f"{src.name}:{prev.value}->{nxt.value}({reason})")
        return TransitionResult(
            accepted=accepted,
            prev_state=prev,
            new_state=self.state,
            source=src,
            reason=reason,
        )

    def clear_estop(self, source: CommandSource, sto_ok: bool) -> TransitionResult:
        prev = self.state
        if prev != ClinicalState.ESTOP_LATCHED:
            return TransitionResult(False, prev, prev, source, "not_in_estop")
        if source != CommandSource.THERAPIST_PENDANT:
            return TransitionResult(False, prev, prev, source, "only_therapist_pendant_can_clear_estop")
        if not sto_ok:
            return TransitionResult(False, prev, prev, source, "sto_circuit_not_ok")
        return self._record(prev, ClinicalState.SEATED, source, "estop_cleared_to_seated")

    def request_transition(
        self,
        target: ClinicalState,
        source: CommandSource,
        telemetry: Optional[FSMTelemetry] = None,
    ) -> TransitionResult:
        tm = telemetry if telemetry is not None else FSMTelemetry()
        prev = self.state

        # 1. Hardware E-Stop unconditionally latches from any state.
        if source == CommandSource.HW_ESTOP or target == ClinicalState.ESTOP_LATCHED:
            if source != CommandSource.HW_ESTOP and target == ClinicalState.ESTOP_LATCHED:
                # Software-requested E-Stop is allowed from therapist/crutch as fail-safe.
                if source == CommandSource.BLE_APP:
                    return self._record(prev, ClinicalState.ESTOP_LATCHED, source, "ble_safe_estop_allowed")
            return self._record(prev, ClinicalState.ESTOP_LATCHED, source, "hw_estop_preempt")

        # 2. Latched E-Stop blocks all normal commands until explicit clear_estop.
        if prev == ClinicalState.ESTOP_LATCHED:
            return TransitionResult(False, prev, prev, source, "estop_latched_requires_therapist_clear")

        # 3. Emergency recovery/fall mitigation preempt immediately.
        if target in (ClinicalState.TRIP_SLIP_RECOVERY, ClinicalState.FALL_MITIGATION):
            return self._record(prev, target, source, "emergency_recovery_preempt")

        # 4. Priority guard for leaving emergency recovery states.
        if prev in (ClinicalState.TRIP_SLIP_RECOVERY, ClinicalState.FALL_MITIGATION):
            if source < CommandSource.THERAPIST_PENDANT and target != ClinicalState.STANDING:
                return TransitionResult(False, prev, prev, source, "recovery_exit_requires_therapist_or_standing")
            if not (tm.double_stance and abs(tm.com_vel_m_s) <= self.max_stop_vel_m_s):
                return TransitionResult(False, prev, prev, source, "recovery_exit_requires_stable_standing")
            return self._record(prev, target, source, "recovery_cleared_stable")

        # 5. Same state no-op.
        if target == prev:
            return TransitionResult(True, prev, prev, source, "already_in_state")

        # 6. BLE_APP guard: blocks direct locomotion commands by default.
        if source == CommandSource.BLE_APP and not self.allow_ble_locomotion:
            if target in LOCOMOTION_STATES or target == ClinicalState.STAND_PREP:
                return TransitionResult(False, prev, prev, source, "ble_locomotion_blocked")

        # 7. Never jump directly from locomotion to SEATED or OFF.
        if prev in LOCOMOTION_STATES and target in (ClinicalState.SEATED, ClinicalState.OFF):
            return TransitionResult(False, prev, prev, source, "must_stop_to_standing_before_seated_or_off")

        # 8. Uncalibrated sit-to-stand guard.
        if target in (ClinicalState.STAND_PREP, ClinicalState.STANDING) and prev in (
            ClinicalState.OFF,
            ClinicalState.CALIBRATING,
            ClinicalState.SEATED,
        ):
            if not tm.calibrated:
                return TransitionResult(False, prev, prev, source, "uncalibrated_sts_blocked")

        # 9. Valid forward startup path.
        if prev == ClinicalState.OFF:
            if target in (ClinicalState.CALIBRATING, ClinicalState.SEATED):
                return self._record(prev, target, source, "startup_ok")
            return TransitionResult(False, prev, prev, source, "off_must_enter_calibrating_or_seated")

        if prev == ClinicalState.CALIBRATING:
            if target in (ClinicalState.SEATED, ClinicalState.OFF):
                return self._record(prev, target, source, "calibration_exit_ok")
            return TransitionResult(False, prev, prev, source, "calibrating_must_complete_to_seated")

        if prev == ClinicalState.SEATED:
            if target in (ClinicalState.OFF, ClinicalState.CALIBRATING, ClinicalState.STAND_PREP):
                return self._record(prev, target, source, "seated_transition_ok")
            return TransitionResult(False, prev, prev, source, "seated_must_enter_stand_prep_first")

        if prev == ClinicalState.STAND_PREP:
            if target in (ClinicalState.STANDING, ClinicalState.SEATED):
                return self._record(prev, target, source, "stand_prep_transition_ok")
            return TransitionResult(False, prev, prev, source, "stand_prep_must_reach_standing_or_seated")

        # 10. Mode switching from locomotion requires double stance & low speed.
        if prev in LOCOMOTION_STATES and target in LOCOMOTION_STATES:
            if not tm.double_stance:
                return TransitionResult(False, prev, prev, source, "mode_switch_requires_double_stance")
            if abs(tm.com_vel_m_s) > self.max_switch_vel_m_s:
                return TransitionResult(False, prev, prev, source, "mode_switch_speed_too_high")
            return self._record(prev, target, source, "locomotion_mode_switch_ok")

        # 11. Locomotion -> STANDING stop guard.
        if prev in LOCOMOTION_STATES and target == ClinicalState.STANDING:
            if not tm.double_stance:
                return TransitionResult(False, prev, prev, source, "stop_requires_double_stance")
            if abs(tm.com_vel_m_s) > self.max_stop_vel_m_s:
                return TransitionResult(False, prev, prev, source, "stop_speed_too_high")
            return self._record(prev, target, source, "stopped_to_standing")

        # 12. STANDING transitions.
        if prev == ClinicalState.STANDING:
            if target in LOCOMOTION_STATES:
                if not tm.calibrated:
                    return TransitionResult(False, prev, prev, source, "locomotion_requires_calibration")
                if not tm.double_stance:
                    return TransitionResult(False, prev, prev, source, "start_requires_double_stance")
                return self._record(prev, target, source, "locomotion_start_ok")
            if target in (ClinicalState.SEATED, ClinicalState.OFF):
                return self._record(prev, target, source, "standing_shutdown_ok")

        return TransitionResult(False, prev, prev, source, "transition_not_permitted")


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def compute_turn_and_backward_step(
    mode: str,
    nominal_step_length_m: float = 0.40,
    pelvis_width_m: float = 0.24,
    foot_len_m: float = 0.255,
    foot_width_m: float = 0.095,
    com_height_m: float = 0.90,
    turn_radius_m: float = 1.20,
    yaw_step_deg: float = 15.0,
    speed_m_s: float = 0.60,
    base_clearance_m: float = 0.042,
    gravity: float = 9.81,
) -> Dict[str, float | str]:
    """Compute left/right curved turning, in-place pivot, or backward step kinematics."""
    if mode not in ("curved_left", "curved_right", "pivot_left", "pivot_right", "backward"):
        raise ValueError(f"Unsupported turn/backward mode: {mode}")

    if mode in ("curved_left", "curved_right"):
        r = max(0.55, float(turn_radius_m))
        half_w = 0.5 * max(0.14, float(pelvis_width_m))
        l_nom = max(0.10, float(nominal_step_length_m))
        l_outer = l_nom * (r + half_w) / r
        l_inner = l_nom * max(0.35, (r - half_w) / r)
        # Centripetal lateral ZMP shift toward the turn center (+Y = left, -Y = right).
        safe_lat_margin = max(0.02, 0.5 * foot_width_m + 0.5 * half_w - 0.02)
        dy_mag = _clamp((speed_m_s * speed_m_s / r) * (com_height_m / gravity), 0.0, safe_lat_margin)
        sign = 1.0 if mode == "curved_left" else -1.0
        delta_yaw_rad = sign * (l_nom / r)
        if mode == "curved_left":
            left_step, right_step = l_inner, l_outer
        else:
            left_step, right_step = l_outer, l_inner
        return {
            "mode": mode,
            "left_step_length_m": round(left_step, 4),
            "right_step_length_m": round(right_step, 4),
            "outer_step_length_m": round(l_outer, 4),
            "inner_step_length_m": round(l_inner, 4),
            "centripetal_zmp_shift_y_m": round(sign * dy_mag, 4),
            "hip_yaw_step_rad": round(delta_yaw_rad, 4),
            "hip_yaw_step_deg": round(math.degrees(delta_yaw_rad), 3),
            "target_clearance_m": round(base_clearance_m + 0.006, 4),
            "ankle_df_offset_rad": 0.03,
            "speed_cmd_m_s": round(speed_m_s, 4),
            "stance_width_m": round(pelvis_width_m, 4),
        }

    if mode in ("pivot_left", "pivot_right"):
        sign = 1.0 if mode == "pivot_left" else -1.0
        clamped_deg = _clamp(abs(yaw_step_deg), 1.0, 20.0)
        yaw_rad = sign * math.radians(clamped_deg)
        return {
            "mode": mode,
            "left_step_length_m": 0.0,
            "right_step_length_m": 0.0,
            "outer_step_length_m": 0.0,
            "inner_step_length_m": 0.0,
            "centripetal_zmp_shift_y_m": 0.0,
            "hip_yaw_step_rad": round(yaw_rad, 4),
            "hip_yaw_step_deg": round(math.degrees(yaw_rad), 3),
            "target_clearance_m": round(base_clearance_m + 0.010, 4),
            "ankle_df_offset_rad": 0.04,
            "speed_cmd_m_s": 0.0,
            "stance_width_m": round(pelvis_width_m, 4),
        }

    # Backward stepping: strictly capped stride <= 0.30 m, speed <= 0.45 m/s, extra DF clearance.
    back_mag = min(abs(nominal_step_length_m), 0.30, max(0.18, 1.15 * foot_len_m))
    back_speed = min(abs(speed_m_s), 0.45)
    return {
        "mode": "backward",
        "left_step_length_m": round(-back_mag, 4),
        "right_step_length_m": round(-back_mag, 4),
        "outer_step_length_m": round(-back_mag, 4),
        "inner_step_length_m": round(-back_mag, 4),
        "centripetal_zmp_shift_y_m": 0.0,
        "hip_yaw_step_rad": 0.0,
        "hip_yaw_step_deg": 0.0,
        "target_clearance_m": round(base_clearance_m + 0.015, 4),
        "ankle_df_offset_rad": 0.08,
        "speed_cmd_m_s": round(-back_speed, 4),
        "stance_width_m": round(pelvis_width_m, 4),
    }


@dataclass
class RecoveryDecision:
    strategy: str
    target_fsm_state: ClinicalState
    hip_flex_boost_rad: float
    knee_flex_boost_rad: float
    ankle_df_boost_rad: float
    target_clearance_m: float
    viscous_hip_damping_nm_s_rad: float
    viscous_knee_damping_nm_s_rad: float
    propulsion_scale: float
    fast_touchdown: bool
    alert_therapist: bool


class TripSlipAndFallRecoveryController:
    """Hierarchical perturbation recovery extending foot-drag clearance guard.

    Strategies follow Eng et al. (1994) early-swing elevating (< 0.45) vs
    late-swing lowering (>= 0.45), stance slip braking, and viscous fall arrest.
    """

    def __init__(
        self,
        drag_alarm_m: float = 0.015,
        trip_decel_thresh_m_s2: float = 18.0,
        slip_vel_thresh_m_s: float = 0.25,
        pitch_fall_rad: float = 0.48,
        roll_fall_rad: float = 0.35,
        icp_fall_margin_m: float = -0.18,
    ) -> None:
        self.drag_alarm_m = drag_alarm_m
        self.trip_decel_thresh_m_s2 = trip_decel_thresh_m_s2
        self.slip_vel_thresh_m_s = slip_vel_thresh_m_s
        self.pitch_fall_rad = pitch_fall_rad
        self.roll_fall_rad = roll_fall_rad
        self.icp_fall_margin_m = icp_fall_margin_m

    def evaluate(
        self,
        swing_phase_0_1: float,
        toe_clearance_m: float,
        swing_foot_decel_m_s2: float,
        stance_foot_slip_vel_m_s: float,
        trunk_pitch_rad: float,
        trunk_roll_rad: float,
        icp_margin_m: float,
        mass_kg: float = 75.0,
        base_clearance_m: float = 0.042,
    ) -> RecoveryDecision:
        m_scale = _clamp(mass_kg / 75.0, 0.55, 1.80)

        # 1. Highest priority: Fall mitigation (viscous squat-arrest).
        if (
            abs(trunk_pitch_rad) > self.pitch_fall_rad
            or abs(trunk_roll_rad) > self.roll_fall_rad
            or icp_margin_m < self.icp_fall_margin_m
        ):
            return RecoveryDecision(
                strategy="FALL_MITIGATION",
                target_fsm_state=ClinicalState.FALL_MITIGATION,
                hip_flex_boost_rad=0.18,
                knee_flex_boost_rad=0.42,
                ankle_df_boost_rad=0.10,
                target_clearance_m=base_clearance_m,
                viscous_hip_damping_nm_s_rad=round(18.0 * m_scale, 3),
                viscous_knee_damping_nm_s_rad=round(24.0 * m_scale, 3),
                propulsion_scale=0.0,
                fast_touchdown=True,
                alert_therapist=True,
            )

        # 2. Stance-foot slip braking.
        if abs(stance_foot_slip_vel_m_s) > self.slip_vel_thresh_m_s:
            return RecoveryDecision(
                strategy="SLIP_BRAKE",
                target_fsm_state=ClinicalState.TRIP_SLIP_RECOVERY,
                hip_flex_boost_rad=0.0,
                knee_flex_boost_rad=0.12,
                ankle_df_boost_rad=0.06,
                target_clearance_m=base_clearance_m,
                viscous_hip_damping_nm_s_rad=round(12.0 * m_scale, 3),
                viscous_knee_damping_nm_s_rad=round(16.0 * m_scale, 3),
                propulsion_scale=0.0,
                fast_touchdown=True,
                alert_therapist=True,
            )

        # 3. Trip or severe toe-drag scuff detection.
        tripped = (
            swing_foot_decel_m_s2 > self.trip_decel_thresh_m_s2
            or toe_clearance_m < self.drag_alarm_m
        )
        if tripped:
            if swing_phase_0_1 < 0.45:
                return RecoveryDecision(
                    strategy="TRIP_ELEVATING",
                    target_fsm_state=ClinicalState.TRIP_SLIP_RECOVERY,
                    hip_flex_boost_rad=0.26,
                    knee_flex_boost_rad=0.40,
                    ankle_df_boost_rad=0.16,
                    target_clearance_m=round(base_clearance_m + 0.045, 4),
                    viscous_hip_damping_nm_s_rad=0.0,
                    viscous_knee_damping_nm_s_rad=0.0,
                    propulsion_scale=0.40,
                    fast_touchdown=False,
                    alert_therapist=True,
                )
            return RecoveryDecision(
                strategy="TRIP_LOWERING",
                target_fsm_state=ClinicalState.TRIP_SLIP_RECOVERY,
                hip_flex_boost_rad=-0.10,
                knee_flex_boost_rad=-0.20,
                ankle_df_boost_rad=0.05,
                target_clearance_m=base_clearance_m,
                viscous_hip_damping_nm_s_rad=round(6.0 * m_scale, 3),
                viscous_knee_damping_nm_s_rad=round(10.0 * m_scale, 3),
                propulsion_scale=0.0,
                fast_touchdown=True,
                alert_therapist=True,
            )

        return RecoveryDecision(
            strategy="NOMINAL",
            target_fsm_state=ClinicalState.WALK_FORWARD,
            hip_flex_boost_rad=0.0,
            knee_flex_boost_rad=0.0,
            ankle_df_boost_rad=0.0,
            target_clearance_m=base_clearance_m,
            viscous_hip_damping_nm_s_rad=0.0,
            viscous_knee_damping_nm_s_rad=0.0,
            propulsion_scale=1.0,
            fast_touchdown=False,
            alert_therapist=False,
        )


class ClonusAndFatigueFilter:
    """2nd-order RBJ biquad notch for 5-8 Hz clonus + sEMG MDF fatigue AAN scaling."""

    def __init__(
        self,
        f0_hz: float = 6.5,
        q_factor: float = 2.0,
        fs_hz: float = 200.0,
        clonus_rms_thresh: float = 0.08,
        clonus_damping_gain: float = 4.0,
        mdf_baseline_hz: float = 95.0,
        max_fatigue_scale: float = 1.35,
        max_scale_rate_per_s: float = 0.25,
    ) -> None:
        if fs_hz <= 2.0 * f0_hz or q_factor <= 0.0:
            raise ValueError("Invalid biquad notch parameters (check Nyquist & Q > 0)")
        self.f0_hz = f0_hz
        self.q_factor = q_factor
        self.fs_hz = fs_hz
        self.clonus_rms_thresh = clonus_rms_thresh
        self.clonus_damping_gain = clonus_damping_gain
        self.mdf_baseline_hz = mdf_baseline_hz
        self.max_fatigue_scale = max_fatigue_scale
        self.max_scale_rate_per_s = max_scale_rate_per_s

        w0 = 2.0 * math.pi * f0_hz / fs_hz
        cos_w0 = math.cos(w0)
        alpha = math.sin(w0) / (2.0 * q_factor)
        a0 = 1.0 + alpha
        self.b0 = 1.0 / a0
        self.b1 = -2.0 * cos_w0 / a0
        self.b2 = 1.0 / a0
        self.a1 = -2.0 * cos_w0 / a0
        self.a2 = (1.0 - alpha) / a0

        self.reset()

    def reset(self) -> None:
        # Direct-Form-II Transposed states.
        self._z1 = 0.0
        self._z2 = 0.0
        self._band_ms = 0.0
        self._aan_scale = 1.0

    def step_notch(self, x: float) -> Tuple[float, float, float, bool]:
        """Filter signal sample through 6.5 Hz notch.

        Returns (y_notched, clonus_band_residual, clonus_damping_nm_s_rad, clonus_active).
        """
        y = self.b0 * x + self._z1
        self._z1 = self.b1 * x - self.a1 * y + self._z2
        self._z2 = self.b2 * x - self.a2 * y
        residual = x - y
        # Fast exponential moving RMS (~0.25 s window).
        alpha_rms = min(1.0, 4.0 / self.fs_hz)
        self._band_ms = (1.0 - alpha_rms) * self._band_ms + alpha_rms * (residual * residual)
        rms = math.sqrt(self._band_ms)
        clonus_active = rms > self.clonus_rms_thresh
        damping = 0.0
        if clonus_active:
            damping = min(12.0, self.clonus_damping_gain * (rms / self.clonus_rms_thresh))
        return y, residual, damping, clonus_active

    def update_fatigue_aan_scale(self, mdf_current_hz: float, dt: float) -> Tuple[float, float]:
        """Update rate-limited AAN multiplier [1.0, 1.35] from sEMG median frequency."""
        if self.mdf_baseline_hz <= 0.0:
            return 0.0, 1.0
        drop_ratio = (self.mdf_baseline_hz - mdf_current_hz) / (0.35 * self.mdf_baseline_hz)
        fatigue_index = _clamp(drop_ratio, 0.0, 1.0)
        target_scale = 1.0 + (self.max_fatigue_scale - 1.0) * fatigue_index
        max_delta = max(0.0, self.max_scale_rate_per_s * max(0.0, dt))
        delta = _clamp(target_scale - self._aan_scale, -max_delta, max_delta)
        self._aan_scale = _clamp(self._aan_scale + delta, 1.0, self.max_fatigue_scale)
        return fatigue_index, self._aan_scale


def plan_online_icp_recovery_step(
    com_x: float,
    com_vx: float,
    current_zmp_x: float,
    remaining_swing_s: float,
    com_height_m: float = 0.90,
    thigh_len_m: float = 0.429,
    shank_len_m: float = 0.431,
    swing_tau: float = 0.5,
    x_start: float = 0.0,
    clearance_m: float = 0.042,
    gravity: float = 9.81,
) -> Dict[str, float | bool]:
    """Replan swing-foot landing point online from 3D-LIPM ICP clamped to leg reach."""
    omega = math.sqrt(gravity / max(0.35, com_height_m))
    icp_now = com_x + com_vx / omega
    rem = max(0.0, remaining_swing_s)
    icp_end_unclamped = current_zmp_x + (icp_now - current_zmp_x) * math.exp(omega * rem)

    max_reach = 0.78 * (thigh_len_m + shank_len_m)
    rel_target = icp_end_unclamped - current_zmp_x
    clamped_rel = _clamp(rel_target, -max_reach, max_reach)
    was_clamped = abs(clamped_rel - rel_target) > 1e-6
    x_target = current_zmp_x + clamped_rel

    # C2 quintic spline interpolation.
    t = _clamp(swing_tau, 0.0, 1.0)
    s = 10.0 * t**3 - 15.0 * t**4 + 6.0 * t**5
    eff_clearance = clearance_m + (0.015 if was_clamped else 0.0)
    x_sw = x_start + (x_target - x_start) * s
    z_sw = eff_clearance * 16.0 * (t**2) * ((1.0 - t) ** 2)

    return {
        "omega_n_rad_s": round(omega, 4),
        "icp_now_m": round(icp_now, 4),
        "target_unclamped_m": round(icp_end_unclamped, 4),
        "target_clamped_m": round(x_target, 4),
        "max_reach_m": round(max_reach, 4),
        "was_clamped": was_clamped,
        "swing_x_m": round(x_sw, 4),
        "swing_z_m": round(z_sw, 4),
        "effective_clearance_m": round(eff_clearance, 4),
    }


@dataclass
class TreadmillOvergroundAdapter:
    """Adapter between overground walking and treadmill + BWS harness training."""

    mode: str = "overground"
    belt_speed_m_s: float = 0.0
    bws_pct: float = 0.0

    def compute_scaling(self, v_com_rel_m_s: float) -> Dict[str, float | str]:
        if self.mode not in ("overground", "treadmill"):
            raise ValueError(f"Unsupported mode: {self.mode}")
        bws = _clamp(self.bws_pct, 0.0, 60.0)
        stance_scale = _clamp(1.0 - bws / 100.0, 0.40, 1.00)
        v_eff = (self.belt_speed_m_s + v_com_rel_m_s) if self.mode == "treadmill" else v_com_rel_m_s
        return {
            "mode": self.mode,
            "bws_pct_clamped": round(bws, 2),
            "stance_torque_scale": round(stance_scale, 4),
            "swing_torque_scale": 1.0,
            "v_effective_m_s": round(v_eff, 4),
        }


def generate_c99_header(filt: ClonusAndFatigueFilter) -> str:
    """Emit strict zero-heap ISO C99 header implementing FSM, notch, recovery & BWS."""
    return f"""/* Auto-generated by clinical_fsm_turning_and_recovery_controller.py */
/* Target: Strict ISO C99, zero heap allocation, -Wall -Wextra -Werror clean */
#ifndef GAIT_MASTER_FSM_AND_RECOVERY_H
#define GAIT_MASTER_FSM_AND_RECOVERY_H

#include <math.h>
#include <stdint.h>

typedef enum {{
  GAIT_SRC_BLE_APP = 1,
  GAIT_SRC_CRUTCH_UI = 2,
  GAIT_SRC_THERAPIST_PENDANT = 3,
  GAIT_SRC_HW_ESTOP = 4
}} gait_cmd_source_t;

typedef enum {{
  GAIT_STATE_OFF = 0,
  GAIT_STATE_CALIBRATING = 1,
  GAIT_STATE_SEATED = 2,
  GAIT_STATE_STAND_PREP = 3,
  GAIT_STATE_STANDING = 4,
  GAIT_STATE_WALK_FORWARD = 5,
  GAIT_STATE_TURN_LEFT = 6,
  GAIT_STATE_TURN_RIGHT = 7,
  GAIT_STATE_PIVOT_LEFT = 8,
  GAIT_STATE_PIVOT_RIGHT = 9,
  GAIT_STATE_WALK_BACKWARD = 10,
  GAIT_STATE_STAIR_RAMP = 11,
  GAIT_STATE_TRIP_SLIP_RECOVERY = 12,
  GAIT_STATE_FALL_MITIGATION = 13,
  GAIT_STATE_ESTOP_LATCHED = 14
}} gait_clinical_state_t;

typedef enum {{
  GAIT_REC_NOMINAL = 0,
  GAIT_REC_TRIP_ELEVATING = 1,
  GAIT_REC_TRIP_LOWERING = 2,
  GAIT_REC_SLIP_BRAKE = 3,
  GAIT_REC_FALL_MITIGATION = 4
}} gait_recovery_strategy_t;

typedef struct {{
  gait_clinical_state_t state;
  int allow_ble_locomotion;
  double max_switch_vel_m_s;
  double max_stop_vel_m_s;
}} gait_master_fsm_t;

typedef struct {{
  double z1;
  double z2;
  double band_ms;
  double aan_scale;
  double fs_hz;
  double clonus_rms_thresh;
  double clonus_damping_gain;
  double mdf_baseline_hz;
  double max_fatigue_scale;
}} gait_clonus_fatigue_t;

static inline double gait_fsm_clamp(double v, double lo, double hi) {{
  return (v < lo) ? lo : ((v > hi) ? hi : v);
}}

static inline int gait_is_locomotion_state(gait_clinical_state_t s) {{
  return (s >= GAIT_STATE_WALK_FORWARD && s <= GAIT_STATE_STAIR_RAMP);
}}

static inline void gait_master_fsm_init(gait_master_fsm_t* fsm) {{
  fsm->state = GAIT_STATE_OFF;
  fsm->allow_ble_locomotion = 0;
  fsm->max_switch_vel_m_s = 0.15;
  fsm->max_stop_vel_m_s = 0.08;
}}

static inline int gait_master_fsm_clear_estop(gait_master_fsm_t* fsm,
                                              gait_cmd_source_t src,
                                              int sto_ok) {{
  if (fsm->state != GAIT_STATE_ESTOP_LATCHED) return 0;
  if (src != GAIT_SRC_THERAPIST_PENDANT || !sto_ok) return 0;
  fsm->state = GAIT_STATE_SEATED;
  return 1;
}}

static inline int gait_master_fsm_request(gait_master_fsm_t* fsm,
                                          gait_clinical_state_t target,
                                          gait_cmd_source_t src,
                                          int calibrated,
                                          int double_stance,
                                          double com_vel_m_s) {{
  const gait_clinical_state_t prev = fsm->state;
  if (src == GAIT_SRC_HW_ESTOP || target == GAIT_STATE_ESTOP_LATCHED) {{
    fsm->state = GAIT_STATE_ESTOP_LATCHED;
    return 1;
  }}
  if (prev == GAIT_STATE_ESTOP_LATCHED) return 0;
  if (target == GAIT_STATE_TRIP_SLIP_RECOVERY || target == GAIT_STATE_FALL_MITIGATION) {{
    fsm->state = target;
    return 1;
  }}
  if (prev == target) return 1;
  if (src == GAIT_SRC_BLE_APP && !fsm->allow_ble_locomotion) {{
    if (gait_is_locomotion_state(target) || target == GAIT_STATE_STAND_PREP) return 0;
  }}
  if (gait_is_locomotion_state(prev) && (target == GAIT_STATE_SEATED || target == GAIT_STATE_OFF)) {{
    return 0;
  }}
  if ((target == GAIT_STATE_STAND_PREP || target == GAIT_STATE_STANDING) &&
      (prev == GAIT_STATE_OFF || prev == GAIT_STATE_CALIBRATING || prev == GAIT_STATE_SEATED)) {{
    if (!calibrated) return 0;
  }}
  if (gait_is_locomotion_state(prev) && gait_is_locomotion_state(target)) {{
    if (!double_stance || fabs(com_vel_m_s) > fsm->max_switch_vel_m_s) return 0;
    fsm->state = target;
    return 1;
  }}
  if (gait_is_locomotion_state(prev) && target == GAIT_STATE_STANDING) {{
    if (!double_stance || fabs(com_vel_m_s) > fsm->max_stop_vel_m_s) return 0;
    fsm->state = target;
    return 1;
  }}
  if (prev == GAIT_STATE_STANDING && gait_is_locomotion_state(target)) {{
    if (!calibrated || !double_stance) return 0;
    fsm->state = target;
    return 1;
  }}
  if ((prev == GAIT_STATE_OFF && (target == GAIT_STATE_CALIBRATING || target == GAIT_STATE_SEATED)) ||
      (prev == GAIT_STATE_CALIBRATING && (target == GAIT_STATE_SEATED || target == GAIT_STATE_OFF)) ||
      (prev == GAIT_STATE_SEATED && (target == GAIT_STATE_OFF || target == GAIT_STATE_CALIBRATING || target == GAIT_STATE_STAND_PREP)) ||
      (prev == GAIT_STATE_STAND_PREP && (target == GAIT_STATE_STANDING || target == GAIT_STATE_SEATED)) ||
      (prev == GAIT_STATE_STANDING && (target == GAIT_STATE_SEATED || target == GAIT_STATE_OFF))) {{
    fsm->state = target;
    return 1;
  }}
  if ((prev == GAIT_STATE_TRIP_SLIP_RECOVERY || prev == GAIT_STATE_FALL_MITIGATION) &&
      double_stance && fabs(com_vel_m_s) <= fsm->max_stop_vel_m_s &&
      (target == GAIT_STATE_STANDING || src >= GAIT_SRC_THERAPIST_PENDANT)) {{
    fsm->state = target;
    return 1;
  }}
  return 0;
}}

static inline void gait_clonus_fatigue_init(gait_clonus_fatigue_t* st) {{
  st->z1 = 0.0;
  st->z2 = 0.0;
  st->band_ms = 0.0;
  st->aan_scale = 1.0;
  st->fs_hz = {filt.fs_hz:.8f};
  st->clonus_rms_thresh = {filt.clonus_rms_thresh:.8f};
  st->clonus_damping_gain = {filt.clonus_damping_gain:.8f};
  st->mdf_baseline_hz = {filt.mdf_baseline_hz:.8f};
  st->max_fatigue_scale = {filt.max_fatigue_scale:.8f};
}}

static inline double gait_clonus_notch_step(gait_clonus_fatigue_t* st,
                                            double x,
                                            double* out_damping,
                                            int* out_active) {{
  const double b0 = {filt.b0:.12f};
  const double b1 = {filt.b1:.12f};
  const double b2 = {filt.b2:.12f};
  const double a1 = {filt.a1:.12f};
  const double a2 = {filt.a2:.12f};
  const double y = b0 * x + st->z1;
  st->z1 = b1 * x - a1 * y + st->z2;
  st->z2 = b2 * x - a2 * y;
  const double res = x - y;
  double alpha_rms = 4.0 / st->fs_hz;
  if (alpha_rms > 1.0) alpha_rms = 1.0;
  st->band_ms = (1.0 - alpha_rms) * st->band_ms + alpha_rms * (res * res);
  const double rms = sqrt(st->band_ms);
  const int active = (rms > st->clonus_rms_thresh) ? 1 : 0;
  if (out_active) *out_active = active;
  if (out_damping) {{
    double d = active ? (st->clonus_damping_gain * (rms / st->clonus_rms_thresh)) : 0.0;
    *out_damping = (d > 12.0) ? 12.0 : d;
  }}
  return y;
}}

static inline double gait_fatigue_aan_scale(gait_clonus_fatigue_t* st,
                                            double mdf_current_hz,
                                            double dt) {{
  const double drop = (st->mdf_baseline_hz - mdf_current_hz) / (0.35 * st->mdf_baseline_hz);
  const double fi = gait_fsm_clamp(drop, 0.0, 1.0);
  const double target = 1.0 + (st->max_fatigue_scale - 1.0) * fi;
  const double max_delta = 0.25 * ((dt > 0.0) ? dt : 0.0);
  const double delta = gait_fsm_clamp(target - st->aan_scale, -max_delta, max_delta);
  st->aan_scale = gait_fsm_clamp(st->aan_scale + delta, 1.0, st->max_fatigue_scale);
  return st->aan_scale;
}}

static inline gait_recovery_strategy_t gait_eval_recovery(double swing_phase_0_1,
                                                          double toe_clearance_m,
                                                          double swing_decel_m_s2,
                                                          double stance_slip_vel_m_s,
                                                          double trunk_pitch_rad,
                                                          double trunk_roll_rad,
                                                          double icp_margin_m) {{
  if (fabs(trunk_pitch_rad) > 0.48 || fabs(trunk_roll_rad) > 0.35 || icp_margin_m < -0.18) {{
    return GAIT_REC_FALL_MITIGATION;
  }}
  if (fabs(stance_slip_vel_m_s) > 0.25) {{
    return GAIT_REC_SLIP_BRAKE;
  }}
  if (swing_decel_m_s2 > 18.0 || toe_clearance_m < 0.015) {{
    return (swing_phase_0_1 < 0.45) ? GAIT_REC_TRIP_ELEVATING : GAIT_REC_TRIP_LOWERING;
  }}
  return GAIT_REC_NOMINAL;
}}

static inline double gait_bws_stance_scale(double bws_pct) {{
  const double b = gait_fsm_clamp(bws_pct, 0.0, 60.0);
  return gait_fsm_clamp(1.0 - b / 100.0, 0.40, 1.00);
}}

#endif /* GAIT_MASTER_FSM_AND_RECOVERY_H */
"""


def generate_cpp20_header(filt: ClonusAndFatigueFilter) -> str:
    """Emit strict zero-heap C++20 header implementing FSM, notch, recovery & BWS."""
    return f"""// Auto-generated by clinical_fsm_turning_and_recovery_controller.py
// Target: Strict C++20, zero heap allocation, noexcept, -Wall -Wextra -Werror clean
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace gait_master {{

enum class CommandSource : uint8_t {{
  kBleApp = 1,
  kCrutchUi = 2,
  kTherapistPendant = 3,
  kHwEstop = 4,
}};

enum class ClinicalState : uint8_t {{
  kOff = 0,
  kCalibrating = 1,
  kSeated = 2,
  kStandPrep = 3,
  kStanding = 4,
  kWalkForward = 5,
  kTurnLeft = 6,
  kTurnRight = 7,
  kPivotLeft = 8,
  kPivotRight = 9,
  kWalkBackward = 10,
  kStairRamp = 11,
  kTripSlipRecovery = 12,
  kFallMitigation = 13,
  kEstopLatched = 14,
}};

enum class RecoveryStrategy : uint8_t {{
  kNominal = 0,
  kTripElevating = 1,
  kTripLowering = 2,
  kSlipBrake = 3,
  kFallMitigation = 4,
}};

constexpr bool is_locomotion_state(ClinicalState s) noexcept {{
  return s >= ClinicalState::kWalkForward && s <= ClinicalState::kStairRamp;
}}

class ClinicalMasterFSM {{
 public:
  ClinicalState state() const noexcept {{ return state_; }}
  void set_allow_ble_locomotion(bool allow) noexcept {{ allow_ble_locomotion_ = allow; }}

  bool clear_estop(CommandSource src, bool sto_ok) noexcept {{
    if (state_ != ClinicalState::kEstopLatched) return false;
    if (src != CommandSource::kTherapistPendant || !sto_ok) return false;
    state_ = ClinicalState::kSeated;
    return true;
  }}

  bool request(ClinicalState target, CommandSource src,
               bool calibrated, bool double_stance, double com_vel_m_s) noexcept {{
    const ClinicalState prev = state_;
    if (src == CommandSource::kHwEstop || target == ClinicalState::kEstopLatched) {{
      state_ = ClinicalState::kEstopLatched;
      return true;
    }}
    if (prev == ClinicalState::kEstopLatched) return false;
    if (target == ClinicalState::kTripSlipRecovery || target == ClinicalState::kFallMitigation) {{
      state_ = target;
      return true;
    }}
    if (prev == target) return true;
    if (src == CommandSource::kBleApp && !allow_ble_locomotion_) {{
      if (is_locomotion_state(target) || target == ClinicalState::kStandPrep) return false;
    }}
    if (is_locomotion_state(prev) && (target == ClinicalState::kSeated || target == ClinicalState::kOff)) {{
      return false;
    }}
    if ((target == ClinicalState::kStandPrep || target == ClinicalState::kStanding) &&
        (prev == ClinicalState::kOff || prev == ClinicalState::kCalibrating || prev == ClinicalState::kSeated)) {{
      if (!calibrated) return false;
    }}
    if (is_locomotion_state(prev) && is_locomotion_state(target)) {{
      if (!double_stance || std::abs(com_vel_m_s) > kMaxSwitchVel) return false;
      state_ = target;
      return true;
    }}
    if (is_locomotion_state(prev) && target == ClinicalState::kStanding) {{
      if (!double_stance || std::abs(com_vel_m_s) > kMaxStopVel) return false;
      state_ = target;
      return true;
    }}
    if (prev == ClinicalState::kStanding && is_locomotion_state(target)) {{
      if (!calibrated || !double_stance) return false;
      state_ = target;
      return true;
    }}
    if ((prev == ClinicalState::kOff && (target == ClinicalState::kCalibrating || target == ClinicalState::kSeated)) ||
        (prev == ClinicalState::kCalibrating && (target == ClinicalState::kSeated || target == ClinicalState::kOff)) ||
        (prev == ClinicalState::kSeated && (target == ClinicalState::kOff || target == ClinicalState::kCalibrating || target == ClinicalState::kStandPrep)) ||
        (prev == ClinicalState::kStandPrep && (target == ClinicalState::kStanding || target == ClinicalState::kSeated)) ||
        (prev == ClinicalState::kStanding && (target == ClinicalState::kSeated || target == ClinicalState::kOff))) {{
      state_ = target;
      return true;
    }}
    if ((prev == ClinicalState::kTripSlipRecovery || prev == ClinicalState::kFallMitigation) &&
        double_stance && std::abs(com_vel_m_s) <= kMaxStopVel &&
        (target == ClinicalState::kStanding || src >= CommandSource::kTherapistPendant)) {{
      state_ = target;
      return true;
    }}
    return false;
  }}

 private:
  static constexpr double kMaxSwitchVel = 0.15;
  static constexpr double kMaxStopVel = 0.08;
  ClinicalState state_ = ClinicalState::kOff;
  bool allow_ble_locomotion_ = false;
}};

class ClonusAndFatigueFilter {{
 public:
  void reset() noexcept {{
    z1_ = 0.0;
    z2_ = 0.0;
    band_ms_ = 0.0;
    aan_scale_ = 1.0;
  }}

  double step_notch(double x, double& out_damping, bool& out_active) noexcept {{
    const double y = kB0 * x + z1_;
    z1_ = kB1 * x - kA1 * y + z2_;
    z2_ = kB2 * x - kA2 * y;
    const double res = x - y;
    const double alpha_rms = std::min(1.0, 4.0 / kFsHz);
    band_ms_ = (1.0 - alpha_rms) * band_ms_ + alpha_rms * (res * res);
    const double rms = std::sqrt(band_ms_);
    out_active = rms > kClonusThresh;
    out_damping = out_active ? std::min(12.0, kDampGain * (rms / kClonusThresh)) : 0.0;
    return y;
  }}

  double update_fatigue_aan_scale(double mdf_current_hz, double dt) noexcept {{
    const double drop = (kMdfBase - mdf_current_hz) / (0.35 * kMdfBase);
    const double fi = std::clamp(drop, 0.0, 1.0);
    const double target = 1.0 + (kMaxScale - 1.0) * fi;
    const double max_delta = 0.25 * std::max(0.0, dt);
    aan_scale_ = std::clamp(aan_scale_ + std::clamp(target - aan_scale_, -max_delta, max_delta),
                            1.0, kMaxScale);
    return aan_scale_;
  }}

 private:
  static constexpr double kB0 = {filt.b0:.12f};
  static constexpr double kB1 = {filt.b1:.12f};
  static constexpr double kB2 = {filt.b2:.12f};
  static constexpr double kA1 = {filt.a1:.12f};
  static constexpr double kA2 = {filt.a2:.12f};
  static constexpr double kFsHz = {filt.fs_hz:.8f};
  static constexpr double kClonusThresh = {filt.clonus_rms_thresh:.8f};
  static constexpr double kDampGain = {filt.clonus_damping_gain:.8f};
  static constexpr double kMdfBase = {filt.mdf_baseline_hz:.8f};
  static constexpr double kMaxScale = {filt.max_fatigue_scale:.8f};

  double z1_ = 0.0;
  double z2_ = 0.0;
  double band_ms_ = 0.0;
  double aan_scale_ = 1.0;
}};

constexpr RecoveryStrategy eval_recovery(double swing_phase_0_1,
                                         double toe_clearance_m,
                                         double swing_decel_m_s2,
                                         double stance_slip_vel_m_s,
                                         double trunk_pitch_rad,
                                         double trunk_roll_rad,
                                         double icp_margin_m) noexcept {{
  if (std::abs(trunk_pitch_rad) > 0.48 || std::abs(trunk_roll_rad) > 0.35 || icp_margin_m < -0.18) {{
    return RecoveryStrategy::kFallMitigation;
  }}
  if (std::abs(stance_slip_vel_m_s) > 0.25) {{
    return RecoveryStrategy::kSlipBrake;
  }}
  if (swing_decel_m_s2 > 18.0 || toe_clearance_m < 0.015) {{
    return (swing_phase_0_1 < 0.45) ? RecoveryStrategy::kTripElevating : RecoveryStrategy::kTripLowering;
  }}
  return RecoveryStrategy::kNominal;
}}

constexpr double bws_stance_scale(double bws_pct) noexcept {{
  const double b = std::clamp(bws_pct, 0.0, 60.0);
  return std::clamp(1.0 - b / 100.0, 0.40, 1.00);
}}

}}  // namespace gait_master
"""


def export_cpp20_and_c99_headers(
    out_dir: str | pathlib.Path,
    filt: Optional[ClonusAndFatigueFilter] = None,
) -> Dict[str, str]:
    """Write gait_master_fsm_and_recovery.h and .hpp to out_dir."""
    f = filt if filt is not None else ClonusAndFatigueFilter()
    od = pathlib.Path(out_dir)
    od.mkdir(parents=True, exist_ok=True)
    h_path = od / "gait_master_fsm_and_recovery.h"
    hpp_path = od / "gait_master_fsm_and_recovery.hpp"
    h_path.write_text(generate_c99_header(f), encoding="utf-8")
    hpp_path.write_text(generate_cpp20_header(f), encoding="utf-8")
    return {"c99_header": str(h_path), "cpp20_header": str(hpp_path)}


def _run_demo() -> Dict:
    fsm = ClinicalMasterFSM()
    fsm.request_transition(ClinicalState.SEATED, CommandSource.THERAPIST_PENDANT)
    blocked_sts = fsm.request_transition(
        ClinicalState.STAND_PREP,
        CommandSource.THERAPIST_PENDANT,
        FSMTelemetry(calibrated=False),
    )
    fsm.request_transition(
        ClinicalState.STAND_PREP,
        CommandSource.THERAPIST_PENDANT,
        FSMTelemetry(calibrated=True),
    )
    fsm.request_transition(
        ClinicalState.STANDING,
        CommandSource.THERAPIST_PENDANT,
        FSMTelemetry(calibrated=True, double_stance=True),
    )
    blocked_ble = fsm.request_transition(
        ClinicalState.WALK_FORWARD,
        CommandSource.BLE_APP,
        FSMTelemetry(calibrated=True, double_stance=True),
    )
    fsm.request_transition(
        ClinicalState.WALK_FORWARD,
        CommandSource.CRUTCH_UI,
        FSMTelemetry(calibrated=True, double_stance=True),
    )
    blocked_jump = fsm.request_transition(ClinicalState.SEATED, CommandSource.THERAPIST_PENDANT)

    curved = compute_turn_and_backward_step("curved_left", nominal_step_length_m=0.40, turn_radius_m=1.2)
    pivot = compute_turn_and_backward_step("pivot_right", yaw_step_deg=28.0)
    backward = compute_turn_and_backward_step("backward", nominal_step_length_m=0.42)

    rec = TripSlipAndFallRecoveryController()
    trip_early = rec.evaluate(0.25, 0.010, 22.0, 0.0, 0.05, 0.0, 0.02)
    trip_late = rec.evaluate(0.70, 0.010, 22.0, 0.0, 0.05, 0.0, 0.02)
    fall = rec.evaluate(0.30, 0.030, 0.0, 0.0, 0.55, 0.0, -0.22, mass_kg=95.0)

    cf = ClonusAndFatigueFilter()
    sig_in, sig_out = [], []
    for k in range(600):
        x = math.sin(2.0 * math.pi * 6.5 * k / 200.0)
        y, _, _, _ = cf.step_notch(x)
        if k >= 300:
            sig_in.append(x * x)
            sig_out.append(y * y)
    attenuation_db = -10.0 * math.log10(max(1e-12, sum(sig_out) / sum(sig_in)))
    fi, aan_scale = cf.update_fatigue_aan_scale(60.0, 2.0)

    icp = plan_online_icp_recovery_step(
        com_x=0.10,
        com_vx=0.95,
        current_zmp_x=0.0,
        remaining_swing_s=0.32,
        thigh_len_m=0.429,
        shank_len_m=0.431,
    )
    tm = TreadmillOvergroundAdapter(mode="treadmill", belt_speed_m_s=0.80, bws_pct=30.0).compute_scaling(0.05)

    return {
        "fsm": {
            "state": fsm.state.value,
            "blocked_uncalibrated_sts": not blocked_sts.accepted,
            "blocked_ble_walk": not blocked_ble.accepted,
            "blocked_walk_to_seated": not blocked_jump.accepted,
        },
        "curved_left": curved,
        "pivot_right": pivot,
        "backward": backward,
        "recovery": {
            "early_trip": trip_early.strategy,
            "late_trip": trip_late.strategy,
            "fall_arrest": fall.strategy,
            "fall_knee_damping_95kg": fall.viscous_knee_damping_nm_s_rad,
        },
        "clonus_and_fatigue": {
            "notch_6_5hz_attenuation_db": round(attenuation_db, 2),
            "fatigue_index": round(fi, 3),
            "aan_fatigue_scale": round(aan_scale, 3),
        },
        "icp_replan": icp,
        "treadmill_bws": tm,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clinical Master FSM, turning/backward, recovery, clonus notch & C99/C++20 exporter"
    )
    parser.add_argument("--demo", action="store_true", help="Run full verification demo and print JSON")
    parser.add_argument("--emit-headers", action="store_true", help="Export C99 and C++20 headers")
    parser.add_argument("--out-dir", type=str, default=None, help="Output directory for exported headers")
    args = parser.parse_args()

    out: Dict = {}
    if args.demo:
        out["demo"] = _run_demo()
    if args.emit_headers:
        if not args.out_dir:
            parser.error("--emit-headers requires --out-dir")
        out["exported"] = export_cpp20_and_c99_headers(args.out_dir)

    if out:
        print(json.dumps(out, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
