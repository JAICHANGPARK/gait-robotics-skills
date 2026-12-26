#!/usr/bin/env python3
"""Incomplete-paralysis AAN impedance, admittance, sEMG assist, and IEC 80601-2-78 safety supervisor.

Zero-dependency (Python 3 stdlib only) reference implementation covering:
  - SafetySupervisor (watchdog fallback, overspeed damping, soft ROM wall, slew-rate & torque clamp)
  - AANImpedanceController (Hogan, 1985; Emken et al., 2007 forgetting-factor adaptation)
  - AdmittanceLoop (M_d * q_ddot + B_d * q_dot + K_d * (q - q0) = tau_ext)
  - SEMGProportionalAssist (1st-order activation + nonlinear shaping)
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class SafetyLimits:
    """Hardware and clinical safety envelope parameters (IEC 80601-2-78 aligned)."""

    max_torque_nm: float = 40.0
    max_torque_rate_nm_s: float = 250.0
    rom_min_rad: float = -0.35
    rom_max_rad: float = 1.65
    soft_wall_margin_rad: float = 0.08
    soft_wall_stiffness: float = 80.0
    max_velocity_rad_s: float = 6.0
    safe_damping_nm_s_rad: float = 4.0
    watchdog_timeout_s: float = 0.008
    dt_max_s: float = 0.05


class SafetySupervisor:
    """Deterministic multi-layer safety supervisor wrapping any controller output."""

    def __init__(self, limits: SafetyLimits | None = None) -> None:
        self.limits = limits or SafetyLimits()
        self.prev_torque_nm: float = 0.0
        self.fault_latched: bool = False
        self.latched_reasons: List[str] = []

    def reset(self) -> None:
        self.prev_torque_nm = 0.0
        self.fault_latched = False
        self.latched_reasons = []

    def clear_fault(self, sto_ok: bool = True, cmd_torque_nm: float = 0.0) -> bool:
        """Manually clear latched faults only when STO is closed and command torque is ~0."""
        if not sto_ok or not math.isfinite(cmd_torque_nm) or abs(cmd_torque_nm) > 0.5:
            return False
        self.fault_latched = False
        self.latched_reasons = []
        self.prev_torque_nm = 0.0
        return True

    def _latch(self, reason: str, flags: List[str]) -> None:
        self.fault_latched = True
        if reason not in self.latched_reasons:
            self.latched_reasons.append(reason)
        if reason not in flags:
            flags.append(reason)

    def filter(
        self,
        cmd_torque_nm: float,
        q_rad: float,
        q_dot_rad_s: float,
        dt: float,
        cmd_age_s: float = 0.0,
        sto_ok: bool = True,
    ) -> Tuple[float, List[str]]:
        """Apply safety checks and return (safe_torque_nm, active_flags)."""
        if math.isfinite(dt) and dt <= 0.0:
            raise ValueError("dt must be positive")

        flags: List[str] = []
        lim = self.limits

        # 0. Non-finite (NaN/Inf) input guard -> immediate latched zero-torque shutdown
        if not all(math.isfinite(v) for v in (cmd_torque_nm, q_rad, q_dot_rad_s, dt, cmd_age_s)):
            self._latch("NAN_INPUT_FAULT", flags)
            self.prev_torque_nm = 0.0
            return 0.0, flags

        # 0b. Control-loop dt overrun guard -> latch fault (prevents integrator/DOB blow-up)
        if dt > lim.dt_max_s:
            self._latch("DT_OVERRUN_FAULT", flags)
            self.prev_torque_nm = 0.0
            return 0.0, flags

        # 0c. Hardware STO open -> immediate latched zero-torque shutdown
        if not sto_ok:
            self._latch("STO_OPEN_FAULT", flags)
            self.prev_torque_nm = 0.0
            return 0.0, flags

        # 1. Watchdog timeout -> latched safe viscous damped fallback
        if cmd_age_s > lim.watchdog_timeout_s:
            self._latch("WATCHDOG_DAMPED_FALLBACK", flags)
            tau = -lim.safe_damping_nm_s_rad * q_dot_rad_s
            return self._apply_limits(tau, dt, flags, q_rad)

        # 1b. Persistent fault latch until explicit clear_fault()/reset()
        if self.fault_latched:
            flags.append("FAULT_LATCHED")
            flags.extend(r for r in self.latched_reasons if r not in flags)
            if any(r in self.latched_reasons for r in ("NAN_INPUT_FAULT", "DT_OVERRUN_FAULT", "STO_OPEN_FAULT")):
                self.prev_torque_nm = 0.0
                return 0.0, flags
            tau = -lim.safe_damping_nm_s_rad * q_dot_rad_s
            return self._apply_limits(tau, dt, flags, q_rad)

        tau = cmd_torque_nm

        # 2. Overspeed viscous braking
        if abs(q_dot_rad_s) > lim.max_velocity_rad_s:
            flags.append("OVERSPEED_DAMPING")
            excess_v = q_dot_rad_s - math.copysign(lim.max_velocity_rad_s, q_dot_rad_s)
            tau -= lim.safe_damping_nm_s_rad * excess_v

        # 3. Soft virtual ROM wall inside mechanical/anatomical stops
        low_wall = lim.rom_min_rad + lim.soft_wall_margin_rad
        high_wall = lim.rom_max_rad - lim.soft_wall_margin_rad
        if q_rad < low_wall:
            flags.append("SOFT_ROM_WALL_LOW")
            tau += lim.soft_wall_stiffness * (low_wall - q_rad)
        elif q_rad > high_wall:
            flags.append("SOFT_ROM_WALL_HIGH")
            tau -= lim.soft_wall_stiffness * (q_rad - high_wall)

        return self._apply_limits(tau, dt, flags, q_rad)

    def _apply_limits(self, tau: float, dt: float, flags: List[str], q_rad: float = 0.0) -> Tuple[float, List[str]]:
        lim = self.limits
        max_delta = lim.max_torque_rate_nm_s * dt
        delta = tau - self.prev_torque_nm
        if abs(delta) > max_delta:
            flags.append("SLEW_RATE_LIMITED")
            tau = self.prev_torque_nm + math.copysign(max_delta, delta)

        clamped = max(-lim.max_torque_nm, min(lim.max_torque_nm, tau))
        if clamped != tau:
            flags.append("TORQUE_CLAMPED")

        # 4. Hard ROM outward-torque block (never push joint past anatomical hard stop)
        if q_rad >= lim.rom_max_rad and clamped > 0.0:
            clamped = 0.0
            flags.append("HARD_ROM_CLAMP_HIGH")
        elif q_rad <= lim.rom_min_rad and clamped < 0.0:
            clamped = 0.0
            flags.append("HARD_ROM_CLAMP_LOW")

        self.prev_torque_nm = clamped
        return clamped, flags


@dataclass
class AANImpedanceController:
    """Impedance controller with Emken et al. (2007) forgetting-factor stiffness adaptation."""

    kp_init: float = 20.0
    kp_min: float = 2.0
    kp_max: float = 80.0
    kd: float = 2.5
    gamma_forget: float = 0.995
    alpha_err: float = 0.8
    deadzone_rad: float = 0.04

    kp: float = 0.0

    def __post_init__(self) -> None:
        self.kp = self.kp_init

    def step(
        self,
        q_rad: float,
        q_dot_rad_s: float,
        q_d_rad: float,
        q_d_dot_rad_s: float,
        tau_ff_nm: float = 0.0,
    ) -> Tuple[float, float, float]:
        """Compute impedance torque and update adaptive stiffness kp.

        Returns (torque_nm, updated_kp, tracking_error_rad).
        """
        err = q_d_rad - q_rad
        excess_err = max(0.0, abs(err) - self.deadzone_rad)

        # Emken-style forgetting factor update prevents patient slacking
        self.kp = max(
            self.kp_min,
            min(self.kp_max, self.gamma_forget * self.kp + self.alpha_err * excess_err),
        )

        # Deadzone tunnel: zero spring torque inside permitted corridor
        if abs(err) <= self.deadzone_rad:
            spring_err = 0.0
        else:
            spring_err = err - math.copysign(self.deadzone_rad, err)

        torque = self.kp * spring_err + self.kd * (q_d_dot_rad_s - q_dot_rad_s) + tau_ff_nm
        return torque, self.kp, err


@dataclass
class AdmittanceLoop:
    """Virtual mass-damper-spring admittance loop integrated via semi-implicit Euler."""

    mass: float = 0.5
    damping: float = 4.0
    stiffness: float = 25.0
    q_rest_rad: float = 0.0

    q_ref: float = 0.0
    q_ref_dot: float = 0.0

    def step(self, tau_ext_nm: float, dt: float) -> Tuple[float, float]:
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        accel = (
            tau_ext_nm
            - self.damping * self.q_ref_dot
            - self.stiffness * (self.q_ref - self.q_rest_rad)
        ) / self.mass
        self.q_ref_dot += accel * dt
        self.q_ref += self.q_ref_dot * dt
        return self.q_ref, self.q_ref_dot


@dataclass
class SEMGProportionalAssist:
    """1st-order sEMG activation filter + nonlinear shaping + proportional assist torque."""

    tau_act_s: float = 0.05
    shape_a: float = -1.5
    gain_nm: float = 18.0

    a_flex: float = 0.0
    a_ext: float = 0.0

    def _shape(self, a: float) -> float:
        a_c = max(0.0, min(1.0, a))
        if abs(self.shape_a) < 1e-6:
            return a_c
        return (math.exp(self.shape_a * a_c) - 1.0) / (math.exp(self.shape_a) - 1.0)

    def step(self, u_flex: float, u_ext: float, dt: float) -> Tuple[float, float, float]:
        """Update activation states from normalized envelopes u in [0, 1] and return assist torque."""
        if dt <= 0.0:
            raise ValueError("dt must be positive")
        alpha = min(1.0, dt / max(self.tau_act_s, 1e-6))
        self.a_flex += alpha * (max(0.0, min(1.0, u_flex)) - self.a_flex)
        self.a_ext += alpha * (max(0.0, min(1.0, u_ext)) - self.a_ext)

        shaped_flex = self._shape(self.a_flex)
        shaped_ext = self._shape(self.a_ext)
        torque = self.gain_nm * (shaped_flex - shaped_ext)
        return torque, shaped_flex, shaped_ext


def cbf_rom_safety_filter(
    u_nom_nm: float,
    q_rad: float,
    q_dot_rad_s: float,
    rom_min_rad: float,
    rom_max_rad: float,
    inertia_kg_m2: float = 0.15,
    alpha1: float = 12.0,
    alpha2: float = 8.0,
    ff_torque_nm: float = 0.0,
) -> Tuple[float, bool]:
    """2nd-order High-Order Control Barrier Function (Ames et al., 2019) ROM filter.

    Enforces forward invariance of [rom_min_rad, rom_max_rad] under I * q_ddot = u - ff_torque_nm
    (gravity + friction/damping compensation) via minimally invasive torque projection.
    Returns (safe_torque_nm, intervened).
    """
    if inertia_kg_m2 <= 0.0 or rom_min_rad >= rom_max_rad:
        raise ValueError("Invalid inertia or ROM bounds")
    if not all(math.isfinite(v) for v in (u_nom_nm, q_rad, q_dot_rad_s, ff_torque_nm)):
        return 0.0, True

    u_max_cbf = ff_torque_nm + inertia_kg_m2 * (
        alpha1 * alpha2 * (rom_max_rad - q_rad) - (alpha1 + alpha2) * q_dot_rad_s
    )
    u_min_cbf = ff_torque_nm + inertia_kg_m2 * (
        -(alpha1 + alpha2) * q_dot_rad_s - alpha1 * alpha2 * (q_rad - rom_min_rad)
    )
    if u_min_cbf > u_max_cbf:
        # Infeasible corridor (e.g., high velocity near boundary): always restore toward ROM center
        q_mid = 0.5 * (rom_min_rad + rom_max_rad)
        u_safe = u_max_cbf if q_rad >= q_mid else u_min_cbf
        return u_safe, True
    u_safe = max(u_min_cbf, min(u_max_cbf, u_nom_nm))
    return u_safe, (abs(u_safe - u_nom_nm) > 1e-9)


def _run_demo() -> dict:
    dt = 0.005
    steps = 400  # 2.0 s

    # Scenario A: High-effort patient stays inside deadzone -> stiffness decays (anti-slacking)
    aan_high = AANImpedanceController(kp_init=30.0)
    for _ in range(steps):
        aan_high.step(q_rad=0.49, q_dot_rad_s=0.0, q_d_rad=0.50, q_d_dot_rad_s=0.0)

    # Scenario B: Low-effort / fatigued patient lags by 0.25 rad -> stiffness ramps up
    aan_low = AANImpedanceController(kp_init=30.0)
    for _ in range(steps):
        aan_low.step(q_rad=0.25, q_dot_rad_s=0.0, q_d_rad=0.50, q_d_dot_rad_s=0.0)

    # Safety supervisor saturation + watchdog verification
    sup = SafetySupervisor()
    safe_tau, flags = sup.filter(cmd_torque_nm=120.0, q_rad=0.5, q_dot_rad_s=0.0, dt=0.005)
    sup.reset()
    wd_tau, wd_flags = sup.filter(
        cmd_torque_nm=15.0, q_rad=0.5, q_dot_rad_s=2.0, dt=0.005, cmd_age_s=0.02
    )

    # sEMG proportional assist sample
    emg = SEMGProportionalAssist()
    emg_tau = 0.0
    for _ in range(60):
        emg_tau, _, _ = emg.step(u_flex=0.6, u_ext=0.1, dt=dt)

    # Ames (2019) HOCBF ROM safety filter sample near upper stop
    cbf_tau, cbf_active = cbf_rom_safety_filter(
        u_nom_nm=20.0, q_rad=1.55, q_dot_rad_s=1.8, rom_min_rad=-0.35, rom_max_rad=1.65
    )

    return {
        "aan_high_effort_kp_start": 30.0,
        "aan_high_effort_kp_end": round(aan_high.kp, 3),
        "aan_low_effort_kp_start": 30.0,
        "aan_low_effort_kp_end": round(aan_low.kp, 3),
        "safety_slew_clamped_tau_nm": round(safe_tau, 3),
        "safety_slew_flags": flags,
        "safety_watchdog_tau_nm": round(wd_tau, 3),
        "safety_watchdog_flags": wd_flags,
        "semg_assist_tau_nm": round(emg_tau, 3),
        "cbf_filtered_tau_nm": round(cbf_tau, 3),
        "cbf_intervened": cbf_active,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="AAN impedance and safety supervisor demo")
    parser.add_argument("--demo", action="store_true", help="Run AAN high/low effort demo and print JSON")
    args = parser.parse_args()
    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
