#!/usr/bin/env python3
"""Pre/post clinical gait outcome analyzer (MCID, Symmetry Index, Patterson Ratio, MTC).

Zero-dependency (Python 3 stdlib only). Reference:
  - Perera et al. (2006), J. Am. Geriatr. Soc., DOI: 10.1111/j.1532-5415.2006.00701.x
"""

from __future__ import annotations

import argparse
import json
from typing import Dict, List


def robinson_si_pct(left_val: float, right_val: float) -> float:
    """Compute Robinson Symmetry Index (%) — 0% is perfectly symmetric."""
    denom = 0.5 * (abs(left_val) + abs(right_val))
    if denom < 1e-9:
        return 0.0
    return abs(left_val - right_val) / denom * 100.0


def patterson_swing_ratio(left_swing_s: float, right_swing_s: float) -> float:
    """Compute Patterson Swing-Time Ratio (>= 1.0; normal ~1.00–1.06)."""
    if left_swing_s <= 0.0 or right_swing_s <= 0.0:
        raise ValueError("Swing times must be positive")
    hi = max(left_swing_s, right_swing_s)
    lo = min(left_swing_s, right_swing_s)
    return hi / lo


def classify_perera_mcid(speed_gain_m_s: float) -> str:
    """Classify 10MWT gait speed change per Perera et al. (2006)."""
    if speed_gain_m_s >= 0.10:
        return "SUBSTANTIAL_MCID"
    if speed_gain_m_s >= 0.05:
        return "SMALL_MCID"
    return "BELOW_MCID"


def analyze_session_pair(
    pre_speed_m_s: float,
    post_speed_m_s: float,
    pre_swing_l_r_s: tuple[float, float],
    post_swing_l_r_s: tuple[float, float],
    pre_mtc_cm: List[float],
    post_mtc_cm: List[float],
    mtc_risk_thresh_cm: float = 1.5,
) -> Dict:
    """Compute pre/post gait rehabilitation metrics and clinical meaningfulness."""
    speed_gain = post_speed_m_s - pre_speed_m_s

    pre_si = robinson_si_pct(*pre_swing_l_r_s)
    post_si = robinson_si_pct(*post_swing_l_r_s)

    pre_pat = patterson_swing_ratio(*pre_swing_l_r_s)
    post_pat = patterson_swing_ratio(*post_swing_l_r_s)

    def mtc_stats(vals: List[float]) -> Dict[str, float]:
        if not vals:
            return {"mean_cm": 0.0, "risk_rate_pct": 0.0}
        risk_cnt = sum(1 for v in vals if v < mtc_risk_thresh_cm)
        return {
            "mean_cm": round(sum(vals) / len(vals), 3),
            "risk_rate_pct": round(risk_cnt / len(vals) * 100.0, 1),
        }

    return {
        "speed_10mwt": {
            "pre_m_s": round(pre_speed_m_s, 3),
            "post_m_s": round(post_speed_m_s, 3),
            "gain_m_s": round(speed_gain, 3),
            "mcid_class": classify_perera_mcid(speed_gain),
        },
        "robinson_si_pct": {
            "pre": round(pre_si, 2),
            "post": round(post_si, 2),
            "improved": post_si < pre_si,
        },
        "patterson_swing_ratio": {
            "pre": round(pre_pat, 3),
            "post": round(post_pat, 3),
            "improved": post_pat < pre_pat,
        },
        "mtc": {
            "pre": mtc_stats(pre_mtc_cm),
            "post": mtc_stats(post_mtc_cm),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Clinical gait outcome analyzer")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        res = analyze_session_pair(
            pre_speed_m_s=0.62,
            post_speed_m_s=0.75,
            pre_swing_l_r_s=(0.48, 0.36),
            post_swing_l_r_s=(0.44, 0.41),
            pre_mtc_cm=[0.9, 1.1, 1.3, 1.6, 1.0],
            post_mtc_cm=[1.7, 1.9, 1.8, 2.1, 1.6],
        )
        print(json.dumps(res, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
