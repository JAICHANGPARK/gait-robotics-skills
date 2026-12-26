#!/usr/bin/env python3
"""Bowden cable Capstan friction and series soft-tissue compliance model.

Zero-dependency (Python 3 stdlib only). References:
  - Asbeck et al. (2013), IEEE ICORR, DOI: 10.1109/ICORR.2013.6650455
  - Asbeck et al. (2015), IJRR, DOI: 10.1177/0278364914562476
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Dict


def evaluate_bowden_transmission(
    target_output_tension_n: float,
    wrap_angle_deg: float,
    friction_mu: float = 0.16,
    k_cable_n_m: float = 100_000.0,
    k_tissue_n_m: float = 3_000.0,
    pretension_n: float = 10.0,
    lever_arm_m: float = 0.08,
) -> Dict[str, float]:
    """Compute Capstan efficiency, required input tension, effective stiffness, and stroke loss."""
    if wrap_angle_deg < 0.0 or friction_mu < 0.0:
        raise ValueError("wrap_angle_deg and friction_mu must be non-negative")
    if k_cable_n_m <= 0.0 or k_tissue_n_m <= 0.0:
        raise ValueError("Stiffness values must be positive")

    theta_rad = math.radians(wrap_angle_deg)
    efficiency = math.exp(-friction_mu * theta_rad)
    required_input_n = target_output_tension_n / max(efficiency, 1e-6)
    pretension_input_n = pretension_n / max(efficiency, 1e-6)

    # Series compliance: 1/k_eff = 1/k_cable + 1/k_tissue
    k_eff = 1.0 / (1.0 / k_cable_n_m + 1.0 / k_tissue_n_m)
    elastic_stroke_loss_m = target_output_tension_n / k_eff
    joint_torque_nm = target_output_tension_n * lever_arm_m

    return {
        "target_output_tension_n": round(target_output_tension_n, 2),
        "joint_torque_nm": round(joint_torque_nm, 2),
        "wrap_angle_deg": wrap_angle_deg,
        "friction_mu": friction_mu,
        "capstan_efficiency_pct": round(efficiency * 100.0, 2),
        "required_input_tension_n": round(required_input_n, 2),
        "pretension_input_n": round(pretension_input_n, 2),
        "effective_stiffness_n_m": round(k_eff, 1),
        "elastic_stroke_loss_cm": round(elastic_stroke_loss_m * 100.0, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Bowden cable Capstan & soft-tissue model")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        out = {
            "straight_route_30deg": evaluate_bowden_transmission(150.0, wrap_angle_deg=30.0),
            "moderate_route_90deg": evaluate_bowden_transmission(150.0, wrap_angle_deg=90.0),
            "tight_route_180deg": evaluate_bowden_transmission(150.0, wrap_angle_deg=180.0),
        }
        print(json.dumps(out, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
