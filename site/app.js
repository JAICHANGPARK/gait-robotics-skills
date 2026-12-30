(function () {
  "use strict";

  const I18N_BUNDLE = window.__GAIT_I18N__ || { LANGUAGES: [{ code: "en", name: "English", dir: "ltr" }], TRANSLATIONS: { en: {} } };
  const LANGUAGES = I18N_BUNDLE.LANGUAGES;
  const TRANSLATIONS = I18N_BUNDLE.TRANSLATIONS;
  const LANG_META = new Map(LANGUAGES.map((item) => [item.code, item]));

  const URL_PARAMS = new URLSearchParams(window.location.search);
  const QA_SCREENSHOT = URL_PARAMS.get("screenshot") === "1";
  const QA_PIN_P = URL_PARAMS.has("p") ? clamp(parseFloat(URL_PARAMS.get("p")) || 0, 0, 1) : null;
  const REDUCED_MOTION_QUERY = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)");
  const COARSE_POINTER_QUERY = window.matchMedia && window.matchMedia("(pointer: coarse)");
  const FORCE_REDUCED_MOTION = URL_PARAMS.get("reducedMotion") === "1";

  function isReducedMotion() {
    return FORCE_REDUCED_MOTION || Boolean(REDUCED_MOTION_QUERY && REDUCED_MOTION_QUERY.matches);
  }

  function clamp(v, lo, hi) {
    return Math.min(hi, Math.max(lo, v));
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function smoothstep(t) {
    const x = clamp(t, 0, 1);
    return x * x * (3 - 2 * x);
  }

  function resolveInitialLang() {
    try {
      const urlLang = URL_PARAMS.get("lang");
      if (urlLang && LANG_META.has(urlLang)) return urlLang;
    } catch (_e) {}
    try {
      const saved = localStorage.getItem("gait_pages_lang");
      if (saved && LANG_META.has(saved)) return saved;
    } catch (_e) {}
    const candidates = Array.isArray(navigator.languages) && navigator.languages.length
      ? navigator.languages
      : [navigator.language || "en"];
    for (const raw of candidates) {
      const tag = String(raw || "").trim();
      const low = tag.toLowerCase();
      if (LANG_META.has(tag)) return tag;
      for (const code of LANG_META.keys()) {
        if (code.toLowerCase() === low) return code;
      }
      if (low.startsWith("zh-tw") || low.startsWith("zh-hk") || low.startsWith("zh-mo") || low.startsWith("zh-hant")) {
        return "zh-TW";
      }
      if (low.startsWith("zh")) return "zh-CN";
      const prefix = low.split("-")[0];
      if (LANG_META.has(prefix)) return prefix;
    }
    return "en";
  }

  function t(key, vars) {
    const dict = TRANSLATIONS[state.lang] || TRANSLATIONS.en || {};
    const fallback = TRANSLATIONS.en || {};
    let str = dict[key] || fallback[key] || key;
    if (vars) {
      Object.keys(vars).forEach((k) => {
        str = str.replace(new RegExp(`\\{${k}\\}`, "g"), String(vars[k]));
      });
    }
    return str;
  }

  const REPO_BASE = "https://github.com/JAICHANGPARK/gait-robotics-skills/blob/main/";

  const HERO_STAGES = {
    clinical: { kind: "img", src: "./assets/demo_wearable_clinical_rehab.gif", capKey: "stage.cap.clinical" },
    titanstride: { kind: "img", src: "./assets/demo_titanstride_h48_heavy_gait.gif", capKey: "stage.cap.titanstride" },
    hmi3mode: { kind: "img", src: "./assets/demo_hmi_3mode_operator_control.gif", capKey: "stage.cap.hmi3mode" },
    c99hil: { kind: "img", src: "./assets/demo_mujoco_c99_real_hil_closed_loop.gif", capKey: "stage.cap.c99hil" },
    video60: {
      kind: "video",
      src: "./assets/videos/gait-robotics-skills-x-highlight-60s.mp4",
      poster: "./assets/system_master_blueprint.png",
      vtt: "./assets/videos/gait-robotics-skills-x-highlight-60s.vtt",
      capKey: "stage.cap.video60"
    },
    videoFull: {
      kind: "video",
      src: "./assets/videos/gait-robotics-skills-showcase.mp4",
      poster: "./assets/exo_all_boards_3d_gallery.png",
      vtt: "./assets/videos/gait-robotics-skills-showcase.vtt",
      capKey: "stage.cap.videoFull"
    },
    myosuite: { kind: "img", src: "./assets/demo_myosuite_80muscle_cosim.gif", capKey: "stage.cap.myosuite" },
    lightweight: { kind: "img", src: "./assets/demo_lightweight_daily_hip_robot.gif", capKey: "stage.cap.lightweight" },
    actuator: { kind: "img", src: "./assets/demo_motor_actuator_driver.gif", capKey: "stage.cap.actuator" }
  };

  const ROBOTS = {
    exo: {
      i18nKey: "exo",
      specKeys: ["spec.actuation", "spec.power", "spec.electronics", "spec.vv"],
      specs: {
        en: ["12-DOF hollow-shaft QDD", "48 V 15S4P LiFePO4", "17 PCBs, 15x IMU", "21/21 stages, 16/16 VV40"],
        ko: ["12-DOF 중공축 QDD", "48 V 15S4P LiFePO4", "17 PCB, 15x IMU", "21/21 단계, 16/16 VV40"]
      },
      views: {
        studio: "./assets/exo12dof_studio_cycles_showcase.png",
        cutaway: "./assets/illustrate_exo12dof_qdd_cutaway.png",
        pcb: "./assets/exo_pelvic_hub_8l_kelvin_studio-hero.png",
        cable: "./assets/EXO_Robot_3D_Voltage_Current_Cable_Map.png",
        power: "./assets/exo12dof_system_power_tree_voltage_flow.png",
        drawing: "./assets/exo12dof_iso_sheet1_pelvis.png",
        print3d: "./assets/EXO_AllParts_3DP_BuildPlates.png",
        assembly: "./assets/exo12dof_modular_assembly_diagrams.png",
        lego: "./assets/EXO12DOF_LEGO_Manual_Preview.png",
        hmi: "./assets/exo_hmi_remote_buttons_sheet.png"
      },
      demos: [
        { href: "./demos/gait_simulator.html", key: "robot.demo.sim" },
        { href: "./demos/exo12dof_qdd_cutaway.html", key: "robot.demo.exoCutaway" }
      ]
    },
    gaitlite: {
      i18nKey: "gaitlite",
      specKeys: ["spec.mass", "spec.power", "spec.acoustic", "spec.vv"],
      specs: {
        en: ["2.44 kg total", "21.6 V 6S smart BMS", "Under 50 dBA", "23/23 stages, 16/16 VV40"],
        ko: ["총 2.44 kg", "21.6 V 6S 스마트 BMS", "50 dBA 이하", "23/23 단계, 16/16 VV40"]
      },
      views: {
        studio: "./assets/gaitlite_w1_studio_cycles_showcase.png",
        cutaway: "./assets/illustrate_gaitlite_w1_cutaway.png",
        pcb: "./assets/gaitlite_pcb_kelvin_studio-hero.png",
        cable: "./assets/GW1_Robot_3D_Voltage_Current_Cable_Map.png",
        power: "./assets/gaitlite_system_power_tree_voltage_flow.png",
        drawing: "./assets/gaitlite_iso_sheet1_ga.png",
        print3d: "./assets/GW1_AllParts_3DP_BuildPlates.png",
        assembly: "./assets/gaitlite_modular_assembly_diagrams.png",
        lego: "./assets/GaitLite_W1_LEGO_Manual_Preview.png",
        hmi: "./assets/gw1_hmi_remote_buttons_sheet.png"
      },
      demos: [
        { href: "./demos/gaitlite_w1_cutaway.html", key: "robot.demo.gw1Cutaway" },
        { href: "./demos/gait_simulator.html", key: "robot.demo.sim" }
      ]
    },
    titanstride: {
      i18nKey: "titan",
      specKeys: ["spec.payload", "spec.power", "spec.regen", "spec.vv"],
      specs: {
        en: ["150 kg load / 280 Nm pk", "48 V 15S4P 1,152 Wh", "Dual 2.2 ohm chopper", "3/3 PCBs, 16/16 VV40"],
        ko: ["150 kg 하중 / 280 Nm pk", "48 V 15S4P 1,152 Wh", "듀얼 2.2 ohm 초퍼", "3/3 PCB, 16/16 VV40"]
      },
      views: {
        studio: "./assets/titanstride_h48_cad_overview.png",
        cutaway: "./assets/titanstride_h48_qdd_closeup_cycles.png",
        pcb: "./assets/TitanStride_H48_PCB_3D_Artwork_Sheet.png",
        cable: "./assets/titanstride_h48_orthotic_closeup.png",
        power: "./assets/TitanStride_H48_Power_Tree.png",
        drawing: "./assets/titanstride_h48_iso_sheet1_ga.png",
        print3d: "./assets/titanstride_h48_regen_bus_trace.png",
        assembly: "./assets/titanstride_h48_cad_overview.png",
        lego: "./assets/titanstride_h48_orthotic_closeup.png",
        hmi: "./assets/TitanStride_H48_PCB_3D_Artwork_Sheet.png"
      },
      demos: [
        { href: "./demos/gait_simulator.html", key: "robot.demo.sim" }
      ]
    }
  };

  const SIM_SCENARIOS = [
    {
      id: "disorders",
      label: { en: "Before vs after", ko: "착용 전후 비교" },
      src: "./assets/demo_disorder_before_after_exo.gif",
      title: { en: "Four-disorder before and after recovery", ko: "4대 보행 장애 착용 전후 회복 비교" },
      desc: {
        en: "Compares bare patient motion against assisted walking across complete SCI, stroke hemiparesis, Parkinson's FOG, and geriatric sarcopenia at 155, 175, and 195 cm heights.",
        ko: "완전마비(SCI), 뇌졸중 편마비, 파킨슨 동결보행(FOG), 노인 근감소증 환자를 155, 175, 195 cm 신장별로 착용 전후 비교 검증했습니다."
      },
      metrics: {
        en: "SCI step: collapse to 39.1 cm | FOG freeze: 1.5 s to 0 ms | 3/3 heights PASS",
        ko: "SCI 보폭: 붕괴에서 39.1 cm | FOG 동결: 1.5 s에서 0 ms | 3/3 신장 통과"
      }
    },
    {
      id: "titan_heavy",
      label: { en: "TitanStride 185 kg", ko: "TitanStride 185 kg" },
      src: "./assets/demo_titanstride_h48_heavy_gait.gif",
      title: { en: "TitanStride-H48 heavy-class 185.6 kg gait", ko: "TitanStride-H48 고하중 185.6 kg 보행" },
      desc: {
        en: "Pure ground-reaction-force MuJoCo simulation contrasting unassisted collapse against 280 Nm heavy-class 48 V walking assistance with dual-chopper regen clamping.",
        ko: "185.6 kg 총하중 순수 GRF MuJoCo 시뮬레이션으로 미착용 붕괴와 280 Nm 48 V 고하중 보행 보조 및 회생 제동 보호를 검증했습니다."
      },
      metrics: {
        en: "Unassisted: 0.309 m collapse | Assisted: 0.874 m upright | Regen: 355.4 V to 56.4 V",
        ko: "미착용: 0.309 m 붕괴 | 보조: 0.874 m 직립 | 회생 전압: 355.4 V -> 56.4 V"
      }
    },
    {
      id: "c99hil",
      label: { en: "MuJoCo x C99 HIL", ko: "MuJoCo x C99 HIL" },
      src: "./assets/demo_mujoco_c99_real_hil_closed_loop.gif",
      title: { en: "Closed-loop MuJoCo 4.2.0 x C99 firmware HIL", ko: "실제 MuJoCo 4.2.0 x ISO C99 펌웨어 HIL 폐루프" },
      desc: {
        en: "Drives the full physics plant directly from the compiled zero-heap C99 firmware library, validating real-time torque limits, phase stability, and zero-error parity.",
        ko: "컴파일된 Zero-Heap C99 펌웨어 라이브러리가 MuJoCo 4.2.0 물리 모델을 직접 폐루프 구동해 실시간 토크 한계와 위상 안정성을 검증했습니다."
      },
      metrics: {
        en: "Zero-heap C99 | 6/6 HIL checks PASS | Real-time closed loop",
        ko: "Zero-Heap C99 | 6/6 HIL 통과 | 실시간 폐루프 검증"
      }
    },
    {
      id: "hmi3mode",
      label: { en: "3-mode HMI", ko: "3모드 HMI 제어" },
      src: "./assets/demo_hmi_3mode_operator_control.gif",
      title: { en: "500 Hz 3-mode operator control switching", ko: "500 Hz 3모드 운용자 제어 전환" },
      desc: {
        en: "Tests live command handoff across the rear therapist F_PANEL, handheld BLE remote, and patient CrutchUI-2L handles with strict safety priority arbitration.",
        ko: "후면 치료사 패널(F_PANEL), BLE 휴대 리모컨, 환자 목발(CrutchUI-2L) 간 우선순위 중재 및 실시간 제어 전환을 검증했습니다."
      },
      metrics: {
        en: "500 Hz MuJoCo | HW E-Stop > PT > Crutch > BLE | 0 dropouts",
        ko: "500 Hz MuJoCo | E-Stop > 치료사 > 목발 > BLE | 오류 0건"
      }
    },
    {
      id: "gw1ba",
      label: { en: "GaitLite-W1 B/A", ko: "GaitLite-W1 전후" },
      src: "./assets/demo_gaitlite_w1_mujoco_before_after.gif",
      title: { en: "GaitLite-W1 unassisted vs hip-assist walking", ko: "GaitLite-W1 미착용 vs 고관절 보조 보행" },
      desc: {
        en: "Side-by-side MuJoCo comparison highlighting hip flexion assist and cadence regularity for the 2.44 kg daily walking wearable.",
        ko: "2.44 kg 일상 보행보조 로봇의 고관절 굴곡 보조와 케이던스 안정화 효과를 미착용 보행과 나란히 비교했습니다."
      },
      metrics: {
        en: "2.44 kg wearable | Bilateral hip QDD | Real-time MuJoCo",
        ko: "2.44 kg 웨어러블 | 양측 고관절 QDD | 실시간 MuJoCo"
      }
    },
    {
      id: "incsci",
      label: { en: "SCI & CP crouch", ko: "불완전SCI·CP" },
      src: "./assets/demo_incomplete_sci_and_cp_crouch_before_after.gif",
      title: { en: "Incomplete SCI and CP crouch before/after", ko: "불완전마비 SCI 및 뇌성마비 웅크림 보행 전후" },
      desc: {
        en: "Demonstrates Assist-as-Needed knee extension and hip clearance recovery for incomplete paralysis and pediatric crouch gait.",
        ko: "불완전마비 및 뇌성마비(CP) 웅크림 보행에서 무릎 신전 보조와 최소 발 들림 회복을 비교했습니다."
      },
      metrics: {
        en: "AAN impedance | Knee extension recovery | Real-time MuJoCo",
        ko: "AAN 임피던스 | 무릎 신전 회복 | 실시간 MuJoCo"
      }
    },
    {
      id: "myo_stroke",
      label: { en: "80M Stroke", ko: "80근육 뇌졸중" },
      src: "./assets/demo_myosuite_80m_stroke_hemiplegia.gif",
      title: { en: "MyoSuite 80-muscle stroke hemiplegia twin", ko: "MyoSuite 80-근육 뇌졸중 편마비 트윈" },
      desc: {
        en: "Anatomical 80-muscle MyoLegs co-simulation comparing hemiparetic gait asymmetry before and after bilateral exoskeleton assistance.",
        ko: "80개 해부학 근육 MyoLegs 트윈으로 뇌졸중 편마비 보행 비대칭 개선 효과를 검증했습니다."
      },
      metrics: {
        en: "80 muscles | Real CAD Rev 6.1 mount | Asymmetry reduction",
        ko: "80-근육 모델 | Rev 6.1 CAD 장착 | 비대칭 개선"
      }
    },
    {
      id: "myo_cp",
      label: { en: "80M CP crouch", ko: "80근육 CP웅크림" },
      src: "./assets/demo_myosuite_80m_cp_crouch.gif",
      title: { en: "MyoSuite 80-muscle CP crouch twin", ko: "MyoSuite 80-근육 CP 웅크림 보행 트윈" },
      desc: {
        en: "Evaluates extensor demand and joint alignment inside an 80-muscle musculoskeletal model for crouch gait assistance.",
        ko: "웅크림 보행 보조 시 신전근 부하와 관절 정렬 개선을 80-근육 근골격 모델로 검증했습니다."
      },
      metrics: {
        en: "80 muscles | Crouch knee unloading | MyoLegs co-sim",
        ko: "80-근육 모델 | 웅크림 무릎 감하 | MyoLegs 연동"
      }
    },
    {
      id: "myo_fog",
      label: { en: "80M Parkinson FOG", ko: "80근육 파킨슨FOG" },
      src: "./assets/demo_myosuite_80m_parkinsons_fog.gif",
      title: { en: "MyoSuite 80-muscle Parkinson's FOG cueing", ko: "MyoSuite 80-근육 파킨슨 FOG 큐잉 트윈" },
      desc: {
        en: "Simulates rhythmic hip-flexion cueing against freezing-of-gait hesitations across the full 80-muscle biomechanical plant.",
        ko: "80개 근육 모델에서 파킨슨 동결보행(FOG)을 리드미컬 고관절 큐잉으로 해소하는 과정을 검증했습니다."
      },
      metrics: {
        en: "80 muscles | Freeze cueing | Cadence recovery",
        ko: "80-근육 모델 | 동결 큐잉 | 케이던스 회복"
      }
    },
    {
      id: "myo_sarco",
      label: { en: "80M Foot-drop", ko: "80근육 족하수" },
      src: "./assets/demo_myosuite_80m_sarcopenia_footdrop.gif",
      title: { en: "MyoSuite 80-muscle sarcopenia and foot-drop", ko: "MyoSuite 80-근육 근감소증·족하수 트윈" },
      desc: {
        en: "Tracks ankle dorsiflexion assist and swing-phase toe clearance on the clothed 80-muscle digital twin.",
        ko: "근감소증 및 족하수 환자의 발목 배측굴곡 보조와 발끝 들림(MTC)을 80-근육 트윈으로 확인했습니다."
      },
      metrics: {
        en: "80 muscles | Ankle DF assist | MTC trip reduction",
        ko: "80-근육 모델 | 배측굴곡 보조 | 걸림 위험 저감"
      }
    },
    {
      id: "fullload",
      label: { en: "135 kg telemetry", ko: "135 kg 텔레메트리" },
      src: "./assets/demo_full_load_135kg_motor_telemetry.gif",
      title: { en: "Full-load 135.3 kg FOC motor telemetry", ko: "135.3 kg 풀로드 FOC 모터 텔레메트리" },
      desc: {
        en: "Live 4-channel oscilloscope tracking joint angle error, torque, dq current, and 48 V bus ripple for a 100 kg patient inside the 35.3 kg clinical robot.",
        ko: "100 kg 환자와 35.3 kg 임상 로봇의 합산 하중에서 관절 오차, 토크, dq 전류, 48 V 버스 리플을 실시간 검증했습니다."
      },
      metrics: {
        en: "RMS error: 2.87 deg | SVPWM: 64.0% | Mean power: 521 W (1.88 h)",
        ko: "RMS 오차: 2.87 deg | SVPWM: 64.0% | 평균 전력: 521 W (1.88 h)"
      }
    },
    {
      id: "coronal",
      label: { en: "Lateral sway", ko: "측방 흔들림" },
      src: "./assets/demo_coronal_sway_stress_test.gif",
      title: { en: "Coronal sway and lateral perturbation test", ko: "측방 흔들림 및 외란 스트레스 테스트" },
      desc: {
        en: "Three-act walk combining hemiplegic lean, alternating lateral waves, and a 180 N shove with reactive hip-roll torque, Capture-Point foot widening, and crutch bracing.",
        ko: "편마비 기울임, 교차 측방 파형, 180 N 밀침 외란을 캡처 포인트 발 보폭 확대 및 목발 지지로 방어하는 3단계 테스트입니다."
      },
      metrics: {
        en: "Max roll: 12.0 deg | Crutch bracing pass: up to 260 N | 0 falls",
        ko: "최대 롤: 12.0 deg | 목발 지지 통과: 최대 260 N | 낙상 0회"
      }
    },
    {
      id: "treadmill",
      label: { en: "Treadmill BWS", ko: "트레드밀 BWS" },
      src: "./assets/demo_treadmill_bws_rehab.gif",
      title: { en: "Rehab treadmill with overhead BWS gantry", ko: "재활 트레드밀 및 천장 BWS 체중 지지" },
      desc: {
        en: "Zero-slip belt cleats paired with forged ISO 10535 D-rings and rear therapist grab handles verified across 0%, 20%, and 30% body-weight unloading.",
        ko: "ISO 10535 D-링과 치료사 손잡이를 연동해 0%, 20%, 30% 체중 지지 조건에서 무슬립 보행 안정성을 검증했습니다."
      },
      metrics: {
        en: "20% BWS: 201 N offload | GRF: 802 N | 46 to 50 spm | 0 arrests",
        ko: "20% BWS: 201 N 감하 | GRF: 802 N | 46~50 spm | 정지 0회"
      }
    },
    {
      id: "phri",
      label: { en: "Soft-tissue pHRI", ko: "연조직 pHRI" },
      src: "./assets/demo_anatomical_musculoskeletal_phri.gif",
      title: { en: "18-muscle anatomy and soft-tissue cuff pHRI", ko: "18-근육 해부학 및 연조직 커프 pHRI" },
      desc: {
        en: "Hill-type musculoskeletal simulation comparing rigid single-axis knee hinges against the Rev 6.1 polycentric ICR slider to prevent skin shear and ulceration.",
        ko: "강체 단축 무릎과 Rev 6.1 다중심 ICR 슬라이더를 비교해 피부 전단력과 욕창 위험 압력 저감 효과를 입증했습니다."
      },
      metrics: {
        en: "Peak cuff pressure: 38.3 to 24.5 kPa (-36%) | Transmission: +3.9%",
        ko: "최대 커프 압력: 38.3에서 24.5 kPa (-36%) | 전달 효율: +3.9%"
      }
    },
    {
      id: "field",
      label: { en: "Field compensations", ko: "임상 보상 보행" },
      src: "./assets/demo_clinical_field_compensations.gif",
      title: { en: "Clinical field compensations and pelvic gait", ko: "임상 보상 보행 및 골반 추진 시뮬레이션" },
      desc: {
        en: "Demonstrates complete-SCI therapist spotting with BWS, foot-drag circumduction suppression, and Trendelenburg waist/pelvic gait stabilization.",
        ko: "완전마비 치료사 보조 및 BWS, 발 끌림 외전 보행 억제, 트렌델렌버그 골반 보행 안정화를 통합 검증했습니다."
      },
      metrics: {
        en: "Drag: 76% to 12% | Roll: 11.7 to 6.6 deg | Step: 8.0 to 37.0 cm",
        ko: "발 끌림: 76%에서 12% | 롤: 11.7에서 6.6 deg | 보폭: 8.0에서 37.0 cm"
      }
    },
    {
      id: "vision",
      label: { en: "RGB-D stairs", ko: "RGB-D 계단" },
      src: "./assets/demo_vision_rgbd_stairs.gif",
      title: { en: "Onboard RGB-D stair and slope perception", ko: "온보드 RGB-D 계단 및 경사 인식" },
      desc: {
        en: "Downward privacy-tilted depth camera detecting stairs, risers, and slopes with IMU and FSR fallback during optical dropout.",
        ko: "하향 프라이버시 틸트 깊이 카메라로 계단과 경사를 선행 인식하고 드롭아웃 시 IMU/FSR 폴백으로 전환합니다."
      },
      metrics: {
        en: "Downward tilt: -35 deg | C1 terrain blend | Zero-cloud privacy",
        ko: "하향 틸트: -35 deg | C1 지형 블렌딩 | 온디바이스 프라이버시"
      }
    },
    {
      id: "parallel",
      label: { en: "Parallel bars", ko: "평행봉 보행" },
      src: "./assets/demo_mujoco_3d_sim.gif",
      title: { en: "Unobstructed parallel-bars ZMP gait", ko: "평행봉 3D ZMP 임상 보행 시뮬레이션" },
      desc: {
        en: "Side-three-quarter MuJoCo view showing full 4-rocker clinical gait cycle, double support ratio, and smooth center-of-mass trajectory.",
        ko: "4-로커 임상 보행 주기, 양지지 비율, 질량중심 궤적을 한눈에 확인하는 3/4 측면 MuJoCo 시뮬레이션입니다."
      },
      metrics: {
        en: "48 to 51 spm | Step: 41.2 cm | Double support: 45 to 47%",
        ko: "48~51 spm | 보폭: 41.2 cm | 양지지: 45~47%"
      }
    },
    {
      id: "enclosure",
      label: { en: "Enclosure CAD", ko: "케이스 CAD" },
      src: "./assets/demo_hardware_enclosure_cad.gif",
      title: { en: "Hardware enclosure and PCB housing CAD", ko: "하드웨어 케이스 및 PCB 하우징 CAD" },
      desc: {
        en: "Exploded CAD inspection showing molded covers, internal PCB bosses, IP42/IP54 seal tracks, and fastener clearances.",
        ko: "사출 커버, 내부 PCB 보스, IP42/IP54 씰 트랙, 체결부 여유 공간을 확인하는 분해 CAD 뷰입니다."
      },
      metrics: {
        en: "UL 94 V-0 shells | M3 standoff keepouts | Factory DFA ready",
        ko: "UL 94 V-0 외장재 | M3 스탠드오프 이격 | 공장 DFA 대응"
      }
    },
    {
      id: "airflow",
      label: { en: "Thermal CFD", ko: "방열 CFD" },
      src: "./assets/demo_airflow_thermal_cfd.gif",
      title: { en: "Forced-air heatsink duct and thermal CFD", ko: "강제 공랭 방열 덕트 및 열유동 CFD" },
      desc: {
        en: "Couples radial micro-blower P-Q curves with Al6061 fin channels and aerogel barriers to keep skin contact surfaces under the IEC 60601-1 41 C limit.",
        ko: "마이크로 블로워 P-Q 곡선과 Al6061 방열 핀, 에어로겔 단열층을 연동해 피부 접촉 온도를 41 C 이하로 유지합니다."
      },
      metrics: {
        en: "IEC 60601-1 skin limit: <= 41.0 C | OpenFOAM case export ready",
        ko: "IEC 60601-1 피부 한계: 41.0 C 이하 | OpenFOAM 내보내기 지원"
      }
    }
  ];

  // Curated atlas entries (all remaining files in assets/ auto-indexed via window.__ASSETS_MANIFEST__)
  const CURATED_ATLAS_ITEMS = [
    { cat: "media", featured: true, kind: "video", src: "./assets/videos/gait-robotics-skills-x-highlight-60s.mp4", thumb: "./assets/system_master_blueprint.png", vtt: "./assets/videos/gait-robotics-skills-x-highlight-60s.vtt", title: { en: "60s Launch Highlight Video (1080p)", ko: "60초 런치 하이라이트 영상 (1080p)" }, meta: { en: "MP4 + WebVTT subtitles | 58.9 s", ko: "MP4 + 영문 WebVTT 자막 | 58.9초" } },
    { cat: "media", featured: true, kind: "video", src: "./assets/videos/gait-robotics-skills-showcase.mp4", thumb: "./assets/exo_all_boards_3d_gallery.png", vtt: "./assets/videos/gait-robotics-skills-showcase.vtt", title: { en: "Full Keynote Walkthrough Video (1080p)", ko: "전체 키노트 워크스루 영상 (1080p)" }, meta: { en: "MP4 + WebVTT subtitles | 144.6 s", ko: "MP4 + 영문 WebVTT 자막 | 144.6초" } },
    { cat: "media", featured: false, kind: "demo", href: "./demos/gait_simulator.html", thumb: "./assets/demo_mujoco_3d_sim.gif", title: { en: "Offline HTML5 Gait Simulator", ko: "오프라인 HTML5 보행 시뮬레이터" }, meta: { en: "Interactive 4-canvas real-time demo", ko: "인터랙티브 4-캔버스 실시간 데모" } },
    { cat: "media", featured: false, kind: "demo", href: "./demos/exo12dof_qdd_cutaway.html", thumb: "./assets/illustrate_exo12dof_qdd_cutaway.png", title: { en: "EXO-12DOF QDD Cutaway Viewer", ko: "EXO-12DOF QDD 컷어웨이 뷰어" }, meta: { en: "Interactive standalone 3D HTML demo", ko: "독립 실행형 3D HTML 데모" } },
    { cat: "media", featured: false, kind: "demo", href: "./demos/gaitlite_w1_cutaway.html", thumb: "./assets/illustrate_gaitlite_w1_cutaway.png", title: { en: "GaitLite-W1 Cutaway Viewer", ko: "GaitLite-W1 컷어웨이 뷰어" }, meta: { en: "Interactive standalone 3D HTML demo", ko: "독립 실행형 3D HTML 데모" } },

    // New Cycles PBR & TitanStride-H48 Showcase Assets
    { cat: "cad", featured: true, src: "./assets/exo12dof_studio_cycles_showcase.png", title: { en: "EXO-12DOF Rev 7.1 Cycles PBR Showcase", ko: "EXO-12DOF Rev 7.1 Cycles PBR 쇼케이스" }, meta: "PNG | Full 1:1 B-Rep studio renders" },
    { cat: "cad", featured: true, src: "./assets/gaitlite_w1_studio_cycles_showcase.png", title: { en: "GaitLite-W1 Cycles PBR Showcase", ko: "GaitLite-W1 Cycles PBR 쇼케이스" }, meta: "PNG | Blender Cycles studio renders" },
    { cat: "cad", featured: true, src: "./assets/titanstride_h48_cad_overview.png", title: { en: "TitanStride-H48 CAD Overview", ko: "TitanStride-H48 CAD 개요" }, meta: "PNG | Heavy-class 48 V 150 kg platform" },
    { cat: "cad", featured: true, src: "./assets/titanstride_h48_qdd_closeup_cycles.png", title: { en: "TitanStride-H48 QDD Actuator Cycles Close-up", ko: "TitanStride-H48 QDD 구동기 Cycles 클로즈업" }, meta: "PNG | 280 Nm planetary actuator PBR" },
    { cat: "cad", featured: false, src: "./assets/titanstride_h48_orthotic_closeup.png", title: { en: "TitanStride-H48 Orthotic Shell Close-up", ko: "TitanStride-H48 보조기 쉘 클로즈업" }, meta: "PNG | Curved LSO/KAFO/AFO interface" },
    { cat: "cad", featured: false, contain: true, src: "./assets/titanstride_h48_iso_sheet1_ga.png", title: { en: "TitanStride-H48 ISO Sheet 1: GA", ko: "TitanStride-H48 ISO 도면 1: 총조립도" }, meta: "PNG | JIS B 0001 A1 HLR vector" },
    { cat: "pcb", featured: true, contain: true, src: "./assets/TitanStride_H48_PCB_3D_Artwork_Sheet.png", title: { en: "TitanStride-H48 3 oz PCB 3D Artwork", ko: "TitanStride-H48 3 oz PCB 3D 아트워크" }, meta: "PNG | IPC-CC-830C heavy power PCBs" },
    { cat: "power", featured: true, contain: true, src: "./assets/TitanStride_H48_Power_Tree.png", title: { en: "TitanStride-H48 Power Tree", ko: "TitanStride-H48 전원 트리" }, meta: "PNG | 48 V 15S4P 8 AWG distribution" },
    { cat: "gifs", featured: true, src: "./assets/demo_titanstride_h48_heavy_gait.gif", title: { en: "TitanStride-H48 185.6 kg Heavy Gait", ko: "TitanStride-H48 185.6 kg 고하중 보행" }, meta: "GIF | Pure-GRF collapse vs upright" },
    { cat: "verify", featured: false, contain: true, src: "./assets/titanstride_h48_regen_bus_trace.png", title: { en: "TitanStride-H48 Regen Bus Trace", ko: "TitanStride-H48 회생 제동 버스 파형" }, meta: "PNG | Dual 2.2 ohm chopper clamp" },

    // Core Simulations
    { cat: "gifs", featured: true, src: "./assets/demo_wearable_clinical_rehab.gif", title: { en: "12-DOF Clinical Rehab Exoskeleton", ko: "12-DOF 임상 재활 외골격" }, meta: "GIF | Spotter therapists and BWS" },
    { cat: "gifs", featured: true, src: "./assets/demo_hmi_3mode_operator_control.gif", title: { en: "500 Hz 3-Mode HMI Operator Control", ko: "500 Hz 3모드 HMI 운용자 제어" }, meta: "GIF | PT panel, BLE remote, CrutchUI-2L" },
    { cat: "gifs", featured: true, src: "./assets/demo_mujoco_c99_real_hil_closed_loop.gif", title: { en: "MuJoCo 4.2.0 x C99 HIL Closed Loop", ko: "MuJoCo 4.2.0 x C99 HIL 폐루프" }, meta: "GIF | Live zero-heap C99 firmware loop" },
    { cat: "gifs", featured: true, src: "./assets/demo_myosuite_80muscle_cosim.gif", title: { en: "MyoSuite 80-Muscle Clothed Twin", ko: "MyoSuite 80-근육 착의 트윈" }, meta: "GIF | X-ray muscle cutaway co-sim" },
    { cat: "gifs", featured: true, src: "./assets/demo_gaitlite_w1_mujoco_before_after.gif", title: { en: "GaitLite-W1 MuJoCo Before vs After", ko: "GaitLite-W1 MuJoCo 착용 전후 비교" }, meta: "GIF | 2.44 kg bilateral hip assist" },
    { cat: "gifs", featured: true, src: "./assets/demo_incomplete_sci_and_cp_crouch_before_after.gif", title: { en: "Incomplete SCI & CP Crouch Before/After", ko: "불완전 SCI 및 CP 웅크림 전후 비교" }, meta: "GIF | AAN knee extension recovery" },
    { cat: "gifs", featured: false, src: "./assets/demo_motor_actuator_driver.gif", title: "QDD Hollow-Shaft Actuator Tour", meta: "GIF | 108 B-Rep solids + FOC" },
    { cat: "gifs", featured: false, src: "./assets/demo_disorder_before_after_exo.gif", title: "4-Disorder Before vs After", meta: "GIF | SCI, stroke, FOG, sarcopenia" },
    { cat: "gifs", featured: false, src: "./assets/demo_full_load_135kg_motor_telemetry.gif", title: "135.3 kg Full-Load FOC Telemetry", meta: "GIF | 4-channel live oscilloscope" },
    { cat: "gifs", featured: false, src: "./assets/demo_coronal_sway_stress_test.gif", title: "Coronal Sway Lateral Stress Test", meta: "GIF | 180 N shove and bracing" },
    { cat: "gifs", featured: false, src: "./assets/demo_treadmill_bws_rehab.gif", title: "Rehab Treadmill and BWS Gantry", meta: "GIF | 20% body-weight unloading" },
    { cat: "gifs", featured: false, src: "./assets/demo_anatomical_musculoskeletal_phri.gif", title: "18-Muscle Anatomical pHRI", meta: "GIF | ICR slider pressure reduction" },
    { cat: "gifs", featured: false, src: "./assets/demo_clinical_field_compensations.gif", title: "Clinical Field Compensations", meta: "GIF | Foot-drag and pelvic gait" },
    { cat: "gifs", featured: false, src: "./assets/demo_vision_rgbd_stairs.gif", title: "Onboard RGB-D Stair Perception", meta: "GIF | Depth camera terrain detect" },
    { cat: "gifs", featured: false, src: "./assets/demo_mujoco_3d_sim.gif", title: "MuJoCo 3D Parallel-Bars Walk", meta: "GIF | Side 3/4 clinical cycle" },
    { cat: "gifs", featured: false, src: "./assets/demo_airflow_thermal_cfd.gif", title: "Forced-Air Thermal CFD Sweep", meta: "GIF | Blower P-Q and fin cooling" },
    { cat: "cad", featured: true, contain: true, src: "./assets/EXO12DOF_LEGO_Manual_Preview.png", title: { en: "EXO-12DOF Step-by-Step LEGO Manual", ko: "EXO-12DOF 레고 스타일 조립 설명서" }, meta: "PNG | Visual assembly manual preview" },
    { cat: "cad", featured: true, contain: true, src: "./assets/GaitLite_W1_LEGO_Manual_Preview.png", title: { en: "GaitLite-W1 Step-by-Step LEGO Manual", ko: "GaitLite-W1 레고 스타일 조립 설명서" }, meta: "PNG | Visual assembly manual preview" },
    { cat: "cad", featured: false, contain: true, src: "./assets/EXO_AllParts_3DP_BuildPlates.png", title: "EXO-12DOF 3DP Build Plates", meta: "250 mm multi-plate watertight STLs" },
    { cat: "cad", featured: false, contain: true, src: "./assets/GW1_AllParts_3DP_BuildPlates.png", title: "GaitLite-W1 3DP Build Plates", meta: "100% non-COTS printable parts" },
    { cat: "pcb", featured: true, src: "./assets/exo_all_boards_3d_gallery.png", title: "All Exoskeleton PCBs 3D Gallery", meta: "Matte black ENIG family view" },
    { cat: "pcb", featured: true, src: "./assets/exo_pelvic_hub_8l_kelvin_studio-hero.png", title: "PelvicHub-8L Studio Hero", meta: "8-layer central control board" },
    { cat: "pcb", featured: false, src: "./assets/exo_joint_ring_6l_kelvin_studio-hero.png", title: "JointRing-6L Studio Hero", meta: "OD94 / ID26 annular FOC ring" },
    { cat: "pcb", featured: false, src: "./assets/gaitlite_pcb_kelvin_studio-hero.png", title: "GaitLite-4L Studio Hero", meta: "Dual hip driver wearable board" },
    { cat: "power", featured: true, contain: true, src: "./assets/EXO_Robot_3D_Voltage_Current_Cable_Map.png", title: "EXO 3D Voltage and Cable Map", meta: "Full-robot power routing overlay" },
    { cat: "power", featured: true, contain: true, src: "./assets/GW1_Robot_3D_Voltage_Current_Cable_Map.png", title: "GaitLite 3D Voltage Cable Map", meta: "6S power and joint cable overlay" },
    { cat: "power", featured: false, contain: true, src: "./assets/system_master_blueprint.png", title: "System Master Blueprint", meta: "17 PCBs, dual power, 15 IMUs" },
    { cat: "verify", featured: true, contain: true, src: "./assets/unified_control_room_and_motor_thermal.png", title: { en: "Unified Control Room & Motor Thermal", ko: "통합 실시간 관제실 및 모터 열 곡선" }, meta: "CAN-FD sniffer, LAN9252 DMA, Cauer 6-node" },
    { cat: "verify", featured: true, contain: true, src: "./assets/myosuite_80muscle_all_disorders_dashboard.png", title: { en: "MyoSuite 80M All-Disorders Dashboard", ko: "MyoSuite 80근육 전 질환 검증 대시보드" }, meta: "Stroke, CP, FOG, sarcopenia comparison" }
  ];

  const THERMAL_BOARDS = [
    {
      id: "JointRing-6L",
      name: "GaitExo-JointRing-6L",
      meta: { en: "EXO-12DOF | Qty 12 | 6-layer hollow-shaft FOC ring", ko: "EXO-12DOF | 12개 | 6층 중공축 FOC 드라이버 링" },
      interlock: { en: "Interlock: MCU ADC + TMP1075 ALERT to gate driver enable and STO", ko: "인터록: MCU ADC + TMP1075 ALERT -> 게이트 비활성화 및 STO" },
      sensors: [
        ["RT_FET", "NTC 10k 0402 (B=3950)", "MOSFET drain copper pad", "85.0 C", "108.0 C"],
        ["RT_STATOR", "NTC 10k 103AT leaded", "Stator winding end-turn", "90.0 C", "115.0 C"],
        ["U_TEMP_BRD", "TMP1075 (I2C 0x48)", "PCB ambient hotspot", "75.0 C", "95.0 C"]
      ]
    },
    {
      id: "PelvicHub-8L",
      name: "GaitExo-PelvicHub-8L",
      meta: { en: "EXO-12DOF | Qty 1 | Central power, MCU, and LAN9252 hub", ko: "EXO-12DOF | 1개 | 중앙 전원, MCU 및 LAN9252 허브" },
      interlock: { en: "Interlock: TMP1075 and dual TMP117 ALERT to hardware STO latch", ko: "인터록: TMP1075 및 듀얼 TMP117 ALERT -> 하드웨어 STO 래치" },
      sensors: [
        ["U_TEMP_HUB", "TMP1075 (I2C 0x48)", "PMIC and DC-DC hotspot", "70.0 C", "85.0 C"],
        ["U_TEMP_SKIN_L", "TMP117 (+/-0.1 C, 0x49)", "Left pelvic skin wall", "39.5 C", "41.0 C"],
        ["U_TEMP_SKIN_R", "TMP117 (+/-0.1 C, 0x4A)", "Right pelvic skin wall", "39.5 C", "41.0 C"]
      ]
    },
    {
      id: "Exo-BMS-4L",
      name: "Exo-BMS-Charger-4L",
      meta: { en: "EXO-12DOF | Qty 1 | 15S4P LiFePO4 BMS and charger", ko: "EXO-12DOF | 1개 | 15S4P LiFePO4 BMS 및 충전기" },
      interlock: { en: "Interlock: TMP1075 ALERT + BQ76952 TS to CHG_DIS / DSG_DIS", ko: "인터록: TMP1075 ALERT + BQ76952 TS -> 충방전 차단" },
      sensors: [
        ["RT_CELL_1..4", "4x NTC 10k 103AT", "LiFePO4 pack surface", "52.0 C", "60.0 C"],
        ["RT_REGEN", "NTC 10k high-temp lead", "Regen brake dump resistor", "110.0 C", "145.0 C"],
        ["U_TEMP_BMS", "TMP1075 (I2C 0x4B)", "BQ25756 FET bank", "70.0 C", "85.0 C"]
      ]
    },
    {
      id: "FootGRF-4L",
      name: "GaitExo-FootGRF-4L",
      meta: { en: "EXO-12DOF | Qty 2 | Bilateral 4-point load-cell front-end", ko: "EXO-12DOF | 2개 | 양측 4점 로드셀 아날로그 보드" },
      interlock: { en: "Interlock: Thermal drift compensation and CAN-FD warning flag", ko: "인터록: 온도 드리프트 보정 및 CAN-FD 경고 플래그" },
      sensors: [["RT_BRD", "NTC 10k 0402 (B=3950)", "Near INA333 amplifier", "60.0 C", "75.0 C"]]
    },
    {
      id: "CrutchUI-2L",
      name: "GaitExo-CrutchUI-2L",
      meta: { en: "EXO-12DOF | Qty 2 | Forearm crutch handle UI", ko: "EXO-12DOF | 2개 | 목발 손잡이 UI 보드" },
      interlock: { en: "Interlock: IEC 60601-1 hand contact warning and LED alert", ko: "인터록: IEC 60601-1 손 접촉 온도 경고 및 LED 표시" },
      sensors: [["RT_BRD", "NTC 10k 0402 (B=3950)", "Handle grip inner wall", "39.5 C", "41.0 C"]]
    },
    {
      id: "GaitLite-4L",
      name: "GaitLite-4L",
      meta: { en: "GaitLite-W1 | Qty 1 | Dual-hip daily wearable mainboard", ko: "GaitLite-W1 | 1개 | 양측 고관절 일상 보행 메인보드" },
      interlock: { en: "Interlock: TMP117 ALERT to Q_PWR_KILL and STO", ko: "인터록: TMP117 ALERT -> Q_PWR_KILL 및 STO 차단" },
      sensors: [
        ["RT_FET_L/R", "2x NTC 10k 0402", "Left/right DRV8316 stage", "85.0 C", "108.0 C"],
        ["RT_STATOR_L/R", "2x NTC 10k 103AT", "Left/right hip winding", "90.0 C", "115.0 C"],
        ["RT_BRD", "NTC 10k 0402", "Mainboard PCB hotspot", "75.0 C", "95.0 C"],
        ["U_TEMP_SKIN", "TMP117 (+/-0.1 C, 0x49)", "Inner cuff skin wall", "39.5 C", "41.0 C"]
      ]
    },
    {
      id: "GaitLite-BMS-6S",
      name: "GaitLite-BMS-6S",
      meta: { en: "GaitLite-W1 | Qty 1 | 6S Li-ion smart BMS", ko: "GaitLite-W1 | 1개 | 6S 리튬이온 스마트 BMS" },
      interlock: { en: "Interlock: TMP1075 ALERT + BQ76942 TS to CHG_DIS / DSG_DIS", ko: "인터록: TMP1075 ALERT + BQ76942 TS -> 충방전 차단" },
      sensors: [
        ["RT_CELL_1/2", "2x NTC 10k 103AT", "6S pack thermal zones", "52.0 C", "60.0 C"],
        ["U_TEMP_CHG", "TMP1075 (I2C 0x4B)", "BQ25756 charger hotspot", "75.0 C", "90.0 C"]
      ]
    }
  ];

  const SKILLS = [
    ["A", "gait-robotics-algorithms", "3D spatial frame, Markley SO(3), BMM350/VIO fusion, odometry, FSM, clonus notch, VHIP, EKF, and LQR"],
    ["A", "gait-robot-active-control-software", "REP-103 2/3-DOF CTC, SE(3) PoE, impact map, Tustin DOB, ESO, HZD, and HOCBF"],
    ["A", "gait-robot-ros2-integration", "ROS 2 Jazzy/Humble ros2_control packages, CRC-16 codecs, and anthropometry YAML"],
    ["A", "gait-robot-vision-perception", "RGB-D, stereo, and ToF stair/slope perception with privacy tilt and IMU fallback"],
    ["A", "gait-robot-rl-sim2real", "Offline Sim-to-Real RL, domain randomization, and HOCBF-shielded locked MLP export"],
    ["A", "gait-robot-ai-llm-integration", "Three-layer Edge AI/LLM guardrails, voice delta bounds, and grounded SOAP reports"],
    ["A", "gait-robot-user-personalization-hilo", "3-min calibration, GP-BO/CMA-ES Safe HiLO, SHA-256 locked RMA, and weaning profiles"],
    ["B", "gait-robot-design-blender", "Actuator sizing, Blender CAD, PCB enclosure DFM/DFA, and URDF/MJCF exporters"],
    ["B", "gait-robot-lightweight-daily-wearable", "Sub-3 kg Bowden/soft exosuits, low-noise UX, and minimal-sensor mode classification"],
    ["B", "gait-robot-materials-and-components", "CFRP/Ti/Al7075 fatigue, galvanic checks, and MISUMI/Mouser/Korea parts BOMs"],
    ["B", "gait-robot-bearings-motors-and-drivetrain", "THK crossed-roller bearing L10 sizing, motor SOPs, and 8-gate COTS matching"],
    ["B", "gait-robot-opensource-cad-cae-web3d", "Twelve open-source CAD/CAE/Web3D toolchains and shaft-diameter interference audits"],
    ["B", "gait-robot-technical-drawings", "ISO 128/5457/7200 STEP to OpenCASCADE HLR fabrication drawings and sections"],
    ["B", "gait-robot-assembly-guide", "ISO 13485 modular assembly instructions, torque/Loctite charts, and EOL QC"],
    ["C", "gait-robot-pcb-hardware-design", "17-PCB KiCad 9/10 and Kelvin EDA, A* routing, PrimePCB 20-gate, and passive audits"],
    ["C", "gait-robot-electrical-system-harness", "Battery SxP, smart BMS, AWG harness I2t fire safety, connectors, and E-Stop/STO"],
    ["C", "gait-robot-comm-bus-signal-integrity", "I2C/UART/SPI length physics and RS-422/BiSS-C/CAN-FD/EtherCAT signal integrity"],
    ["C", "gait-robot-thermal-stress-testing", "6-node Cauer RC stress, CFD cooling, and 7-PCB NTC/TMP117/TMP1075 telemetry"],
    ["D", "gait-robot-electronics-firmware", "FOC/SVPWM, 2-tier sensor bus aggregation, 12 encoder profiles, and SWD flashing"],
    ["D", "gait-robot-esp32-nrf-firmware", "Zephyr nRF54L15/5340 and ESP-IDF ESP32-C5/S3 firmware with 56 BLE UUIDs and OTA"],
    ["D", "gait-robot-wireless-ble-mobile-control", "BLE 6.0/6.2 and Wi-Fi 6 GATT specs, SAR gating, and open-source EM sim exports"],
    ["D", "gait-robot-emc-kc-certification", "KC, FCC, CE RED, TELEC, and SRRC compliance, Y-cap leakage, and RF PCB audits"],
    ["E", "gait-robot-interactive-simulator", "Offline HTML5 Canvas, 500 Hz MuJoCo 3D, full-load telemetry, and MyoSuite twins"],
    ["E", "gait-robot-3d-engineering-builds", "13-panel 3D digital twins, 6 subsystem cutaway explainers, and 4-state visual QA"],
    ["E", "gait-robot-validation-regulatory", "HIL dynamometer tests, fault injection, ISO 14971 FMEA, and Perera MCID analysis"],
    ["E", "gait-robot-medical-certification", "MFDS, FDA 510(k) PHL, and EU MDR pathways plus 16-gate design remediation audits"],
    ["E", "gait-robot-iec62304-sw-lifecycle-cm", "IEC 62304 Clause 5 to 9 SCMP dossier, CycloneDX 1.5 SBOM, and 12-gate auditor"],
    ["E", "gait-robot-master-orchestrator", "Single-SSOT SHA-256 orchestrator, ASME V&V 40 16-corner sweep, and 28-skill CI gate"]
  ];

  const INSTALL_CMDS = {
    claude: "/plugin marketplace add JAICHANGPARK/gait-robotics-skills\n/plugin install gait-robotics-skills@gait-robotics-skills",
    codex: "git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git\ncp -r gait-robotics-skills/skills/* ~/.codex/skills/",
    antigravity: "git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git\n# Add repository folder as an Antigravity plugin source",
    uv: "git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git\ncd gait-robotics-skills\nuv run python skills/gait-robotics-algorithms/scripts/imu_spatial_pose_and_motion_estimator.py --demo"
  };

  const DOC_LINKS = [
    ["docs/29-multi-imu-3d-spatial-frame-and-motion-estimation.md", "Multi-IMU 3D spatial frame, Markley SO(3) and VIO", "docs/29"],
    ["docs/28-agentic-robotics-closed-loop-debug-and-sim-to-human-gate.md", "Agentic closed-loop debug and 3-stage gate", "docs/28"],
    ["docs/27-unified-realtime-telemetry-and-control-room.ko.md", "Unified real-time control room and Cauer thermal", "docs/27"],
    ["docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md", "PCB connector orientation and cable BOM (Rev 4.7)", "docs/26"],
    ["docs/25-clinical-gait-speed-credibility-and-realtime-validation.md", "Clinical gait speed credibility and 1.00x GIF check", "docs/25"],
    ["docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md", "Pelvic-driven intent and 15-IMU joint fusion", "docs/24"],
    ["docs/23-per-board-temperature-sensing-and-thermal-telemetry.md", "Per-board NTC, TMP117 and CAN-FD telemetry", "docs/23"],
    ["docs/22-user-personalization-hilo-bo-cmaes-and-rma.md", "HiLO (GP-BO/CMA-ES) and Locked-Weight RMA", "docs/22"],
    ["docs/21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md", "SE(3) dynamics, hybrid impact, EKF and LQR", "docs/21"],
    ["docs/20-master-orchestration-asme-vv40-hil-and-reliability.md", "Master SSOT orchestrator and ASME V&V 40", "docs/20"],
    ["docs/19-iec62304-software-configuration-management-and-lifecycle.md", "IEC 62304 SCMP and CycloneDX 1.5 SBOM", "docs/19"],
    ["docs/18-scientific-foundations-theories-papers-and-standards.md", "51 verified DOIs and 40+ standards index", "docs/18"]
  ];

  // Auto-indexed manifest coverage
  const manifestList = Array.isArray(window.__ASSETS_MANIFEST__) ? window.__ASSETS_MANIFEST__ : null;
  const manifestMap = new Map();
  if (manifestList) {
    manifestList.forEach((entry) => {
      if (entry && entry.path) manifestMap.set(entry.path, entry);
    });
  }

  function loc(val) {
    if (val && typeof val === "object") {
      return val[state.lang] || val.en || "";
    }
    return String(val || "");
  }

  function formatSize(sizeKb) {
    if (!sizeKb || !Number.isFinite(sizeKb)) return "";
    if (sizeKb >= 1024) return `${(sizeKb / 1024).toFixed(1)} MB`;
    return `${sizeKb} KB`;
  }

  function autoClassifyAsset(path, ext) {
    const low = path.toLowerCase();
    if (ext === "gif") return "gifs";
    if (ext === "mp4") return "media";
    if (/(pcb|schematic|mcu|kelvin|artwork)/.test(low)) return "pcb";
    if (/(power|bms|cable|harness|comm|swd|hmi|blueprint)/.test(low)) return "power";
    if (/(iso|fab|cad|3dp|lego|assembly|cover|mold|cutaway|drawings|cycles|orthotic)/.test(low)) return "cad";
    return "verify";
  }

  function humanizeAssetPath(path) {
    const base = path.split("/").pop().replace(/\.(png|gif|mp4)$/i, "");
    return base.replace(/[_-]+/g, " ").replace(/\s+/g, " ").trim();
  }

  function buildActiveAtlas() {
    const result = [];
    const seen = new Set();
    CURATED_ATLAS_ITEMS.forEach((item) => {
      if (item.kind === "demo") {
        result.push(Object.assign({}, item, { badge: "3D HTML" }));
        return;
      }
      if (manifestMap.size && !manifestMap.has(item.src)) return;
      const m = manifestMap.get(item.src);
      const ext = (m ? m.ext : item.src.split(".").pop()).toUpperCase();
      seen.add(item.src);
      result.push(Object.assign({}, item, { badge: ext, sizeKb: m ? m.sizeKb : 0 }));
    });
    if (manifestList) {
      manifestList.forEach((entry) => {
        if (!entry.path || seen.has(entry.path)) return;
        const cat = autoClassifyAsset(entry.path, entry.ext);
        const ext = (entry.ext || "png").toUpperCase();
        result.push({
          cat,
          featured: false,
          contain: ext === "PNG",
          src: entry.path,
          badge: ext,
          sizeKb: entry.sizeKb || 0,
          title: humanizeAssetPath(entry.path),
          meta: `${ext} | Auto-indexed from assets/`
        });
      });
    }
    return result;
  }

  const ATLAS_ITEMS = buildActiveAtlas();
  const ACTIVE_SIM_SCENARIOS = SIM_SCENARIOS.filter((s) => !manifestMap.size || manifestMap.has(s.src));

  let state = {
    lang: resolveInitialLang(),
    stage: "clinical",
    robot: "exo",
    view: "studio",
    simId: ACTIVE_SIM_SCENARIOS.length ? ACTIVE_SIM_SCENARIOS[0].id : "disorders",
    thermalIdx: 0,
    atlasCat: "all",
    atlasQuery: "",
    skillGroup: "ALL",
    skillQuery: "",
    platform: "claude",
    lightboxList: [],
    lightboxIdx: 0
  };

  // =========================================================================
  // 5-CHAPTER 4K MULTI-PLANE 2.5D PARALLAX ENGINE
  // Strictly reversible function of scroll progress p in [0, 1]
  // Exact zero-flash wipe windows: [0.17,0.23], [0.37,0.43], [0.57,0.63], [0.77,0.83]
  // =========================================================================
  const WIPE_WINDOWS = {
    w12: [0.17, 0.23],
    w23: [0.37, 0.43],
    w34: [0.57, 0.63],
    w45: [0.77, 0.83]
  };

  const storyTrack = document.getElementById("storyTrack");
  const parallaxStage = document.getElementById("parallaxStage");
  const siteHeader = document.getElementById("siteHeader");
  const sceneEls = Array.from(document.querySelectorAll(".scene"));
  const wipe12 = document.getElementById("wipe12");
  const wipe23 = document.getElementById("wipe23");
  const wipe34 = document.getElementById("wipe34");
  const wipe45L = document.getElementById("wipe45L");
  const wipe45R = document.getElementById("wipe45R");
  const coverTitle = document.getElementById("coverTitle");

  // Map scene -> layers & copy
  const SCENE_REFS = {};
  sceneEls.forEach((el) => {
    const id = Number(el.getAttribute("data-scene"));
    SCENE_REFS[id] = {
      root: el,
      scene: el.querySelector(".z-scene"),
      mid: el.querySelector(".z-mid"),
      near: el.querySelector(".z-near"),
      copy: el.querySelector(".story-copy")
    };
  });

  let pointerX = 0;
  let pointerY = 0;
  let smoothPX = 0;
  let smoothPY = 0;
  let lastP = -1;
  let rafId = null;

  function storyRangePx() {
    if (!storyTrack) return 1;
    return Math.max(1, storyTrack.offsetHeight - window.innerHeight);
  }

  function currentProgress() {
    if (QA_PIN_P !== null) return QA_PIN_P;
    return clamp(window.scrollY / storyRangePx(), 0, 1);
  }

  function applySceneDepth(id, localT, px, py, reduced) {
    const ref = SCENE_REFS[id];
    if (!ref) return;
    const tNorm = clamp(localT, 0, 1);
    const pt = reduced ? 0 : 1;

    // Slight base overscan prevents any viewport edge exposure during pan/parallax
    const zScale = 1.12 + 0.03 * tNorm;
    const zTx = lerp(-1.2, 1.2, tNorm) * (id % 2 === 0 ? -1 : 1) + px * -0.9 * pt;
    const zTy = lerp(0.8, -0.8, tNorm) + py * -0.6 * pt;
    if (ref.scene) {
      ref.scene.style.transform = `translate3d(${zTx.toFixed(3)}%, ${zTy.toFixed(3)}%, 0) scale(${zScale.toFixed(4)})`;
    }

    // Asymmetric edge-clamped midground movement (outward tuck allowed, cut borders stay offscreen)
    const mScale = 1.05 + 0.035 * tNorm;
    let mTx = px * 1.4 * pt;
    let mTy = lerp(1.6, -1.2, tNorm) + py * 0.9 * pt;
    if (id === 2 || id === 4) {
      // Right-anchored cutouts: allow outward +X tuck, clamp inward negative X gently
      mTx = Math.max(-0.5, lerp(0.8, 2.2, tNorm) + px * 1.4 * pt);
    } else if (id === 3) {
      // Left-anchored cutout: allow outward -X tuck and ground bottom deck cleanly past 100% edge
      mTx = Math.min(0.5, lerp(-0.8, -2.2, tNorm) + px * 1.4 * pt);
      mTy = lerp(3.4, 2.2, tNorm) + py * 0.9 * pt;
    } else if (id === 1) {
      // Cover hero pushes gently closer while cover title sits cleanly above upper edge
      mTy = lerp(3.5, 0.2, tNorm) + py * 0.9 * pt;
    } else if (id === 5) {
      mTy = lerp(1.2, 0.0, tNorm) + py * 0.7 * pt;
    }
    if (ref.mid) {
      ref.mid.style.transform = `translate3d(${mTx.toFixed(3)}%, ${mTy.toFixed(3)}%, 0) scale(${mScale.toFixed(4)})`;
    }

    // Near-lens framing moves 2.2x faster with opposing pointer depth
    const nScale = 1.06 + 0.04 * tNorm;
    const nTx = id === 3
      ? lerp(-3.8, -5.2, tNorm) + px * 2.5 * pt
      : lerp(-1.4, 1.4, tNorm) + px * 2.5 * pt;
    const nTy = lerp(1.8, -1.8, tNorm) + py * 1.5 * pt;
    if (id === 1 && ref.near) {
      // Push left gantry arm slightly left so it never crosses top-left wordmark on 1366x768
      const n1Tx = lerp(-3.8, -1.8, tNorm) + px * 2.5 * pt;
      ref.near.style.transform = `translate3d(${n1Tx.toFixed(3)}%, ${nTy.toFixed(3)}%, 0) scale(${nScale.toFixed(4)})`;
    } else if (ref.near) {
      ref.near.style.transform = `translate3d(${nTx.toFixed(3)}%, ${nTy.toFixed(3)}%, 0) scale(${nScale.toFixed(4)})`;
    }

    // Cover monumental title sandwiched behind s1-mid
    if (id === 1 && coverTitle) {
      const titleDrift = reduced ? 0 : lerp(0, -14, tNorm);
      const titleScale = reduced ? 1 : lerp(1.0, 1.05, tNorm);
      const titleOp = reduced ? 1 : clamp(1 - (tNorm - 0.65) * 2.8, 0, 1);
      coverTitle.style.transform = `translate(-50%, calc(-50% + ${titleDrift.toFixed(2)}%)) scale(${titleScale.toFixed(4)})`;
      coverTitle.style.opacity = titleOp.toFixed(3);
    }

    // Copy entrance/settle keeping text fully legible across every chapter rest window
    if (ref.copy) {
      if (reduced || id === 1) {
        ref.copy.style.opacity = id === 1 ? clamp(1 - (tNorm - 0.55) * 2.6, 0, 1).toFixed(3) : "1";
        ref.copy.style.transform = "";
      } else {
        const yOff = lerp(14, -10, tNorm);
        ref.copy.style.opacity = "1";
        if (id === 5) {
          ref.copy.style.transform = `translate3d(-50%, ${yOff.toFixed(1)}px, 0)`;
        } else {
          ref.copy.style.transform = `translate3d(0, ${yOff.toFixed(1)}px, 0)`;
        }
      }
    }
  }

  function hideWipe(el) {
    if (!el) return;
    el.style.visibility = "hidden";
    el.style.transform = "";
  }

  function renderParallax(p, px, py) {
    const reduced = isReducedMotion();
    lastP = p;

    // Reset all scenes strictly (no pre-activation padding)
    for (let id = 1; id <= 5; id += 1) {
      const ref = SCENE_REFS[id];
      if (!ref) continue;
      ref.root.classList.remove("is-active");
      ref.root.style.visibility = "hidden";
      ref.root.style.clipPath = "none";
      ref.root.style.zIndex = String(id * 2);
      ref.root.style.opacity = "1";
    }
    hideWipe(wipe12);
    hideWipe(wipe23);
    hideWipe(wipe34);
    hideWipe(wipe45L);
    hideWipe(wipe45R);

    // Handle active scene(s) + strictly one-way physical wipes
    const [w12s, w12e] = WIPE_WINDOWS.w12;
    const [w23s, w23e] = WIPE_WINDOWS.w23;
    const [w34s, w34e] = WIPE_WINDOWS.w34;
    const [w45s, w45e] = WIPE_WINDOWS.w45;

    function activate(id, localT, z) {
      const ref = SCENE_REFS[id];
      if (!ref) return;
      ref.root.classList.add("is-active");
      ref.root.style.visibility = "visible";
      ref.root.style.zIndex = String(z);
      applySceneDepth(id, localT, px, py, reduced);
    }

    if (p < w12s) {
      activate(1, p / w12s, 2);
    } else if (p < w12e) {
      // Wipe 1 -> 2: Right-to-Left vertical pillar sweeping across full viewport
      const u = (p - w12s) / (w12e - w12s);
      const centerPct = lerp(118, -18, u); // pillar center travels from +118% to -18%
      const tx = centerPct - 50;
      activate(1, 1.0, 2);
      activate(2, u * 0.15, 4);
      // Incoming Scene 2 revealed strictly behind opaque pillar spine (to the right of centerPct)
      const clipLeft = clamp(centerPct, 0, 100);
      SCENE_REFS[2].root.style.clipPath = `inset(0 0 0 ${clipLeft.toFixed(2)}%)`;
      wipe12.style.visibility = "visible";
      wipe12.style.transform = `translate3d(${tx.toFixed(2)}%, 0, 0) scale(1.04)`;
    } else if (p < w23s) {
      activate(2, (p - w12e) / (w23s - w12e), 4);
    } else if (p < w23e) {
      // Wipe 2 -> 3: Bottom-to-Top horizontal optical beam sweeping cleanly upward
      const u = (p - w23s) / (w23e - w23s);
      const centerPct = lerp(118, -18, u);
      const ty = centerPct - 50;
      activate(2, 1.0, 4);
      activate(3, u * 0.15, 6);
      const clipTop = clamp(centerPct, 0, 100);
      SCENE_REFS[3].root.style.clipPath = `inset(${clipTop.toFixed(2)}% 0 0 0)`;
      wipe23.style.visibility = "visible";
      wipe23.style.transform = `translate3d(0, ${ty.toFixed(2)}%, 0) scale(1.04)`;
    } else if (p < w34s) {
      activate(3, (p - w23e) / (w34s - w23e), 6);
    } else if (p < w34e) {
      // Wipe 3 -> 4: Left-to-Right vertical shielded rack column
      const u = (p - w34s) / (w34e - w34s);
      const centerPct = lerp(-18, 118, u);
      const tx = centerPct - 50;
      activate(3, 1.0, 6);
      activate(4, u * 0.15, 8);
      const clipRight = clamp(100 - centerPct, 0, 100);
      SCENE_REFS[4].root.style.clipPath = `inset(0 ${clipRight.toFixed(2)}% 0 0)`;
      wipe34.style.visibility = "visible";
      wipe34.style.transform = `translate3d(${tx.toFixed(2)}%, 0, 0) scale(1.04)`;
    } else if (p < w45s) {
      activate(4, (p - w34e) / (w45s - w34e), 8);
    } else if (p < w45e) {
      // Wipe 4 -> 5: Symmetrical cleanroom sliding doors close at u=0.50, swap, then open offscreen
      const u = (p - w45s) / (w45e - w45s);
      const closeT = u < 0.5 ? smoothstep(u / 0.5) : smoothstep((1 - u) / 0.5);
      // Left door slides from -52% (offscreen) -> 0% (closed seam at center) -> -52%
      const lTx = lerp(-52, 0, closeT);
      const rTx = lerp(52, 0, closeT);
      if (u < 0.5) {
        activate(4, 1.0, 8);
      } else {
        activate(5, (u - 0.5) * 0.25, 10);
      }
      wipe45L.style.visibility = "visible";
      wipe45R.style.visibility = "visible";
      wipe45L.style.transform = `translate3d(${lTx.toFixed(2)}%, 0, 0)`;
      wipe45R.style.transform = `translate3d(${rTx.toFixed(2)}%, 0, 0)`;
    } else {
      activate(5, (p - w45e) / (1 - w45e), 10);
    }

    // Header visibility & hub handoff
    const scrollRange = storyRangePx();
    const pastStory = QA_PIN_P === null ? Math.max(0, window.scrollY - scrollRange) : 0;

    if (pastStory > 0) {
      parallaxStage.style.transform = `translate3d(0, ${-pastStory}px, 0)`;
      parallaxStage.classList.toggle("is-parked", pastStory >= window.innerHeight + 8);
    } else {
      parallaxStage.style.transform = "translate3d(0, 0, 0)";
      parallaxStage.classList.remove("is-parked");
    }

    const showHeader = p >= 0.035 || pastStory > 0;
    const inHub = pastStory >= window.innerHeight * 0.45;
    siteHeader.classList.toggle("is-visible", showHeader);
    siteHeader.classList.toggle("is-hub-active", inHub);
    if (showHeader) {
      siteHeader.removeAttribute("inert");
    } else {
      siteHeader.setAttribute("inert", "");
    }
  }

  function tick() {
    rafId = null;
    const p = currentProgress();
    const reduced = isReducedMotion() || QA_SCREENSHOT;
    if (reduced) {
      smoothPX = 0;
      smoothPY = 0;
    } else {
      smoothPX += (pointerX - smoothPX) * 0.08;
      smoothPY += (pointerY - smoothPY) * 0.08;
    }
    renderParallax(p, smoothPX, smoothPY);
    if (!reduced && (Math.abs(pointerX - smoothPX) > 0.002 || Math.abs(pointerY - smoothPY) > 0.002)) {
      rafId = requestAnimationFrame(tick);
    }
  }

  function scheduleRender() {
    if (rafId === null) {
      rafId = requestAnimationFrame(tick);
    }
  }

  function populateQATextBoxes() {
    const boxes = [];
    const headerRect = siteHeader.getBoundingClientRect();
    const addBox = (label, el) => {
      if (!el) return;
      const cs = getComputedStyle(el);
      if (cs.visibility === "hidden" || cs.display === "none" || parseFloat(cs.opacity || "1") < 0.05) return;
      const r = el.getBoundingClientRect();
      if (r.width < 4 || r.height < 4) return;
      if (r.bottom <= 0 || r.top >= window.innerHeight || r.right <= 0 || r.left >= window.innerWidth) return;
      boxes.push({
        label,
        color: cs.color,
        fontSize: parseFloat(cs.fontSize),
        fontWeight: cs.fontWeight,
        x0: Math.round(r.left),
        y0: Math.round(r.top),
        x1: Math.round(r.right),
        y1: Math.round(r.bottom)
      });
    };

    if (siteHeader.classList.contains("is-visible") && headerRect.height > 0) {
      addBox("nav.brand", document.getElementById("brandTopLink"));
    }

    for (let id = 1; id <= 5; id += 1) {
      const ref = SCENE_REFS[id];
      if (!ref || ref.root.style.visibility === "hidden") continue;
      if (id === 1) {
        addBox("cover.title", coverTitle);
        addBox("cover.sub", ref.root.querySelector(".cover-sub"));
      } else {
        addBox(`s${id}.h2`, ref.root.querySelector("h2"));
        addBox(`s${id}.p`, ref.root.querySelector("p"));
        ref.root.querySelectorAll(".finale-actions a, .finale-actions button").forEach((b, i) => {
          addBox(`s${id}.cta${i}`, b);
        });
      }
    }
    window.__QA_TEXT_BOXES__ = boxes;
  }

  function warmDecodeOffscreenLayers() {
    document.querySelectorAll("img.layer, img.wipe-prop").forEach((img) => {
      if (typeof img.decode === "function") {
        img.decode().catch(() => {});
      }
    });
  }

  function bootLoaderAndQA() {
    const loader = document.getElementById("stage-loader");
    if (QA_SCREENSHOT) {
      if (loader) loader.style.display = "none";
      const targetImgs = Array.from(document.querySelectorAll("img.layer, img.wipe-prop"));
      const waitVisible = targetImgs.map((img) => {
        if (img.complete && img.naturalWidth > 0) return Promise.resolve();
        return new Promise((res) => {
          const done = () => res();
          img.addEventListener("load", done, { once: true });
          img.addEventListener("error", done, { once: true });
          setTimeout(done, 4500);
        });
      });
      Promise.all([
        Promise.all(waitVisible),
        document.fonts ? document.fonts.ready : Promise.resolve()
      ]).then(() => {
        renderParallax(currentProgress(), 0, 0);
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            populateQATextBoxes();
            document.body.id = "screenshot-ready";
          });
        });
      });
      return;
    }

    // Normal visitor: gate Strictly on Beat-0 imgs (complete && naturalWidth > 0) + 4s fallback
    const beat0 = Array.from(document.querySelectorAll('.scene-1 img.layer'));
    const finish = () => {
      if (loader) loader.classList.add("is-done");
      setTimeout(warmDecodeOffscreenLayers, 300);
    };
    const timeout = setTimeout(finish, 4000);
    Promise.all(beat0.map((img) => {
      if (img.complete && img.naturalWidth > 0) return Promise.resolve();
      return new Promise((res) => {
        img.addEventListener("load", res, { once: true });
        img.addEventListener("error", res, { once: true });
      });
    })).then(() => {
      clearTimeout(timeout);
      finish();
    });
  }

  // =========================================================================
  // ENGINEERING HUB RENDERERS
  // =========================================================================
  function setActive(container, attr, value) {
    if (!container) return;
    container.querySelectorAll(".seg-btn").forEach((btn) => {
      const match = btn.getAttribute(attr) === String(value);
      btn.classList.toggle("is-active", match);
      if (btn.getAttribute("role") === "tab") {
        btn.setAttribute("aria-selected", match ? "true" : "false");
      }
    });
  }

  function populateLangSelect() {
    const sel = document.getElementById("langSelect");
    if (!sel || sel.options.length) return;
    LANGUAGES.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = item.code;
      opt.textContent = `${item.name} (${item.code.toUpperCase()})`;
      sel.appendChild(opt);
    });
    sel.addEventListener("change", () => {
      state.lang = sel.value;
      try {
        localStorage.setItem("gait_pages_lang", state.lang);
      } catch (_e) {}
      renderAll();
    });
  }

  function renderI18n() {
    const meta = LANG_META.get(state.lang) || { code: "en", name: "English", dir: "ltr" };
    document.documentElement.lang = meta.code;
    document.documentElement.dir = meta.dir || "ltr";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      el.textContent = t(key);
    });
    const cta = document.getElementById("heroCta");
    if (cta) cta.textContent = t("hero.ctaTpl", { n: ATLAS_ITEMS.length });
    const skillSearch = document.getElementById("skillSearchInput");
    if (skillSearch) skillSearch.placeholder = t("skills.searchPlaceholder");
    const atlasSearch = document.getElementById("atlasSearchInput");
    if (atlasSearch) atlasSearch.placeholder = t("atlas.searchPlaceholder");
    const sel = document.getElementById("langSelect");
    if (sel && sel.value !== state.lang) sel.value = state.lang;
    updateAtlasTabCounts();
  }

  function updateAtlasTabCounts() {
    const counts = { all: ATLAS_ITEMS.length, featured: 0, gifs: 0, cad: 0, pcb: 0, power: 0, verify: 0, media: 0 };
    ATLAS_ITEMS.forEach((item) => {
      if (item.featured) counts.featured += 1;
      if (Object.prototype.hasOwnProperty.call(counts, item.cat)) counts[item.cat] += 1;
    });
    document.querySelectorAll("#atlasCategoryTabs .seg-btn").forEach((btn) => {
      const cat = btn.getAttribute("data-cat");
      const label = t(`cat.${cat}`);
      btn.textContent = "";
      btn.appendChild(document.createTextNode(label));
      const span = document.createElement("span");
      span.className = "tab-count";
      span.textContent = String(counts[cat] || 0);
      btn.appendChild(span);
    });
  }

  function renderStage() {
    const item = HERO_STAGES[state.stage];
    const img = document.getElementById("heroStageImg");
    const video = document.getElementById("heroStageVideo");
    const videoSrc = document.getElementById("heroStageVideoSrc");
    const track = document.getElementById("heroStageTrack");
    const cap = document.getElementById("heroStageCaption");

    if (item.kind === "video") {
      img.hidden = true;
      video.hidden = false;
      video.poster = item.poster || "";
      if (videoSrc.getAttribute("src") !== item.src) {
        videoSrc.setAttribute("src", item.src);
        track.setAttribute("src", item.vtt || "");
        video.load();
      }
    } else {
      video.pause();
      video.hidden = true;
      img.hidden = false;
      img.src = item.src;
    }
    cap.textContent = t(item.capKey);
    setActive(document.getElementById("heroStageTabs"), "data-stage", state.stage);
  }

  function renderRobot() {
    const r = ROBOTS[state.robot] || ROBOTS.exo;
    const rKey = r.i18nKey;
    const img = document.getElementById("robotMainImg");
    img.src = r.views[state.view] || r.views.studio;
    img.alt = t(`robot.${rKey}.title`);
    document.getElementById("robotTitle").textContent = t(`robot.${rKey}.title`);
    document.getElementById("robotDesc").textContent = t(`robot.${rKey}.desc`);

    const dl = document.getElementById("robotSpecs");
    dl.innerHTML = "";
    const vals = state.lang === "ko" ? r.specs.ko : r.specs.en;
    r.specKeys.forEach((sk, i) => {
      const wrap = document.createElement("div");
      const dt = document.createElement("dt");
      dt.textContent = t(sk);
      const dd = document.createElement("dd");
      dd.textContent = vals[i];
      wrap.append(dt, dd);
      dl.appendChild(wrap);
    });

    const links = document.getElementById("robotDemoLinks");
    links.innerHTML = "";
    r.demos.forEach((d) => {
      const a = document.createElement("a");
      a.href = d.href;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = t(d.key);
      links.appendChild(a);
    });

    setActive(document.getElementById("robotSelectTabs"), "data-robot", state.robot);
    setActive(document.getElementById("robotViewTabs"), "data-view", state.view);
  }

  function renderSim() {
    const tabs = document.getElementById("simScenarioTabs");
    tabs.innerHTML = "";
    ACTIVE_SIM_SCENARIOS.forEach((s) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "seg-btn";
      btn.setAttribute("role", "tab");
      btn.setAttribute("data-sim", s.id);
      btn.textContent = loc(s.label);
      btn.addEventListener("click", () => {
        state.simId = s.id;
        renderSim();
      });
      tabs.appendChild(btn);
    });
    const s = ACTIVE_SIM_SCENARIOS.find((x) => x.id === state.simId) || ACTIVE_SIM_SCENARIOS[0];
    if (!s) return;
    const img = document.getElementById("simImg");
    img.src = s.src;
    img.alt = loc(s.title);
    document.getElementById("simHeading").textContent = loc(s.title);
    document.getElementById("simDetail").textContent = loc(s.desc);
    document.getElementById("simMetrics").textContent = loc(s.metrics);
    setActive(tabs, "data-sim", s.id);
  }

  function renderThermal() {
    const tabs = document.getElementById("thermalBoardTabs");
    if (!tabs.children.length) {
      THERMAL_BOARDS.forEach((b, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "seg-btn";
        btn.setAttribute("role", "tab");
        btn.setAttribute("data-tidx", String(idx));
        btn.textContent = b.id;
        btn.addEventListener("click", () => {
          state.thermalIdx = idx;
          renderThermal();
        });
        tabs.appendChild(btn);
      });
    }
    const board = THERMAL_BOARDS[state.thermalIdx];
    document.getElementById("thermalBoardName").textContent = board.name;
    document.getElementById("thermalBoardMeta").textContent = loc(board.meta);
    document.getElementById("thermalInterlock").textContent = loc(board.interlock);
    const tbody = document.getElementById("thermalTableBody");
    tbody.innerHTML = "";
    const labels = [t("th.ref"), t("th.sensor"), t("th.target"), t("th.warn"), t("th.trip")];
    board.sensors.forEach((row) => {
      const tr = document.createElement("tr");
      row.forEach((cell, i) => {
        const td = document.createElement("td");
        td.textContent = cell;
        td.setAttribute("data-label", labels[i]);
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    setActive(tabs, "data-tidx", state.thermalIdx);
  }

  function getFilteredAtlas() {
    const q = state.atlasQuery.trim().toLowerCase();
    return ATLAS_ITEMS.filter((item) => {
      if (q) {
        const titleStr = `${loc(item.title)} ${item.title && typeof item.title === "object" ? item.title.en + " " + item.title.ko : ""}`.toLowerCase();
        const metaStr = `${loc(item.meta)} ${item.meta && typeof item.meta === "object" ? item.meta.en + " " + item.meta.ko : ""}`.toLowerCase();
        return (
          titleStr.includes(q) ||
          metaStr.includes(q) ||
          item.cat.toLowerCase().includes(q) ||
          (item.badge || "").toLowerCase().includes(q) ||
          (item.src || item.href || "").toLowerCase().includes(q)
        );
      }
      if (state.atlasCat === "all") return true;
      if (state.atlasCat === "featured") return Boolean(item.featured);
      return item.cat === state.atlasCat;
    });
  }

  function renderAtlas() {
    const grid = document.getElementById("atlasGrid");
    const countEl = document.getElementById("atlasCount");
    const items = getFilteredAtlas();
    grid.innerHTML = "";
    countEl.textContent = t("atlas.countTpl", { shown: items.length, total: ATLAS_ITEMS.length });

    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "skill-empty";
      empty.textContent = t("atlas.empty");
      grid.appendChild(empty);
    } else {
      const lightboxEligible = items.filter((x) => x.kind !== "demo");
      items.forEach((item) => {
        const metaText = item.sizeKb ? `${loc(item.meta)} | ${formatSize(item.sizeKb)}` : loc(item.meta);
        const el = document.createElement(item.kind === "demo" ? "a" : "button");
        el.className = "atlas-card";
        if (item.kind === "demo") {
          el.href = item.href;
          el.target = "_blank";
          el.rel = "noopener noreferrer";
        } else {
          el.type = "button";
          el.addEventListener("click", () => {
            openLightbox(lightboxEligible, lightboxEligible.indexOf(item));
          });
        }
        const thumbWrap = document.createElement("div");
        thumbWrap.className = "atlas-thumb" + (item.contain ? " is-contain" : "");
        const img = document.createElement("img");
        img.src = item.thumb || item.src;
        img.alt = loc(item.title);
        img.loading = "lazy";
        img.decoding = "async";
        thumbWrap.appendChild(img);
        if (item.badge) {
          const badge = document.createElement("span");
          badge.className = "atlas-badge";
          badge.textContent = item.badge;
          thumbWrap.appendChild(badge);
        }
        const body = document.createElement("div");
        body.className = "atlas-body";
        const ti = document.createElement("span");
        ti.className = "atlas-title";
        ti.textContent = loc(item.title);
        const m = document.createElement("span");
        m.className = "atlas-meta";
        m.textContent = metaText;
        body.append(ti, m);
        el.append(thumbWrap, body);
        grid.appendChild(el);
      });
    }
    setActive(document.getElementById("atlasCategoryTabs"), "data-cat", state.atlasCat);
  }

  function renderLightboxItem() {
    const dialog = document.getElementById("assetLightbox");
    const list = state.lightboxList;
    if (!list.length) return;
    const idx = (state.lightboxIdx + list.length) % list.length;
    state.lightboxIdx = idx;
    const item = list[idx];
    document.getElementById("lightboxTitle").textContent = loc(item.title);
    const metaText = item.sizeKb ? `${loc(item.meta)} | ${formatSize(item.sizeKb)}` : loc(item.meta);
    document.getElementById("lightboxDesc").textContent = metaText;
    document.getElementById("lightboxCounter").textContent = `${idx + 1} / ${list.length}`;

    const lbImg = document.getElementById("lightboxImg");
    const lbVid = document.getElementById("lightboxVideo");
    const lbVidSrc = document.getElementById("lightboxVideoSrc");
    const lbTrack = document.getElementById("lightboxTrack");
    const openRaw = document.getElementById("lightboxOpenRaw");

    if (item.kind === "video") {
      lbImg.hidden = true;
      lbVid.hidden = false;
      lbVid.poster = item.thumb || "";
      lbVidSrc.setAttribute("src", item.src);
      lbTrack.setAttribute("src", item.vtt || "");
      lbVid.load();
      openRaw.href = item.src;
    } else {
      lbVid.pause();
      lbVid.hidden = true;
      lbImg.hidden = false;
      lbImg.src = item.src;
      lbImg.alt = loc(item.title);
      openRaw.href = item.src;
    }

    const showNav = list.length > 1;
    document.getElementById("lightboxPrevBtn").hidden = !showNav;
    document.getElementById("lightboxNextBtn").hidden = !showNav;
    document.getElementById("lightboxCounter").hidden = !showNav;

    if (!dialog.open) dialog.showModal();
  }

  function openLightbox(items, index) {
    state.lightboxList = items;
    state.lightboxIdx = Math.max(0, index);
    renderLightboxItem();
  }

  function closeLightbox() {
    const dialog = document.getElementById("assetLightbox");
    document.getElementById("lightboxVideo").pause();
    if (dialog.open) dialog.close();
  }

  function renderSkills() {
    const list = document.getElementById("skillList");
    const q = state.skillQuery.trim().toLowerCase();
    const filtered = SKILLS.filter(([grp, id, desc]) => {
      if (state.skillGroup !== "ALL" && grp !== state.skillGroup) return false;
      if (!q) return true;
      return id.toLowerCase().includes(q) || desc.toLowerCase().includes(q) || grp.toLowerCase() === q;
    });
    list.innerHTML = "";
    if (!filtered.length) {
      const empty = document.createElement("p");
      empty.className = "skill-empty";
      empty.textContent = t("skills.empty");
      list.appendChild(empty);
    } else {
      filtered.forEach(([grp, id, desc]) => {
        const a = document.createElement("a");
        a.className = "skill-row";
        a.href = REPO_BASE + "skills/" + id + "/SKILL.md";
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        const sId = document.createElement("span");
        sId.className = "skill-id";
        sId.textContent = id;
        const sGrp = document.createElement("span");
        sGrp.className = "skill-grp";
        sGrp.textContent = t(`grp.${grp.toLowerCase()}`);
        const sDesc = document.createElement("span");
        sDesc.className = "skill-desc";
        sDesc.textContent = desc;
        const sLink = document.createElement("span");
        sLink.className = "skill-link-text";
        sLink.textContent = "SKILL.md";
        a.append(sId, sGrp, sDesc, sLink);
        list.appendChild(a);
      });
    }
    setActive(document.getElementById("skillGroupTabs"), "data-group", state.skillGroup);
  }

  function renderInstallAndDocs() {
    const cmd = INSTALL_CMDS[state.platform];
    document.getElementById("installCmd").textContent = cmd;
    document.getElementById("modalInstallCmd").textContent = cmd;
    setActive(document.getElementById("platformTabs"), "data-platform", state.platform);
    setActive(document.getElementById("modalPlatformTabs"), "data-platform", state.platform);

    const ul = document.getElementById("docLinksList");
    if (!ul.children.length) {
      DOC_LINKS.forEach(([path, label, shortTag]) => {
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.href = REPO_BASE + path;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        const title = document.createTextNode(label);
        const tag = document.createElement("span");
        tag.textContent = shortTag;
        a.append(title, tag);
        li.appendChild(a);
        ul.appendChild(li);
      });
    }
  }

  function renderAll() {
    renderI18n();
    renderStage();
    renderRobot();
    renderSim();
    renderThermal();
    renderAtlas();
    renderSkills();
    renderInstallAndDocs();
  }

  // Event bindings
  populateLangSelect();

  const installDialog = document.getElementById("installDialog");
  const openInstall = () => {
    renderInstallAndDocs();
    if (!installDialog.open) installDialog.showModal();
  };
  document.getElementById("openInstallBtn").addEventListener("click", openInstall);
  document.getElementById("finaleInstallBtn").addEventListener("click", openInstall);
  document.getElementById("installCloseBtn").addEventListener("click", () => installDialog.close());
  installDialog.addEventListener("click", (e) => {
    if (e.target === e.currentTarget) installDialog.close();
  });

  document.querySelectorAll("#platformTabs .seg-btn, #modalPlatformTabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.platform = btn.getAttribute("data-platform");
      renderInstallAndDocs();
    });
  });

  function wireCopy(btnId) {
    const btn = document.getElementById(btnId);
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(INSTALL_CMDS[state.platform]);
        btn.textContent = t("qs.copied");
        setTimeout(() => { btn.textContent = t("qs.copy"); }, 1500);
      } catch (_err) {
        btn.textContent = t("qs.copy");
      }
    });
  }
  wireCopy("copyCmdBtn");
  wireCopy("modalCopyCmdBtn");

  document.querySelectorAll("#heroStageTabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.stage = btn.getAttribute("data-stage");
      renderStage();
    });
  });

  document.querySelectorAll("#robotSelectTabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.robot = btn.getAttribute("data-robot");
      renderRobot();
    });
  });

  document.querySelectorAll("#robotViewTabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.view = btn.getAttribute("data-view");
      renderRobot();
    });
  });

  document.getElementById("robotZoomBtn").addEventListener("click", () => {
    const r = ROBOTS[state.robot] || ROBOTS.exo;
    const src = r.views[state.view] || r.views.studio;
    const found = ATLAS_ITEMS.find((x) => x.src === src);
    openLightbox([found || { src, title: t(`robot.${r.i18nKey}.title`), meta: state.view }], 0);
  });

  document.getElementById("simZoomBtn").addEventListener("click", () => {
    const s = ACTIVE_SIM_SCENARIOS.find((x) => x.id === state.simId) || ACTIVE_SIM_SCENARIOS[0];
    if (!s) return;
    openLightbox([{ src: s.src, title: s.title, meta: s.metrics }], 0);
  });

  document.querySelectorAll("[data-open-asset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = "./" + btn.getAttribute("data-open-asset");
      const found = ATLAS_ITEMS.find((x) => x.src === target);
      openLightbox([found || { src: target, title: target, meta: "" }], 0);
    });
  });

  document.querySelectorAll("#atlasCategoryTabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.atlasCat = btn.getAttribute("data-cat");
      state.atlasQuery = "";
      document.getElementById("atlasSearchInput").value = "";
      renderAtlas();
    });
  });

  document.getElementById("atlasSearchInput").addEventListener("input", (e) => {
    state.atlasQuery = e.target.value;
    renderAtlas();
  });

  document.getElementById("lightboxCloseBtn").addEventListener("click", closeLightbox);
  document.getElementById("lightboxPrevBtn").addEventListener("click", () => {
    state.lightboxIdx = (state.lightboxIdx - 1 + state.lightboxList.length) % state.lightboxList.length;
    renderLightboxItem();
  });
  document.getElementById("lightboxNextBtn").addEventListener("click", () => {
    state.lightboxIdx = (state.lightboxIdx + 1) % state.lightboxList.length;
    renderLightboxItem();
  });
  document.getElementById("assetLightbox").addEventListener("click", (e) => {
    if (e.target === e.currentTarget) closeLightbox();
  });
  document.addEventListener("keydown", (e) => {
    const dialog = document.getElementById("assetLightbox");
    if (!dialog.open) return;
    if (e.key === "Escape") {
      e.preventDefault();
      closeLightbox();
    } else if (e.key === "ArrowLeft" && state.lightboxList.length > 1) {
      state.lightboxIdx = (state.lightboxIdx - 1 + state.lightboxList.length) % state.lightboxList.length;
      renderLightboxItem();
    } else if (e.key === "ArrowRight" && state.lightboxList.length > 1) {
      state.lightboxIdx = (state.lightboxIdx + 1) % state.lightboxList.length;
      renderLightboxItem();
    }
  });

  document.querySelectorAll("#skillGroupTabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.skillGroup = btn.getAttribute("data-group");
      renderSkills();
    });
  });

  document.getElementById("skillSearchInput").addEventListener("input", (e) => {
    state.skillQuery = e.target.value;
    renderSkills();
  });

  // Parallax listeners
  window.addEventListener("scroll", scheduleRender, { passive: true });
  window.addEventListener("resize", scheduleRender, { passive: true });
  if (!QA_SCREENSHOT && (!COARSE_POINTER_QUERY || !COARSE_POINTER_QUERY.matches)) {
    window.addEventListener("pointermove", (e) => {
      if (isReducedMotion()) return;
      pointerX = clamp((e.clientX / window.innerWidth) * 2 - 1, -1, 1);
      pointerY = clamp((e.clientY / window.innerHeight) * 2 - 1, -1, 1);
      scheduleRender();
    }, { passive: true });
  }

  // Expose deterministic helper for Playwright QA verification
  window.__PARALLAX_STATE__ = () => ({ p: lastP, reduced: isReducedMotion() });

  renderAll();
  renderParallax(currentProgress(), 0, 0);
  bootLoaderAndQA();
})();
