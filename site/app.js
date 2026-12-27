(function () {
  "use strict";

  const I18N_BUNDLE = window.__GAIT_I18N__ || { LANGUAGES: [{ code: "en", name: "English", dir: "ltr" }], TRANSLATIONS: { en: {} } };
  const LANGUAGES = I18N_BUNDLE.LANGUAGES;
  const TRANSLATIONS = I18N_BUNDLE.TRANSLATIONS;
  const LANG_META = new Map(LANGUAGES.map((item) => [item.code, item]));

  function resolveInitialLang() {
    try {
      const urlLang = new URLSearchParams(window.location.search).get("lang");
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

  const I18N = {
    en: {
      "nav.robots": "Robots",
      "nav.simulations": "Simulations",
      "nav.hardware": "Hardware",
      "nav.atlas": "Atlas",
      "nav.skills": "Skills",
      "nav.docs": "Docs",
      "hero.title": "Build clinical gait robots from control law to silicon.",
      "hero.sub": "Twenty-eight verified engineering skills uniting dynamics, HiLO personalization, CAD, 17-board KiCad PCBs, thermal protection, and medical compliance.",
      "hero.cta": "Browse all assets and demos",
      "stage.clinical": "Clinical rehab",
      "stage.hmi3mode": "3-mode HMI",
      "stage.c99hil": "MuJoCo × C99 HIL",
      "stage.video60": "60s launch video",
      "stage.videoFull": "Full keynote",
      "stage.myosuite": "80-muscle twin",
      "stage.lightweight": "GaitLite-W1",
      "stage.actuator": "QDD actuator",
      "stage.cap.clinical": "Rev 6.1 OpenCASCADE CAD mounted 1:1 in MuJoCo with spotter therapists, parallel bars, and overhead BWS D-rings.",
      "stage.cap.hmi3mode": "Real 500 Hz MuJoCo simulation cycling through rear PT panel, BLE handheld remote, and patient CrutchUI-2L control modes.",
      "stage.cap.c99hil": "Real MuJoCo 4.2.0 physics running closed-loop against the zero-heap ISO C99 firmware controller with live telemetry.",
      "stage.cap.video60": "1080p 60-second highlight launch video with English WebVTT subtitles covering dynamics, PCBs, CAD, and simulation.",
      "stage.cap.videoFull": "144-second full keynote walkthrough with narration and English WebVTT subtitles across both flagship gait robots.",
      "stage.cap.myosuite": "Clothed patient and translucent 80-muscle MyoSuite cutaway paired with the Rev 6.1 exoskeleton.",
      "stage.cap.lightweight": "Lightweight 2.44 kg daily walking hip exoskeleton designed for comfort, low noise, and BLE mobile control.",
      "stage.cap.actuator": "Hollow-shaft QDD actuator B-Rep assembly with crossed roller bearing, planetary gears, and 40 kHz FOC driver.",
      "robots.title": "Two reference robots ready to inspect",
      "robots.sub": "Switch across nine engineering views for both the 12-DOF clinical rehabilitation exoskeleton and the 2.44 kg daily walking hip wearable, then launch standalone offline 3D and gait demos.",
      "view.cutaway": "Cutaway",
      "view.pcb": "Studio PCB",
      "view.cable": "3D cable map",
      "view.power": "Power tree",
      "view.drawing": "ISO drawing",
      "view.print3d": "3DP plates",
      "view.assembly": "Assembly",
      "view.lego": "LEGO manual",
      "view.hmi": "HMI panel",
      "sim.title": "Verified biomechanics and field stress tests",
      "sim.sub": "Every control rule is stressed in 500 Hz physics simulations covering gait disorders, C99 HIL closed loops, coronal perturbations, full-load motor telemetry, vision stairs, CAD enclosures, and forced-air cooling.",
      "hw.title": "Production PCBs with per-board thermal interlocks",
      "hw.sub": "All seven KiCad 10 and Kelvin boards pass zero-error DRC and ERC, paired with board-level NTC, TMP117, and TMP1075 temperature monitoring, official IEEE clock/crystal circuits, and unified real-time telemetry.",
      "hw.cap.master": "Full-system master blueprint unifying dual-source power, 17 PCBs, 15 IMUs, BLE 6.0, SWD flashing, and hardware STO.",
      "hw.cap.hub": "PelvicHub-8L central power, STO latch, STM32H7, LAN9252, and dual TMP117 skin interlocks.",
      "hw.cap.ring": "JointRing-6L annular 6-layer FOC ring with MOSFET and stator winding NTC channels.",
      "hw.cap.lite": "GaitLite-4L compact daily-wearable controller with dual motor drivers and skin protection.",
      "hw.cap.case": "Backpack enclosure thermal exhaust, waterproof I/O ports, USB-C PD, and storage bay redesign.",
      "hw.cap.ctrlroom": "Zero-overhead real-time control room (CAN-FD sniffer, LAN9252 DMA, RTT, microSD) and 6-node Cauer motor thermal curves.",
      "hw.cap.clocks": "Rev 4.6 official MCU clock, HSE/LSE crystal load-capacitor sizing, and IEEE-verified pinout circuits across 7 boards.",
      "thermal.title": "Per-board temperature sensor inspector",
      "thermal.sub": "Select any production PCB to inspect sensor placement, warning and trip thresholds, and hardware STO interlock wiring. NTC open or short faults trigger a safe 0.25 torque cap; dual faults or skin readings above 41.0 C trip STO.",
      "th.ref": "Ref",
      "th.sensor": "Sensor",
      "th.target": "Placement",
      "th.warn": "Warn",
      "th.trip": "Trip",
      "atlas.title": "Complete engineering asset atlas",
      "atlas.sub": "Every simulation GIF, CAD and ISO 128 fabrication drawing, LEGO assembly manual, 3DP build plate, KiCad schematic, 3D power harness map, verification dashboard, 1080p launch video, and offline HTML demo — auto-indexed directly from the repository.",
      "cat.all": "All",
      "cat.featured": "Featured",
      "cat.gifs": "Simulations",
      "cat.cad": "CAD and ISO",
      "cat.pcb": "PCB and EDA",
      "cat.power": "Power and harness",
      "cat.verify": "Verify and thermal",
      "cat.media": "Videos and demos",
      "atlas.searchLabel": "Search all assets",
      "atlas.searchPlaceholder": "Search assets (ISO, 3DP, LEGO, BMS...)",
      "atlas.empty": "No matching assets found.",
      "skills.title": "Explore all twenty-eight engineering skills",
      "skills.sub": "Organized across five domain groups using pure Python 3.12 standard-library modules executed via uv. Filter by domain or search by keyword.",
      "grp.all": "All 28",
      "grp.a": "Control and HiLO",
      "grp.b": "Mechanics and CAD",
      "grp.c": "PCB and thermal",
      "grp.d": "Firmware and RF",
      "grp.e": "Sim and medical",
      "skills.searchLabel": "Search skills",
      "skills.searchPlaceholder": "Search skills (HiLO, KiCad, BLE, IEC 62304...)",
      "skills.empty": "No matching skills found.",
      "qs.title": "Install across agents in seconds",
      "qs.sub": "Works directly as a plugin in Google Antigravity, Claude Code, and OpenAI Codex, or run standalone pure-stdlib scripts with uv.",
      "qs.copy": "Copy",
      "qs.copied": "Copied",
      "docs.title": "Research and certification archive",
      "docs.sub": "Every engineering formula and regulatory gate traces back to verified peer-reviewed literature and international standards.",
      "footer.credit": "Gait Robotics Full-Stack Suite v1.49.0. MIT License. Frontend craft guided by google-gemini/demolab.",
      "footer.spec": "Specification",
      "footer.changelog": "Changelog",
      "footer.disclaimer": "Disclaimer: All code, CAD, PCB designs, thermal models, and personalization headers are provided for research, simulation, education, and engineering prototyping only. Accredited IEC 80601-2-78, IEC 60601-1, IEC 62133-2, IEC 62304, ISO 14971 verification and formal MFDS, FDA, or EU MDR clearance are required prior to human clinical use.",
      "lb.close": "Close",
      "lb.prev": "Previous",
      "lb.next": "Next",
      "lb.open": "Open full file"
    },
    ko: {
      "nav.robots": "로봇",
      "nav.simulations": "시뮬레이션",
      "nav.hardware": "하드웨어",
      "nav.atlas": "에셋 아틀라스",
      "nav.skills": "스킬",
      "nav.docs": "문서",
      "hero.title": "제어 법칙부터 반도체 기판까지, 보행 로봇 풀스택 설계.",
      "hero.sub": "동역학, HiLO 개인화, CAD, 17-PCB KiCad 설계, 보드별 온도 보호, 의료기기 인허가를 하나로 묶은 28종 검증 스킬 스위트입니다.",
      "hero.cta": "전체 에셋 및 데모 보기",
      "stage.clinical": "임상 재활",
      "stage.hmi3mode": "3모드 HMI 제어",
      "stage.c99hil": "MuJoCo × C99 HIL",
      "stage.video60": "60초 런치 영상",
      "stage.videoFull": "전체 키노트 영상",
      "stage.myosuite": "80-근육 트윈",
      "stage.lightweight": "GaitLite-W1",
      "stage.actuator": "QDD 구동기",
      "stage.cap.clinical": "Rev 6.1 OpenCASCADE CAD를 MuJoCo에 1:1 장착하고 보조 치료사, 평행봉, 천장 BWS D-링을 연동했습니다.",
      "stage.cap.hmi3mode": "500 Hz MuJoCo 물리 환경에서 후면 PT 패널, BLE 휴대 리모컨, 환자용 CrutchUI-2L 3모드 조작 전환을 검증했습니다.",
      "stage.cap.c99hil": "Zero-Heap ISO C99 펌웨어 제어기를 실제 MuJoCo 4.2.0 물리와 폐루프(HIL) 연동해 실시간 텔레메트리를 기록했습니다.",
      "stage.cap.video60": "동역학, PCB, CAD, 시뮬레이션을 60초로 압축한 1080p 런치 영상(영문 WebVTT 자막 포함)입니다.",
      "stage.cap.videoFull": "두 대표 보행 로봇의 설계 과정을 담은 144초 1080p 전체 키노트 영상(영문 WebVTT 자막 포함)입니다.",
      "stage.cap.myosuite": "착의 환자 모델과 80개 근육 MyoSuite 투시 트윈을 Rev 6.1 외골격과 결합해 검증했습니다.",
      "stage.cap.lightweight": "편안한 착용감, 저소음, BLE 모바일 제어를 목표로 설계된 2.44 kg 일상 보행보조 고관절 로봇입니다.",
      "stage.cap.actuator": "크로스롤러 베어링, 유성감속기, 40 kHz FOC 드라이버를 통합한 중공축 QDD 구동기 B-Rep 조립체입니다.",
      "robots.title": "바로 검증할 수 있는 두 종의 레퍼런스 로봇",
      "robots.sub": "12-DOF 임상 재활 외골격과 2.44 kg 일상 보행보조 고관절 로봇의 9가지 엔지니어링 뷰를 전환해 확인하고 오프라인 HTML 데모를 실행해 보세요.",
      "view.cutaway": "컷어웨이",
      "view.pcb": "스튜디오 PCB",
      "view.cable": "3D 케이블 맵",
      "view.power": "전원 트리",
      "view.drawing": "ISO 도면",
      "view.print3d": "3DP 출력판",
      "view.assembly": "조립도",
      "view.lego": "레고 조립도",
      "view.hmi": "HMI 버튼맵",
      "sim.title": "검증된 생체역학 및 극한 현장 스트레스 테스트",
      "sim.sub": "보행 장애, C99 HIL 폐루프, 측방 외란, 풀로드 모터 텔레메트리, 계단 비전 인식, 케이스 CAD, 강제 공랭 CFD를 포함한 500 Hz 시뮬레이션으로 검증합니다.",
      "hw.title": "보드별 온도 인터록을 갖춘 양산급 PCB",
      "hw.sub": "7종 모든 KiCad 10 및 Kelvin 보드가 DRC/ERC 오류 0건을 통과했으며, 보드별 NTC, TMP117, TMP1075 온도 감시, 공식 IEEE 클럭/크리스탈 회로, 무부하 통합 실시간 관제를 반영했습니다.",
      "hw.cap.master": "이중 전원, 17 PCB, 15 IMU, BLE 6.0, SWD 플래싱, 하드웨어 STO를 통합한 시스템 마스터 블루프린트.",
      "hw.cap.hub": "PelvicHub-8L 중앙 전원, STO 래치, STM32H7, LAN9252 및 듀얼 TMP117 피부 온도 인터록.",
      "hw.cap.ring": "JointRing-6L 6층 중공축 FOC 드라이버 링과 MOSFET 및 고정자 권선 NTC 채널.",
      "hw.cap.lite": "GaitLite-4L 일상 보행보조용 듀얼 모터드라이버 및 피부 보호 통합 메인보드.",
      "hw.cap.case": "백팩 케이스 배기 방열, 방수 IO 포트, USB-C PD 충전 및 저장장치 공간 재설계.",
      "hw.cap.ctrlroom": "무부하 실시간 관제(CAN-FD 스니퍼, LAN9252 DMA, RTT, microSD) 및 6노드 Cauer 모터 열 곡선.",
      "hw.cap.clocks": "Rev 4.6 공식 MCU 클럭, HSE/LSE 크리스탈 부하 커패시터 및 7종 보드 IEEE 검증 핀아웃 회로.",
      "thermal.title": "보드별 온도센서 인터록 인스펙터",
      "thermal.sub": "양산 PCB를 선택해 센서 배치, 경고 및 차단 임계치, 하드웨어 STO 인터록을 확인하세요. NTC 단선 또는 쇼트 단일 고장 시 0.25 안전 캡을 적용하며, 다중 고장 또는 피부 41.0 C 초과 시 STO를 차단합니다.",
      "th.ref": "레퍼런스",
      "th.sensor": "센서",
      "th.target": "배치 위치",
      "th.warn": "감량 시작",
      "th.trip": "차단",
      "atlas.title": "전체 엔지니어링 에셋 아틀라스",
      "atlas.sub": "모든 시뮬레이션 GIF, CAD 및 ISO 128 제작 도면, 레고 조립도, 3DP 빌드 플레이트, KiCad 회로도, 3D 케이블 배선도, 검증 대시보드, 1080p 영상 및 오프라인 HTML 데모를 저장소에서 자동 색인해 전부 보여줍니다.",
      "cat.all": "전체",
      "cat.featured": "핵심 모음",
      "cat.gifs": "시뮬레이션 GIF",
      "cat.cad": "CAD 및 ISO 도면",
      "cat.pcb": "PCB 및 회로도",
      "cat.power": "전원 및 배선",
      "cat.verify": "검증 및 방열",
      "cat.media": "영상 및 데모",
      "atlas.searchLabel": "전체 에셋 검색",
      "atlas.searchPlaceholder": "에셋 검색 (ISO, 3DP, LEGO, BMS...)",
      "atlas.empty": "일치하는 에셋이 없습니다.",
      "skills.title": "28종 풀스택 엔지니어링 스킬 탐색",
      "skills.sub": "uv 기반 순수 Python 3.12 표준 라이브러리 모듈을 5대 도메인으로 정렬했습니다. 그룹 필터 또는 키워드 검색을 사용해 보세요.",
      "grp.all": "전체 28",
      "grp.a": "제어 및 HiLO",
      "grp.b": "기구 및 CAD",
      "grp.c": "PCB 및 발열",
      "grp.d": "펌웨어 및 RF",
      "grp.e": "시뮬 및 의료",
      "skills.searchLabel": "스킬 검색",
      "skills.searchPlaceholder": "스킬 검색 (HiLO, KiCad, BLE, IEC 62304...)",
      "skills.empty": "일치하는 스킬이 없습니다.",
      "qs.title": "모든 에이전트에 빠르게 설치",
      "qs.sub": "Google Antigravity, Claude Code, OpenAI Codex 플러그인으로 설치하거나 uv로 순수 표준 라이브러리 스크립트를 직접 실행하세요.",
      "qs.copy": "복사",
      "qs.copied": "복사됨",
      "docs.title": "딥리서치 및 인증 문서 아카이브",
      "docs.sub": "모든 수식과 규제 게이트는 검증된 동료 심사 논문 및 국제 표준에 직접 추적됩니다.",
      "footer.credit": "Gait Robotics Full-Stack Suite v1.49.0. MIT License. 프론트엔드 설계 기준: google-gemini/demolab.",
      "footer.spec": "스킬 명세서",
      "footer.changelog": "변경 이력",
      "footer.disclaimer": "면책 고지: 모든 코드, CAD, PCB 설계, 열 모델 및 개인화 헤더는 연구, 시뮬레이션, 교육 및 프로토타이핑 전용입니다. 실제 임상 적용 전 공인 IEC 80601-2-78, IEC 60601-1, IEC 62133-2, IEC 62304, ISO 14971 검증 및 식약처, FDA, EU MDR 인허가가 필수입니다.",
      "lb.close": "닫기",
      "lb.prev": "이전",
      "lb.next": "다음",
      "lb.open": "원본 열기"
    }
  };

  const HERO_STAGES = {
    clinical: { kind: "img", src: "./assets/demo_wearable_clinical_rehab.gif", capKey: "stage.cap.clinical" },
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
      title: { en: "EXO-12DOF Complete-SCI Rehabilitation", ko: "EXO-12DOF 완전마비 임상 재활 외골격" },
      desc: {
        en: "Full-load 100 kg patient platform built around 12 hollow-shaft QDD joints, dual-source 48 V LiFePO4 power, 17 synchronized PCBs, and ASME V&V 40 verification.",
        ko: "12개 중공축 QDD 관절, 48 V LiFePO4 이중 전원, 17개 동기화 PCB 및 ASME V&V 40 검증으로 설계된 100 kg 환자용 임상 재활 플랫폼입니다."
      },
      specs: {
        en: [
          ["Actuation", "12-DOF hollow-shaft QDD"],
          ["Power bus", "48 V 15S4P LiFePO4"],
          ["Electronics", "17 PCBs, 15x IMU"],
          ["V&V gate", "21/21 stages, 16/16 VV40"]
        ],
        ko: [
          ["구동기", "12-DOF 중공축 QDD"],
          ["전원 버스", "48 V 15S4P LiFePO4"],
          ["전장 구성", "17 PCB, 15x IMU"],
          ["검증 게이트", "21/21 단계, 16/16 VV40"]
        ]
      },
      views: {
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
        { href: "./demos/gait_simulator.html", en: "Open offline HTML5 gait simulator", ko: "오프라인 HTML5 보행 시뮬레이터 열기" },
        { href: "./demos/exo12dof_qdd_cutaway.html", en: "Open interactive QDD cutaway viewer", ko: "인터랙티브 QDD 컷어웨이 뷰어 열기" }
      ]
    },
    gaitlite: {
      title: { en: "GaitLite-W1 Daily Wearable Hip Robot", ko: "GaitLite-W1 일상 보행보조 고관절 로봇" },
      desc: {
        en: "Non-weight-bearing 2.44 kg daily walking assistant featuring bilateral hip QDD actuators, 6S smart BMS, BLE 6.0 mobile control, and injection-mold DFM.",
        ko: "양측 고관절 QDD 구동기, 6S 스마트 BMS, BLE 6.0 모바일 제어 및 사출 금형 DFM을 반영한 2.44 kg 비체중지지 일상 보행보조 로봇입니다."
      },
      specs: {
        en: [
          ["System mass", "2.44 kg total"],
          ["Power bus", "21.6 V 6S smart BMS"],
          ["Acoustic target", "Under 50 dBA"],
          ["V&V gate", "23/23 stages, 16/16 VV40"]
        ],
        ko: [
          ["시스템 질량", "총 2.44 kg"],
          ["전원 버스", "21.6 V 6S 스마트 BMS"],
          ["소음 목표", "50 dBA 이하"],
          ["검증 게이트", "23/23 단계, 16/16 VV40"]
        ]
      },
      views: {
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
        { href: "./demos/gaitlite_w1_cutaway.html", en: "Open interactive GaitLite-W1 cutaway", ko: "인터랙티브 GaitLite-W1 컷어웨이 열기" },
        { href: "./demos/gait_simulator.html", en: "Open offline HTML5 gait simulator", ko: "오프라인 HTML5 보행 시뮬레이터 열기" }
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
      id: "c99hil",
      label: { en: "MuJoCo × C99 HIL", ko: "MuJoCo × C99 HIL" },
      src: "./assets/demo_mujoco_c99_real_hil_closed_loop.gif",
      title: { en: "Closed-loop MuJoCo 4.2.0 × C99 firmware HIL", ko: "실제 MuJoCo 4.2.0 × ISO C99 펌웨어 HIL 폐루프" },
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

  // Curated catalog covering ALL 109 media assets + 3 standalone offline HTML demos (112 items).
  // Any additional image/GIF/video added to assets/ later is auto-included via window.__ASSETS_MANIFEST__.
  const CURATED_ATLAS_ITEMS = [
    // Videos & Standalone Offline HTML Demos (5)
    { cat: "media", featured: true, kind: "video", src: "./assets/videos/gait-robotics-skills-x-highlight-60s.mp4", thumb: "./assets/system_master_blueprint.png", vtt: "./assets/videos/gait-robotics-skills-x-highlight-60s.vtt", title: { en: "60s Launch Highlight Video (1080p)", ko: "60초 런치 하이라이트 영상 (1080p)" }, meta: { en: "MP4 + WebVTT subtitles | 58.9 s", ko: "MP4 + 영문 WebVTT 자막 | 58.9초" } },
    { cat: "media", featured: true, kind: "video", src: "./assets/videos/gait-robotics-skills-showcase.mp4", thumb: "./assets/exo_all_boards_3d_gallery.png", vtt: "./assets/videos/gait-robotics-skills-showcase.vtt", title: { en: "Full Keynote Walkthrough Video (1080p)", ko: "전체 키노트 워크스루 영상 (1080p)" }, meta: { en: "MP4 + WebVTT subtitles | 144.6 s", ko: "MP4 + 영문 WebVTT 자막 | 144.6초" } },
    { cat: "media", featured: false, kind: "demo", href: "./demos/gait_simulator.html", thumb: "./assets/demo_mujoco_3d_sim.gif", title: { en: "Offline HTML5 Gait Simulator", ko: "오프라인 HTML5 보행 시뮬레이터" }, meta: { en: "Interactive 4-canvas real-time demo", ko: "인터랙티브 4-캔버스 실시간 데모" } },
    { cat: "media", featured: false, kind: "demo", href: "./demos/exo12dof_qdd_cutaway.html", thumb: "./assets/illustrate_exo12dof_qdd_cutaway.png", title: { en: "EXO-12DOF QDD Cutaway Viewer", ko: "EXO-12DOF QDD 컷어웨이 뷰어" }, meta: { en: "Interactive standalone 3D HTML demo", ko: "독립 실행형 3D HTML 데모" } },
    { cat: "media", featured: false, kind: "demo", href: "./demos/gaitlite_w1_cutaway.html", thumb: "./assets/illustrate_gaitlite_w1_cutaway.png", title: { en: "GaitLite-W1 Cutaway Viewer", ko: "GaitLite-W1 컷어웨이 뷰어" }, meta: { en: "Interactive standalone 3D HTML demo", ko: "독립 실행형 3D HTML 데모" } },

    // Simulations & GIFs (26)
    { cat: "gifs", featured: true, src: "./assets/demo_wearable_clinical_rehab.gif", title: { en: "12-DOF Clinical Rehab Exoskeleton", ko: "12-DOF 임상 재활 외골격" }, meta: "GIF | Spotter therapists and BWS" },
    { cat: "gifs", featured: true, src: "./assets/demo_hmi_3mode_operator_control.gif", title: { en: "500 Hz 3-Mode HMI Operator Control", ko: "500 Hz 3모드 HMI 운용자 제어" }, meta: "GIF | PT panel, BLE remote, CrutchUI-2L" },
    { cat: "gifs", featured: true, src: "./assets/demo_mujoco_c99_real_hil_closed_loop.gif", title: { en: "MuJoCo 4.2.0 × C99 HIL Closed Loop", ko: "MuJoCo 4.2.0 × C99 HIL 폐루프" }, meta: "GIF | Live zero-heap C99 firmware loop" },
    { cat: "gifs", featured: true, src: "./assets/demo_myosuite_80muscle_cosim.gif", title: { en: "MyoSuite 80-Muscle Clothed Twin", ko: "MyoSuite 80-근육 착의 트윈" }, meta: "GIF | X-ray muscle cutaway co-sim" },
    { cat: "gifs", featured: true, src: "./assets/demo_gaitlite_w1_mujoco_before_after.gif", title: { en: "GaitLite-W1 MuJoCo Before vs After", ko: "GaitLite-W1 MuJoCo 착용 전후 비교" }, meta: "GIF | 2.44 kg bilateral hip assist" },
    { cat: "gifs", featured: true, src: "./assets/demo_incomplete_sci_and_cp_crouch_before_after.gif", title: { en: "Incomplete SCI & CP Crouch Before/After", ko: "불완전 SCI 및 CP 웅크림 전후 비교" }, meta: "GIF | AAN knee extension recovery" },
    { cat: "gifs", featured: true, src: "./assets/demo_myosuite_80m_stroke_hemiplegia.gif", title: { en: "MyoSuite 80M: Stroke Hemiplegia", ko: "MyoSuite 80근육: 뇌졸중 편마비" }, meta: "GIF | Bilateral asymmetry reduction" },
    { cat: "gifs", featured: true, src: "./assets/demo_myosuite_80m_cp_crouch.gif", title: { en: "MyoSuite 80M: CP Crouch Gait", ko: "MyoSuite 80근육: CP 웅크림 보행" }, meta: "GIF | Extensor unloading twin" },
    { cat: "gifs", featured: true, src: "./assets/demo_myosuite_80m_parkinsons_fog.gif", title: { en: "MyoSuite 80M: Parkinson's FOG", ko: "MyoSuite 80근육: 파킨슨 동결보행" }, meta: "GIF | Rhythmic hip cueing" },
    { cat: "gifs", featured: true, src: "./assets/demo_myosuite_80m_sarcopenia_footdrop.gif", title: { en: "MyoSuite 80M: Sarcopenia & Foot-Drop", ko: "MyoSuite 80근육: 근감소증·족하수" }, meta: "GIF | Ankle DF assist and MTC" },
    { cat: "gifs", featured: true, src: "./assets/demo_lightweight_daily_hip_robot.gif", title: { en: "GaitLite-W1 Daily Hip Wearable", ko: "GaitLite-W1 일상 고관절 로봇" }, meta: "GIF | 2.44 kg walking assist" },
    { cat: "gifs", featured: true, src: "./assets/demo_motor_driver_mujoco_pendulum_force.gif", title: { en: "Motor Driver MuJoCo Pendulum Force", ko: "모터드라이버 MuJoCo 진자 외력 테스트" }, meta: "GIF | Live driver force response" },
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
    { cat: "gifs", featured: false, src: "./assets/demo_circuit_pcb_artwork.gif", title: "17-PCB KiCad Artwork Tour", meta: "GIF | Multi-layer A* routing" },
    { cat: "gifs", featured: false, src: "./assets/demo_per_board_circuits.gif", title: "Per-Board Circuit Close-Up", meta: "GIF | Hub, ring, GRF, crutch" },
    { cat: "gifs", featured: false, src: "./assets/demo_hardware_enclosure_cad.gif", title: "Hardware Enclosure Exploded CAD", meta: "GIF | Housing bosses and seals" },
    { cat: "gifs", featured: false, src: "./assets/demo_leg_joint_adjuster_detail.gif", title: "Telescopic Leg Length Adjuster", meta: "GIF | Tool-free sizing mechanism" },
    { cat: "gifs", featured: false, src: "./assets/demo_wearable_sizing_enclosure_cad.gif", title: "Wearable Sizing Enclosure CAD", meta: "GIF | Multi-height anthropometry" },

    // CAD, ISO Drawings, LEGO Manuals, 3DP Plates & Assembly (38)
    { cat: "cad", featured: true, contain: true, src: "./assets/EXO12DOF_LEGO_Manual_Preview.png", title: { en: "EXO-12DOF Step-by-Step LEGO Manual", ko: "EXO-12DOF 레고 스타일 조립 설명서" }, meta: "PNG | Visual assembly manual preview" },
    { cat: "cad", featured: true, contain: true, src: "./assets/GaitLite_W1_LEGO_Manual_Preview.png", title: { en: "GaitLite-W1 Step-by-Step LEGO Manual", ko: "GaitLite-W1 레고 스타일 조립 설명서" }, meta: "PNG | Visual assembly manual preview" },
    { cat: "cad", featured: true, contain: true, src: "./assets/EXO_AllParts_3DP_BuildPlates.png", title: "EXO-12DOF 3DP Build Plates", meta: "250 mm multi-plate watertight STLs" },
    { cat: "cad", featured: true, contain: true, src: "./assets/GW1_AllParts_3DP_BuildPlates.png", title: "GaitLite-W1 3DP Build Plates", meta: "100% non-COTS printable parts" },
    { cat: "cad", featured: true, src: "./assets/EXO_GW1_Backpack_Case_Thermal_IO_Redesign.png", title: "Backpack Case Thermal and I/O", meta: "Ports, USB-C PD, exhaust, storage" },
    { cat: "cad", featured: false, src: "./assets/illustrate_exo12dof_qdd_cutaway.png", title: "EXO-12DOF QDD Cutaway Render", meta: "Labeled exploded actuator cutaway" },
    { cat: "cad", featured: false, src: "./assets/illustrate_gaitlite_w1_cutaway.png", title: "GaitLite-W1 Cutaway Render", meta: "Labeled wearable assembly cutaway" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_iso_sheet1_pelvis.png", title: "EXO ISO Sheet 1: Pelvis Frame", meta: "OpenCASCADE HLR technical sheet" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_iso_sheet3_legs.png", title: "EXO ISO Sheet 3: Leg Assembly", meta: "Thigh/shank linkages and sections" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_iso_sheet4_afo.png", title: "EXO ISO Sheet 4: AFO and Foot", meta: "Ankle rocker and sole dimensions" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_iso_sheet5_motor_gears.png", title: "EXO ISO Sheet 5: Motor and Gears", meta: "Planetary stage tolerances" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_iso_sheet6_bearings_fasteners.png", title: "EXO ISO Sheet 6: Bearings and Bolts", meta: "Crossed-roller and M5 callouts" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_iso_qdd_drawing.png", title: "EXO QDD Actuator ISO Drawing", meta: "Section view and bore fits" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_fab01_pelvis_qdd_parts.png", title: "EXO FAB-01: Pelvis and QDD Parts", meta: "CNC part fabrication sheet" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_fab02_leg_frame_parts.png", title: "EXO FAB-02: Leg Frame Parts", meta: "Structural link fabrication sheet" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_fab03_foot_cuff_mold_parts.png", title: "EXO FAB-03: Foot and Cuff Molds", meta: "Injection-mold part sheet" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_cover_exploded_drawing.png", title: "EXO Outer Cover Exploded View", meta: "Shell panels and seal fasteners" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_length_adjuster_detail_drawing.png", title: "EXO Length Adjuster Detail", meta: "Detent pin sizing tolerance" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_modular_assembly_diagrams.png", title: "EXO Modular Assembly Diagrams", meta: "Factory sub-assembly sequence" },
    { cat: "cad", featured: false, contain: true, src: "./assets/exo12dof_motor_frame_coupling_assembly.png", title: "EXO Motor-Frame Coupling SOP", meta: "Torque and Loctite guide" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_iso_sheet1_ga.png", title: "GaitLite ISO Sheet 1: GA", meta: "General arrangement drawing" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_iso_sheet2_sections.png", title: "GaitLite ISO Sheet 2: Sections", meta: "Cross-sectional packaging" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_iso_sheet3_parts.png", title: "GaitLite ISO Sheet 3: Parts", meta: "Individual part callouts" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_iso_sheet4_exploded.png", title: "GaitLite ISO Sheet 4: Exploded", meta: "Complete assembly stack" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_iso_sheet5_motor_gears.png", title: "GaitLite ISO Sheet 5: Motor Gears", meta: "Compact hip reducer detail" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_iso_sheet6_bearings_fasteners.png", title: "GaitLite ISO Sheet 6: Fasteners", meta: "Bearing seats and screws" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_fab01_spine_wings_qdd_parts.png", title: "GaitLite FAB-01: Spine and QDD", meta: "Machined spine and wings" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_fab02_leg_arm_mold_parts.png", title: "GaitLite FAB-02: Leg and Cuff Molds", meta: "Drafted injection parts" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_leg_frame_assembly_drawing.png", title: "GaitLite Leg Frame Assembly", meta: "Rev 4.0 arm and cuff fit" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_length_adjuster_detail_drawing.png", title: "GaitLite Length Adjuster Detail", meta: "Waist and thigh sizing" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_modular_assembly_diagrams.png", title: "GaitLite Modular Assembly", meta: "Line assembly workflow" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_motor_frame_coupling_assembly.png", title: "GaitLite Motor-Frame Coupling", meta: "Threadlock and seating chart" },
    { cat: "cad", featured: false, contain: true, src: "./assets/gaitlite_mold_and_3dp_dfm.png", title: "GaitLite Mold and 3DP DFM", meta: "Draft angles and wall checks" },
    { cat: "cad", featured: false, contain: true, src: "./assets/hardware_frame_drawings_and_bom.png", title: "Hardware Frame Drawings and BOM", meta: "Structural mass and part list" },
    { cat: "cad", featured: false, contain: true, src: "./assets/lightweight_hip_cad_blueprint.png", title: "Lightweight Hip CAD Blueprint", meta: "Orthographic wearable outline" },
    { cat: "cad", featured: false, contain: true, src: "./assets/lightweight_hip_manufacturing_drawings.png", title: "Lightweight Hip Mfg Drawings", meta: "Fabrication sheet pack" },
    { cat: "cad", featured: false, contain: true, src: "./assets/parts_assembly_guide_overview.png", title: "ISO 13485 Assembly Guide Map", meta: "Step-by-step factory overview" },
    { cat: "cad", featured: false, contain: true, src: "./assets/product_industrial_design_covers.png", title: "Industrial Design Outer Covers", meta: "Ergonomic patient shell concepts" },

    // PCB, Schematics & Studio Renders (14)
    { cat: "pcb", featured: true, src: "./assets/exo_all_boards_3d_gallery.png", title: "All Exoskeleton PCBs 3D Gallery", meta: "Matte black ENIG family view" },
    { cat: "pcb", featured: true, src: "./assets/exo_pelvic_hub_8l_kelvin_studio-hero.png", title: "PelvicHub-8L Studio Hero", meta: "8-layer central control board" },
    { cat: "pcb", featured: false, src: "./assets/exo_pelvic_hub_8l_kelvin_studio.png", title: "PelvicHub-8L Studio Orthographic", meta: "Kelvin raytraced board render" },
    { cat: "pcb", featured: false, src: "./assets/exo_joint_ring_6l_kelvin_studio-hero.png", title: "JointRing-6L Studio Hero", meta: "OD94 / ID26 annular FOC ring" },
    { cat: "pcb", featured: false, src: "./assets/exo_joint_ring_6l_kelvin_studio.png", title: "JointRing-6L Studio Orthographic", meta: "6-layer 2oz/1oz hybrid copper" },
    { cat: "pcb", featured: false, src: "./assets/gaitlite_pcb_kelvin_studio-hero.png", title: "GaitLite-4L Studio Hero", meta: "Dual hip driver wearable board" },
    { cat: "pcb", featured: false, src: "./assets/gaitlite_pcb_kelvin_studio.png", title: "GaitLite-4L Studio Orthographic", meta: "235 footprints, 0 DRC errors" },
    { cat: "pcb", featured: false, src: "./assets/gaitlite_pcb_imu_macro.png", title: "GaitLite IMU Macro Render", meta: "ICM-42688-P routing close-up" },
    { cat: "pcb", featured: false, contain: true, src: "./assets/mcu_clock_crystal_circuits_rev46.png", title: { en: "Rev 4.6 Official MCU Clock & Crystals", ko: "Rev 4.6 공식 MCU 클럭·크리스탈 회로" }, meta: "HSE/LSE load caps and IEEE pinouts" },
    { cat: "pcb", featured: false, contain: true, src: "./assets/pcb_layer_by_layer_breakdown.png", title: "20-Layer Copper Breakdown", meta: "F.Cu to B.Cu across 4 boards" },
    { cat: "pcb", featured: false, contain: true, src: "./assets/exo12dof_4board_schematics.png", title: "EXO 4-Board KiCad Schematics", meta: "Hub, ring, GRF, and crutch UI" },
    { cat: "pcb", featured: false, contain: true, src: "./assets/gaitlite_4l_schematic.png", title: "GaitLite-4L KiCad Schematic", meta: "1:1 parity with PCB netlist" },
    { cat: "pcb", featured: false, contain: true, src: "./assets/lightweight_hip_pcb_artwork.png", title: "Lightweight Hip PCB Artwork", meta: "Compact dual-driver floorplan" },
    { cat: "pcb", featured: false, contain: true, src: "./assets/pcb_in_enclosure_assembly_drawings.png", title: "PCB-in-Enclosure Fit Drawings", meta: "Standoff and connector alignment" },

    // Power, BMS, 3D Cable Maps, Harness, HMI, Comm SI & SWD (14)
    { cat: "power", featured: true, contain: true, src: "./assets/EXO_Robot_3D_Voltage_Current_Cable_Map.png", title: "EXO 3D Voltage and Cable Map", meta: "Full-robot power routing overlay" },
    { cat: "power", featured: true, contain: true, src: "./assets/GW1_Robot_3D_Voltage_Current_Cable_Map.png", title: "GaitLite 3D Voltage Cable Map", meta: "6S power and joint cable overlay" },
    { cat: "power", featured: false, contain: true, src: "./assets/system_master_blueprint.png", title: "System Master Blueprint", meta: "17 PCBs, dual power, 15 IMUs" },
    { cat: "power", featured: false, contain: true, src: "./assets/exo_hmi_remote_buttons_sheet.png", title: { en: "EXO-12DOF HMI & Remote Button Map", ko: "EXO-12DOF HMI 및 리모컨 버튼맵" }, meta: "Rear PT panel, remote, CrutchUI-2L" },
    { cat: "power", featured: false, contain: true, src: "./assets/gw1_hmi_remote_buttons_sheet.png", title: { en: "GaitLite-W1 HMI & Remote Button Map", ko: "GaitLite-W1 HMI 및 리모컨 버튼맵" }, meta: "Daily wearable UX and E-Stop layout" },
    { cat: "power", featured: false, contain: true, src: "./assets/exo12dof_system_power_tree_voltage_flow.png", title: "EXO-12DOF 8-Rail Power Tree", meta: "Voltage flow and current budget" },
    { cat: "power", featured: false, contain: true, src: "./assets/gaitlite_system_power_tree_voltage_flow.png", title: "GaitLite-W1 6-Rail Power Tree", meta: "21.6 V bus and regulator drops" },
    { cat: "power", featured: false, contain: true, src: "./assets/battery_bms_charger_architecture.png", title: "Battery, BMS and Charger Arch", meta: "15S4P LiFePO4 and 2xMOPP" },
    { cat: "power", featured: false, contain: true, src: "./assets/bms_charger_schematics.png", title: "BMS and Charger Schematics", meta: "BQ76952, BQ25756, precharge" },
    { cat: "power", featured: false, contain: true, src: "./assets/exo12dof_cable_harness_assembly.png", title: "EXO Cable Harness Nailboard", meta: "AWG cutlists and keyed plugs" },
    { cat: "power", featured: false, contain: true, src: "./assets/gaitlite_cable_harness_assembly.png", title: "GaitLite Harness Nailboard", meta: "Flex bend radius and pinouts" },
    { cat: "power", featured: false, contain: true, src: "./assets/electrical_harness_and_comm_architecture.png", title: "Harness and Comm Bus Arch", meta: "3-zone EMI cable separation" },
    { cat: "power", featured: false, contain: true, src: "./assets/comm_bus_oscilloscope_si_guide.png", title: "Comm Bus Oscilloscope SI Guide", meta: "CAN-FD, RS-422, EtherCAT eye" },
    { cat: "power", featured: false, contain: true, src: "./assets/swd_firmware_flashing_map.png", title: "16x TC2030 SWD Flashing Map", meta: "Joint and hub pogo-pin map" },

    // Verification, Algorithms, Control Room, Thermal & EMC-KC (15)
    { cat: "verify", featured: true, contain: true, src: "./assets/unified_control_room_and_motor_thermal.png", title: { en: "Unified Control Room & Motor Thermal", ko: "통합 실시간 관제실 및 모터 열 곡선" }, meta: "CAN-FD sniffer, LAN9252 DMA, Cauer 6-node" },
    { cat: "verify", featured: true, contain: true, src: "./assets/software_algorithms_8panel_sim_overview.png", title: { en: "8-Panel Control Algorithms Overview", ko: "8-패널 제어 알고리즘 시뮬레이션 총람" }, meta: "CTC, DOB, ESO, HZD, HOCBF, AAN" },
    { cat: "verify", featured: true, contain: true, src: "./assets/myosuite_80muscle_all_disorders_dashboard.png", title: { en: "MyoSuite 80M All-Disorders Dashboard", ko: "MyoSuite 80근육 전 질환 검증 대시보드" }, meta: "Stroke, CP, FOG, sarcopenia comparison" },
    { cat: "verify", featured: false, contain: true, src: "./assets/motor_driver_verification_dashboard.png", title: { en: "Motor Driver Verification Dashboard", ko: "모터드라이버 검증 대시보드" }, meta: "PNG | Driver response & torque plots" },
    { cat: "verify", featured: false, contain: true, src: "./assets/motor_driver_mujoco_keyframe.png", title: { en: "Motor Driver MuJoCo Keyframe", ko: "모터드라이버 MuJoCo 키프레임" }, meta: "PNG | Pendulum force test frame" },
    { cat: "verify", featured: false, contain: true, src: "./assets/myosuite_80muscle_cosim_verification.png", title: "MyoSuite 16-Gate Verification", meta: "80-muscle twin telemetry plots" },
    { cat: "verify", featured: false, contain: true, src: "./assets/anatomical_musculoskeletal_phri_verification.png", title: "Musculoskeletal pHRI Dashboard", meta: "ICR slider vs rigid knee stress" },
    { cat: "verify", featured: false, contain: true, src: "./assets/disorder_and_anthropometry_verification.png", title: "Disorder and Height Verification", meta: "155 / 175 / 195 cm adaptation" },
    { cat: "verify", featured: false, contain: true, src: "./assets/clinical_field_compensations_verification.png", title: "Clinical Field Dashboard", meta: "BWS, drag, Trendelenburg plots" },
    { cat: "verify", featured: false, contain: true, src: "./assets/coronal_sway_field_stress_matrix.png", title: "3-Tier Coronal Stress Matrix", meta: "8 perturbation scenarios" },
    { cat: "verify", featured: false, contain: true, src: "./assets/motor_voltage_current_torque_135kg.png", title: "135 kg 12-Joint Motor Report", meta: "Voltage, current, torque bounds" },
    { cat: "verify", featured: false, contain: true, src: "./assets/multidisciplinary_ergo_coronal_audit.png", title: "Multidisciplinary Ergo Audit", meta: "Comfort and balance margins" },
    { cat: "verify", featured: false, contain: true, src: "./assets/structural_fracture_fatigue_audit.png", title: "Structural Fatigue Audit", meta: "Goodman 10^7 cycle safety" },
    { cat: "verify", featured: false, contain: true, src: "./assets/thermal_and_extreme_stress_simulation.png", title: "6-Scenario Extreme Thermal Sim", meta: "Stall, hot ambient, regen dump" },
    { cat: "verify", featured: false, contain: true, src: "./assets/airflow_cfd_heatsink_simulation.png", title: "Heatsink Duct and CFD Plots", meta: "Fan P-Q vs fin resistance" },
    { cat: "verify", featured: false, contain: true, src: "./assets/regen_emi_and_swing_sts_analysis.png", title: "Regen EMI and Swing-STS Curves", meta: "Brake chopper and surge limits" },
    { cat: "verify", featured: false, contain: true, src: "./assets/emc_kc_global_certification_guide.png", title: "Global EMC, KC, FCC, CE Guide", meta: "5-region shielding and SAR map" }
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
      sensors: [
        ["RT_BRD", "NTC 10k 0402 (B=3950)", "Near INA333 amplifier", "60.0 C", "75.0 C"]
      ]
    },
    {
      id: "CrutchUI-2L",
      name: "GaitExo-CrutchUI-2L",
      meta: { en: "EXO-12DOF | Qty 2 | Forearm crutch handle UI", ko: "EXO-12DOF | 2개 | 목발 손잡이 UI 보드" },
      interlock: { en: "Interlock: IEC 60601-1 hand contact warning and LED alert", ko: "인터록: IEC 60601-1 손 접촉 온도 경고 및 LED 표시" },
      sensors: [
        ["RT_BRD", "NTC 10k 0402 (B=3950)", "Handle grip inner wall", "39.5 C", "41.0 C"]
      ]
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

  const GROUP_LABELS = {
    A: { en: "Control and HiLO", ko: "제어 및 HiLO" },
    B: { en: "Mechanics and CAD", ko: "기구 및 CAD" },
    C: { en: "PCB and thermal", ko: "PCB 및 발열" },
    D: { en: "Firmware and RF", ko: "펌웨어 및 RF" },
    E: { en: "Sim and medical", ko: "시뮬 및 의료" }
  };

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

  // Build manifest lookup map for 100% automatic asset coverage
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
    if (/(iso|fab|cad|3dp|lego|assembly|cover|mold|cutaway|drawings)/.test(low)) return "cad";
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
      if (manifestMap.size && !manifestMap.has(item.src)) {
        return;
      }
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
    view: "cutaway",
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
    if (cta) {
      cta.textContent = t("hero.ctaTpl", { n: ATLAS_ITEMS.length });
    }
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
    const r = ROBOTS[state.robot];
    const rKey = state.robot === "exo" ? "exo" : "gaitlite";
    const img = document.getElementById("robotMainImg");
    img.src = r.views[state.view];
    img.alt = t(`robot.${rKey}.title`);
    document.getElementById("robotTitle").textContent = t(`robot.${rKey}.title`);
    document.getElementById("robotDesc").textContent = t(`robot.${rKey}.desc`);

    const specKeys = rKey === "exo"
      ? ["spec.actuation", "spec.power", "spec.electronics", "spec.vv"]
      : ["spec.mass", "spec.power", "spec.acoustic", "spec.vv"];
    const dl = document.getElementById("robotSpecs");
    dl.innerHTML = "";
    r.specs.en.forEach(([_k, v], i) => {
      const wrap = document.createElement("div");
      const dt = document.createElement("dt");
      dt.textContent = t(specKeys[i]);
      const dd = document.createElement("dd");
      dd.textContent = state.lang === "ko" ? r.specs.ko[i][1] : v;
      wrap.append(dt, dd);
      dl.appendChild(wrap);
    });

    const links = document.getElementById("robotDemoLinks");
    links.innerHTML = "";
    const demoKeys = rKey === "exo"
      ? ["robot.demo.sim", "robot.demo.exoCutaway"]
      : ["robot.demo.gw1Cutaway", "robot.demo.sim"];
    r.demos.forEach((d, i) => {
      const a = document.createElement("a");
      a.href = d.href;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = t(demoKeys[i]);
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
    document.getElementById("thermalBoardMeta").textContent = board.meta[state.lang];
    document.getElementById("thermalInterlock").textContent = board.interlock[state.lang];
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
        const metaText = item.sizeKb ? `${loc(item.meta)} · ${formatSize(item.sizeKb)}` : loc(item.meta);
        if (item.kind === "demo") {
          const a = document.createElement("a");
          a.className = "atlas-card";
          a.href = item.href;
          a.target = "_blank";
          a.rel = "noopener noreferrer";
          const thumbWrap = document.createElement("div");
          thumbWrap.className = "atlas-thumb" + (item.contain ? " is-contain" : "");
          const img = document.createElement("img");
          img.src = item.thumb;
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
          const t = document.createElement("span");
          t.className = "atlas-title";
          t.textContent = loc(item.title);
          const m = document.createElement("span");
          m.className = "atlas-meta";
          m.textContent = metaText;
          body.append(t, m);
          a.append(thumbWrap, body);
          grid.appendChild(a);
          return;
        }

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "atlas-card";
        btn.addEventListener("click", () => {
          openLightbox(lightboxEligible, lightboxEligible.indexOf(item));
        });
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
        const t = document.createElement("span");
        t.className = "atlas-title";
        t.textContent = loc(item.title);
        const m = document.createElement("span");
        m.className = "atlas-meta";
        m.textContent = metaText;
        body.append(t, m);
        btn.append(thumbWrap, body);
        grid.appendChild(btn);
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
    const metaText = item.sizeKb ? `${loc(item.meta)} · ${formatSize(item.sizeKb)}` : loc(item.meta);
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

    if (!dialog.open) {
      dialog.showModal();
    }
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
    document.getElementById("installCmd").textContent = INSTALL_CMDS[state.platform];
    setActive(document.getElementById("platformTabs"), "data-platform", state.platform);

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
    const r = ROBOTS[state.robot];
    const src = r.views[state.view];
    const found = ATLAS_ITEMS.find((x) => x.src === src);
    openLightbox([found || { src, title: r.title, meta: state.view }], 0);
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

  document.querySelectorAll("#platformTabs .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.platform = btn.getAttribute("data-platform");
      renderInstallAndDocs();
    });
  });

  document.getElementById("copyCmdBtn").addEventListener("click", async () => {
    const btn = document.getElementById("copyCmdBtn");
    try {
      await navigator.clipboard.writeText(INSTALL_CMDS[state.platform]);
      btn.textContent = t("qs.copied");
      setTimeout(() => {
        btn.textContent = t("qs.copy");
      }, 1500);
    } catch (_err) {
      btn.textContent = t("qs.copy");
    }
  });

  const header = document.getElementById("siteHeader");
  function syncHeader() {
    header.classList.toggle("is-scrolled", window.scrollY > 24);
  }
  window.addEventListener("scroll", syncHeader, { passive: true });
  syncHeader();

  renderAll();
})();
