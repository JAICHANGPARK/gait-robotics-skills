#!/usr/bin/env python3
"""Multi-market medical device regulatory pathway planner (MFDS / FDA / EU MDR).

Python 3 standard library only.
Engineering preparation & education aid — does not replace licensed RA review.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DISCLAIMER = (
    "Engineering preparation and educational aid only. Does NOT constitute legal or "
    "regulatory advice, does NOT certify any device, and does NOT replace licensed "
    "Regulatory Affairs (RA) specialists, accredited test labs (e.g., KTC/KTL/KTR, UL, "
    "TUV, SGS), IRB/ethics committees, or formal review by MFDS, US FDA, or EU Notified Bodies."
)

VALID_MARKETS = ("MFDS", "FDA", "EU_MDR")
VALID_USE_SETTINGS = ("hospital_rehab", "personal_home")
VALID_IMPAIRMENTS = ("complete_sci", "incomplete_qdd", "soft_exosuit")


def _normalize_markets(markets_arg: str) -> list[str]:
    raw = markets_arg.strip()
    if raw.lower() == "all":
        return list(VALID_MARKETS)
    out: list[str] = []
    for item in raw.split(","):
        tok = item.strip().upper().replace("-", "_")
        if tok == "EU":
            tok = "EU_MDR"
        if tok not in VALID_MARKETS:
            raise ValueError(f"Unsupported market '{item}'. Choose from MFDS, FDA, EU_MDR, or all.")
        if tok not in out:
            out.append(tok)
    return out


def plan_regulatory_pathway(
    markets: list[str] | str = "all",
    use_setting: str = "hospital_rehab",
    impairment: str = "complete_sci",
    has_ai_vision: bool = False,
    has_rl: bool = False,
    has_wireless: bool = False,
    non_medical_wellness: bool = False,
) -> dict[str, Any]:
    """Generate structured multi-jurisdiction regulatory classification and evidence matrix."""
    if use_setting not in VALID_USE_SETTINGS:
        raise ValueError(f"Invalid use_setting '{use_setting}'. Expected {VALID_USE_SETTINGS}.")
    if impairment not in VALID_IMPAIRMENTS:
        raise ValueError(f"Invalid impairment '{impairment}'. Expected {VALID_IMPAIRMENTS}.")

    market_list = _normalize_markets(markets) if isinstance(markets, str) else list(markets)
    if not market_list:
        raise ValueError("At least one target market is required.")
    for m in market_list:
        if m not in VALID_MARKETS:
            raise ValueError(f"Unsupported market '{m}'. Expected {VALID_MARKETS}.")

    is_high_risk = impairment == "complete_sci" or use_setting == "personal_home"
    is_home = use_setting == "personal_home"
    has_ai = has_ai_vision or has_rl
    sw_class = "Class C" if impairment == "complete_sci" else "Class B"
    emc_class = "CISPR 11 Group 1 Class B (Home Healthcare)" if is_home else "CISPR 11 Group 1 Class A (Clinical Facility)"

    if non_medical_wellness:
        personal_standards = [
            "ISO 13482:2014 (Safety requirements for personal care robots — restraint-type physical assistant robot)",
            "ASTM F48 Exoskeleton Standards (F3323 terminology, F3427 maintenance, F3517 performance, F3771 digital human modeling)",
            "ISO 13849-1:2023 (SRP/CS functional safety: PL c/Cat. 2 low-torque, PL d/Cat. 3 >= 40 Nm)",
            "ISO 13854 (Minimum gaps to avoid crushing of parts of the human body: < 4 mm or >= 25 mm)",
            "IEC 62133-2 + UN 38.3 (Lithium pack safety & transport) & UL 94 V-0 / IEC 60529 (IP54)",
            "IEC 62368-1 (Consumer/IT electrical & reinforced charger safety)",
            "EU Machinery Regulation (EU) 2023/1230 (applicable for EU non-medical wearable exoskeletons)",
            "KC / FCC / CE RED EMC & Wireless RF/SAR compliance" if has_wireless else "KC / FCC / CE EMC compliance (Class B)",
        ]
        return {
            "schema": "gait_robot_regulatory_pathway_v1",
            "disclaimer": DISCLAIMER,
            "pathway_type": "non_medical_personal_care_iso13482",
            "regulatory_boundary_warning": (
                "WARNING: Non-medical ISO 13482 / ASTM F48 routing applies ONLY with ZERO therapeutic, "
                "rehabilitation, or disease-compensation claims. Any medical claim (e.g., SCI/stroke/PD therapy, "
                "spasticity relief, clinical gait rehabilitation) immediately triggers MFDS / US FDA / EU MDR "
                "medical device law and IEC 80601-2-78 compliance."
            ),
            "device_profile": {
                "markets": market_list,
                "use_setting": use_setting,
                "impairment": "non_medical_wellness",
                "non_medical_wellness": True,
                "has_ai_vision": has_ai_vision,
                "has_rl": has_rl,
                "has_wireless": has_wireless,
                "recommended_emc_class": "CISPR 11/32 Class B (Consumer/Home)",
                "recommended_ip_rating": "IP54",
            },
            "applicable_standards": personal_standards,
            "jurisdictions": {
                m: {
                    "authority": {"MFDS": "Korea KATS/KC (Non-medical Personal Care Robot)", "FDA": "US CPSC / FCC (Non-medical Consumer Product)", "EU_MDR": "EU Machinery Regulation (EU) 2023/1230 (CE)"}[m],
                    "device_class": "Non-medical personal care / restraint-type physical assistant robot",
                    "pathway": "ISO 13482 + ASTM F48 conformity + regional EMC/RF/battery safety certification",
                }
                for m in market_list
            },
            "cross_market_shared_evidence": personal_standards,
        }

    shared_standards = [
        "IEC 60601-1 Ed 3.2 (2xMOPP, Type BF if conductive contact, Table 24 <= 41/43 C)",
        f"IEC 60601-1-2 Ed 4.1 ({emc_class}; ESD +/-8/15 kV; RF immunity)",
        "IEC 80601-2-78:2019+AMD1:2024 (Medical rehab robot essential performance & situation awareness)",
        "ISO 5363:2024 (Test methods for exoskeleton-type walking RACA robot: accuracy & 10^6 durability)",
        "ISO 13849-1:2023 (PL d / Cat. 3 dual-channel STO) & ISO 13854 (pinch/crush gap safety)",
        "IEC 62133-2 (Li-ion/LiFePO4 pack safety) + UN 38.3 (transport)",
        f"IEC 62304 ({sw_class} software lifecycle, SOUP risk list, traceability)",
        "ISO 14971:2019 (Risk Management File & exoskeleton hazard register)",
        "ISO 10993-1 / -5 / -10 / -23 (Intact-skin biocompatibility: cytotoxicity, sensitization, RhE irritation)",
        "IEC 62366-1 (Formative & summative usability / human factors)",
        "UL 94 V-0 (Enclosure flame retardancy) & IEC 60529 (IP42 clinic / IP54 home-outdoor)",
    ]
    if has_ai or has_wireless:
        shared_standards.append("IEC 81001-5-1 (Secure Product Development Framework / cybersecurity lifecycle)")
    if has_ai:
        shared_standards.append("AI/ML locked-weights governance (SHA-256 checksums, OOD stress tests, optional PCCP)")

    jurisdictions: dict[str, Any] = {}

    if "MFDS" in market_list:
        if impairment == "complete_sci":
            mfds_cat = "로봇보조정형용운동장치 (3등급) / 고위험 의료용 착용형 로봇 (3등급)"
            mfds_class = "Class 3 (3등급)"
            mfds_clinical = "required"
            mfds_clinical_note = "식약처 임상시험계획 승인(IND) 후 FAC/10MWT/6MWT 및 낙상·골절·피부 AE 입증 필수"
        elif impairment == "incomplete_qdd":
            mfds_cat = "의료용 착용형 로봇 (2~3등급, 위해도별)"
            mfds_class = "Class 2 or Class 3 (2~3등급)"
            mfds_clinical = "required" if is_home else "conditional"
            mfds_clinical_note = "동등 기허가 제품 부재 또는 가정용/신규 적응증 시 IND 임상시험 요구"
        else:
            mfds_cat = "전동식 기능회복용 기구 / 경량 의료용 착용형 로봇 (2등급)"
            mfds_class = "Class 2 (2등급)"
            mfds_clinical = "conditional"
            mfds_clinical_note = "기허가 동등품 존재 시 기술문서·비임상 중심으로 심사 가능 (비의료 웰니스는 ISO 13482)"

        mfds_docs = [
            "STED 기술문서 (구조·원리, 원재료, 전기·기계 사양, 시험규격, 사용방법/금기사항)",
            "KGMP 적합인정서 (ISO 13485 + ISO 14971 기반 품질시스템)",
            "공인시험기관 성적서 (KTC/KTL/KTR: IEC 60601-1, 60601-1-2, 의료로봇 안전, IEC 62133-2)",
            "생물학적 안전성 평가 자료 (ISO 10993-1/-5/-10/-23)",
            f"소프트웨어 검증 문서 (IEC 62304 {sw_class} + 사이버보안 자료)",
            "한글 사용설명서(IFU) 및 DEXA/경직(MAS)/신체치수 적용 기준",
        ]
        if mfds_clinical == "required":
            mfds_docs.append("식약처 IND 임상시험계획 승인서 및 임상시험결과보고서(CSR)")
        if has_ai:
            mfds_docs.append("AI/ML 모델 검증 자료 (동결 가중치 해시, 학습/평가 데이터셋 구성 및 예외상황 방어)")

        jurisdictions["MFDS"] = {
            "authority": "Korea MFDS (식품의약품안전처)",
            "category": mfds_cat,
            "device_class": mfds_class,
            "pathway": "STED 기술문서 심사 + KGMP + 공인시험성적서 + 제조허가",
            "qms": "KGMP (ISO 13485:2016 + ISO 14971:2019)",
            "clinical_trial_trigger": mfds_clinical,
            "clinical_note": mfds_clinical_note,
            "key_guidance": "재활로봇 허가·심사 가이드라인(민원인안내서)",
            "deliverables": mfds_docs,
        }

    if "FDA" in market_list:
        fda_special_controls = [
            "SC1: ISO 10993 biocompatibility (intact-skin cuffs, straps, pads, adhesives)",
            f"SC2: Electrical/thermal/battery/EMC/wireless ({emc_class}, IEC 60601-1 <= 41/43 C, IEC 80601-2-78, IEC 62133-2)",
            f"SC3: Software V&V and hazard analysis (IEC 62304 {sw_class}, ISO 14971 RMF)",
            "SC4: Non-clinical performance (10^6 cyclic fatigue, manual override/egress, IP rating, UL 94 V-0)",
            "SC5: Clinical testing for intended population & supervision level (clinic vs personal home)",
        ]
        fda_docs = [
            "510(k) Premarket Notification (eSTAR format, predicate comparison: ReWalk/Ekso/Indego/Atalante/Trexo)",
            "21 CFR 820 / QMSR Design History File (DHF) aligned with ISO 13485",
            "Accredited lab test reports (IEC 60601-1, 60601-1-2, 80601-2-78, 62133-2, UL 94 V-0, IP)",
            "Biocompatibility Biological Evaluation Report (ISO 10993-1/-5/-10/-23)",
            f"IEC 62304 {sw_class} Software Documentation Package (SRS/SDS/Traceability/SOUP)",
            "Summative Human Factors / Usability Engineering Report (IEC 62366-1, n >= 15 per user group)",
            "Cybersecurity Submission Package (FDORA Section 524B: SBOM, SPDF, IEC 81001-5-1, STRIDE, pen-test)",
            "Prescription Labeling / IFU (DEXA BMD exclusion, MAS spasticity, supervision, UDI)",
        ]
        if has_ai:
            fda_docs.append("AI/ML Validation Summary + optional Predetermined Change Control Plan (PCCP)")
        if has_wireless:
            fda_docs.append("FCC / Wireless Coexistence & RF Proximity Immunity Test Report")

        fda_clinical = "required" if (is_home or impairment == "complete_sci") else "conditional"
        jurisdictions["FDA"] = {
            "authority": "US FDA (CDRH — Physical Medicine / Neurology Panel)",
            "regulation": "21 CFR 890.3480 (Powered Lower Extremity Exoskeleton, Rx)",
            "product_code": "PHL",
            "device_class": "Class II (non-cGMP-exempt)",
            "pathway": "510(k) Substantial Equivalence (De Novo precedent DEN130034; De Novo if novel claim/no predicate)",
            "qms": "21 CFR Part 820 / QMSR (ISO 13485:2016 aligned)",
            "special_controls": fda_special_controls,
            "clinical_trial_trigger": fda_clinical,
            "clinical_note": (
                "IDE (21 CFR 812) clinical study expected for complete-SCI, personal-home, or novel autonomous claims."
                if fda_clinical == "required"
                else "May leverage predicate data + focused bench/usability if strictly matching cleared 510(k) indications."
            ),
            "cyber_device_524b": True,
            "ai_pccp_applicable": has_ai,
            "deliverables": fda_docs,
        }

    if "EU_MDR" in market_list:
        if impairment == "complete_sci" or is_home:
            eu_class = "Class IIb"
            eu_rule = "Annex VIII Rule 9 (potentially hazardous therapeutic energy / fall & fracture risk) + Rule 11 (software); Implementing Rule 3.5 strictest wins"
            eu_clinical = "required"
        elif has_ai and impairment == "incomplete_qdd":
            eu_class = "Class IIa or IIb (confirm with Notified Body under Rule 9 / Rule 11)"
            eu_rule = "Annex VIII Rule 9 (active therapeutic) + Rule 11 (AI/ML decision/control software)"
            eu_clinical = "conditional"
        else:
            eu_class = "Class IIa"
            eu_rule = "Annex VIII Rule 9 (active therapeutic energy exchange) + Rule 11 (software)"
            eu_clinical = "conditional"

        eu_docs = [
            "Annex II & III Technical Documentation + GSPR Checklist (Annex I)",
            "EU Machinery Regulation Art 1(6) EHSR Integration Matrix (pinch, crush, E-Stop, fatigue)",
            "ISO 13485:2016 Certificate + PRRC Appointment + Notified Body Conformity Assessment",
            "Harmonized EN 60601-1 / EN 60601-1-2 / EN 80601-2-78 / EN 62304 / EN ISO 14971 Reports",
            "Biological Evaluation Report (EN ISO 10993-1/-5/-10/-23)",
            "Clinical Evaluation Plan & Report (CEP / CER per Annex XIV)",
            "PMS Plan, PMCF Plan, and PSUR (annual for Class IIb)",
            "EUDAMED Registration, Basic UDI-DI, and Multilingual IFU",
        ]
        if eu_clinical == "required":
            eu_docs.append("ISO 14155 Clinical Investigation Plan & Report")
        if has_ai or has_wireless:
            eu_docs.append("MDCG 2019-16 Cybersecurity Evidence & SBOM (aligned with IEC 81001-5-1)")

        jurisdictions["EU_MDR"] = {
            "authority": "EU MDR 2017/745 (Notified Body CE Marking)",
            "regulation": "Regulation (EU) 2017/745 + EU Machinery Regulation Art 1(6)",
            "classification_rule": eu_rule,
            "device_class": eu_class,
            "pathway": "Notified Body Conformity Assessment (Annex IX QMS + Technical File Review)",
            "qms": "ISO 13485:2016 + PRRC",
            "clinical_trial_trigger": eu_clinical,
            "clinical_note": (
                "ISO 14155 clinical investigation generally expected for Class IIb complete-SCI / home exoskeletons."
                if eu_clinical == "required"
                else "Equivalence argument possible only with full technical/clinical/biological access to predicate data."
            ),
            "deliverables": eu_docs,
        }

    return {
        "schema": "gait_robot_regulatory_pathway_v1",
        "disclaimer": DISCLAIMER,
        "device_profile": {
            "markets": market_list,
            "use_setting": use_setting,
            "impairment": impairment,
            "high_risk_tier": is_high_risk,
            "has_ai_vision": has_ai_vision,
            "has_rl": has_rl,
            "has_wireless": has_wireless,
            "recommended_sw_safety_class": sw_class,
            "recommended_emc_class": emc_class,
            "recommended_ip_rating": "IP54" if is_home else "IP42",
        },
        "jurisdictions": jurisdictions,
        "cross_market_shared_evidence": shared_standards,
        "cost_saving_sequencing": [
            "1. Design once to strictest envelope: IEC 80601-2-78 AMD1:2024 + <= 41 C skin temp + IEC 62304 Class C + ISO 10993-5/-10/-23.",
            "2. Request IECEE CB Scheme accredited lab reports (60601-1, 60601-1-2, 62133-2) to reuse across MFDS, FDA, and EU MDR.",
            "3. Harmonize clinical endpoints (10MWT, 6MWT, FAC, TUG, WISCI II, falls, skin AEs) under ISO 14155 GCP for multi-region reuse.",
        ],
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Plan MFDS / FDA / EU MDR regulatory pathways for gait robots.")
    p.add_argument("--markets", default="all", help="MFDS, FDA, EU_MDR, comma-separated, or 'all'")
    p.add_argument("--use-setting", choices=VALID_USE_SETTINGS, default="hospital_rehab")
    p.add_argument("--impairment", choices=VALID_IMPAIRMENTS, default="complete_sci")
    p.add_argument("--has-ai-vision", action="store_true", help="Robot uses onboard RGB-D/stereo/ToF vision")
    p.add_argument("--has-rl", action="store_true", help="Robot uses neural RL policy (frozen/locked)")
    p.add_argument("--has-wireless", action="store_true", help="Robot includes BLE/Wi-Fi/LTE/OTA")
    p.add_argument("--non-medical-wellness", action="store_true", help="Route non-medical daily assist robot to ISO 13482 + ASTM F48")
    p.add_argument("--demo", action="store_true", help="Run built-in complete_sci + soft_exosuit comparison")
    p.add_argument("--out", default="", help="Optional output JSON path")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if args.demo:
        result = {
            "complete_sci_home_ai": plan_regulatory_pathway(
                markets="all",
                use_setting="personal_home",
                impairment="complete_sci",
                has_ai_vision=True,
                has_rl=True,
                has_wireless=True,
            ),
            "soft_exosuit_clinic": plan_regulatory_pathway(
                markets="all",
                use_setting="hospital_rehab",
                impairment="soft_exosuit",
                has_ai_vision=False,
                has_rl=False,
                has_wireless=True,
            ),
        }
    else:
        result = plan_regulatory_pathway(
            markets=args.markets,
            use_setting=args.use_setting,
            impairment=args.impairment,
            has_ai_vision=args.has_ai_vision,
            has_rl=args.has_rl,
            has_wireless=args.has_wireless,
            non_medical_wellness=args.non_medical_wellness,
        )

    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote regulatory pathway plan to {out_path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
