# 01. 보행 로봇용 3계층 AI / LLM 안전 분리 아키텍처

보행장애·완전마비 환자를 착용시키는 로봇 소프트웨어에서는 **LLM의 비결정적 지연·환각(hallucination)**이 모터 토크에 직접 닿는 것을 **구조적으로 원천 차단**해야 합니다. 본 문서는 안전성과 지능화를 동시에 확보하는 **3계층 분리 아키텍처**를 정의합니다.

---

## 1. 3계층 역할 분리 (Hard-RT / Edge AI / Supervisory LLM)

```text
[Layer 2: Supervisory LLM / VLM — 0.1~1 Hz / Offline]
   • 치료사·환자 음성 코파일럿 (한국어/영어 자연어 → 제한된 JSON Tool Call)
   • 세션 종료 후 임상 SOAP 리포트 자동 초안 (검증된 수치 JSON 기반 Grounding)
   • 네트워크/모델 장애 시 보행 중단 없음 (Fail-Independent)
                         │  (Deterministic Guardrail: 허용목록·변화폭·권한·인젝션 검사)
                         ▼
[Layer 1: Edge AI & RL — 20~200 Hz]
   • TCN / Tiny Transformer: 보행 의도·파킨슨 FOG 전조(0.5~1.0 s 전) 예측
   • RGB-D 비전 지형 선행 인식: 1~2보 앞 계단/경사/연석 분류 → C1 블렌딩 트리거
   • Sim-to-Real RL 정책(Luo 2024 Nature) & HiLO(베이지안 최적화) 개인화
                         │  (목표 궤적/토크 제안 → Ames HOCBF + 안전 감독기)
                         ▼
[Layer 0: Hard-RT Deterministic Safety — 1~40 kHz (Zero AI / Zero LLM)]
   • C++20/C99 무동적할당 제어: DOB/ESO, 임피던스, Ames 2차 HOCBF
   • 토크/슬루율/ROM 클램프, <5~10 ms 워치독, 하드웨어 STO / 유지 브레이크
```

---

## 2. Fail-Independent 보장 원칙

- **LLM이 멈추거나, 응답이 5초 늦어지거나, Wi-Fi가 끊겨도** Layer 0과 Layer 1은 **어떠한 블로킹이나 토크 끊김 없이** 정상 보행을 유지해야 합니다.
- 모든 LLM 통신은 **별도 프로세스·비동기 큐(non-blocking)**로 격리하며, `Layer 0` 실시간 스레드와 뮤텍스·동적 메모리를 공유하지 않습니다.

---

## 3. 환자 개인정보 보호 (Local-First) 및 SaMD 규제 범위

- **로컬 우선(Local-First) 양자화 모델:** 환자 보행 텔레메트리·영상·음성은 외부 클라우드 전송 전 익명화하거나, 병원 내부/온디바이스 양자화 LLM(4-bit/8-bit)으로 처리해 **개인정보보호법(PIPA) / HIPAA** 리스크를 최소화합니다.
- **SaMD (Software as a Medical Device):** AI/ML 모델 업데이트가 임상 성능에 영향을 미치는 의료용 로봇은 **IEC 62304**, **ISO 14971** 및 변경 관리 계획(Change Control) 대상입니다.
- **주의:** 본 아키텍처는 **연구·교육·시뮬레이션·프로토타이핑** 기준이며, 인체 적용 전 공인 안전/규제 심사가 필수입니다.
