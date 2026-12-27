# 19. 의료기기 소프트웨어 형상관리(SCM) 및 수명주기 규격 심층 가이드 (IEC 62304 · IEEE 828 · MFDS · FDA 2023 · EU MDR)

> **요약:** 본 문서는 보행재활·착용형 외골격 로봇의 의료기기 인허가를 위해 필수적인 **소프트웨어 형상관리(Software Configuration Management, SCM)** 및 **수명주기 제출 문서** 체계를 국제 표준(**IEC 62304**, **IEEE 828-2012**, **ISO 13485:2016**)과 3대 규제기관(**한국 식약처 MFDS**, **미국 FDA 2023년 6월 최종 가이던스**, **유럽 EU MDR 2017/745**) 기준으로 정리한 기술 리서치 문서입니다.  
> **실행 스킬:** [gait-robot-iec62304-sw-lifecycle-cm](../skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) (Skill #26, Group E)

---

## 1. 왜 소프트웨어 형상관리가 모든 의료기기에서 필수인가?

많은 개발팀이 안전 등급이 낮으면(`Class A`) 형상관리도 생략할 수 있다고 오해하지만, **IEC 62304:2006+AMD1:2015**의 핵심 원칙은 정반대입니다.

- **Clause 8 (소프트웨어 형상관리, 8.1·8.2·8.3)** 및 **Clause 9 (소프트웨어 문제해결, 9.1–9.7)**는 **안전 등급 A, B, C 전체에 예외 없이 전면(FULL) 적용**됩니다.
- **성인 전신·하지 보행로봇(SCI/뇌졸중 치료용)**은 소프트웨어 오동작 시 낙상·골절·과토크 등 심각한 위해(Serious Injury)로 이어질 수 있으므로 기본적으로 **IEC 62304 Class C** (또는 하드웨어 독립 안전차단으로 격리된 상위 계층 B) 및 **미국 FDA Enhanced Documentation Level**이 적용됩니다.

### IEC 62304 안전 등급별(A/B/C) 적용 매트릭스

| 조항 | 프로세스 | Class A | Class B | Class C | 핵심 산출물 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **5.1–5.2** | 개발계획 / 요구사항 분석 | 필수 | 필수 | 필수 | SDP, SRS |
| **5.3** | 아키텍처 설계 & SOUP | N/A* | 필수 | **필수 (§5.3.5 격리)** | SAD, SOUP 목록 |
| **5.4** | 상세설계 | N/A | N/A | **필수** | SDS |
| **5.5** | 단위 구현 및 검증 | 5.5.1만 | 5.5.1–5.5.5 | 5.5.1–5.5.5 | 코드리뷰, 단위시험 |
| **5.6–5.7** | 통합·시스템 시험 | N/A | 필수 | 필수 | V&V 계획/보고서 |
| **5.8** | 소프트웨어 릴리즈 | 일부(5.8.1–5.8.4) | 필수 | 필수 | 릴리즈 기록서/체크섬 |
| **6.1–6.3** | 유지보수 | 필수 | 필수 | 필수 | 유지보수 계획/패치 이력 |
| **7.1–7.4** | 소프트웨어 위험관리 | N/A* | 필수 | 필수 | 위험통제 추적성 |
| **8.1–8.3** | **형상관리 (식별·변경·상태회계)** | **전면 필수** | **전면 필수** | **전면 필수** | SCMP, CI/SHA-256 대장, CR/ECO |
| **9.1–9.7** | **문제해결 (PR·경향분석·회귀검증)** | **전면 필수** | **전면 필수** | **전면 필수** | PR/CAPA, §9.6 경향분석, 미해결 결함 |

\* *Class A라도 미국 FDA(2023)·식약처(MFDS)·IEC 81001-5-1 사이버보안 심사에서는 SOUP 목록/SBOM 제출이 사실상 표준입니다.*

---

## 2. 국제 표준 핵심 요건 (IEC 62304 · IEEE 828 · ISO 13485)

### 2.1 IEC 62304 Clause 8 (형상관리)
- **§8.1 형상 식별 (Configuration Identification):** 소스코드, 헤더, 링커 스크립트, 빌드/테스트 스크립트, 컴파일러/툴체인 버전, 문서(SRS/SDS/시험성적서) 및 **SOUP**(`제품명 + 제조사 + 정확한 고정 버전`)을 고유 `CI-ID` 및 **SHA-256 해시**로 식별합니다. (`latest`, `*`, `>=`, `^`, `~` 같은 유동 버전 범위 금지)
- **§8.2 변경 통제 (Change Control):** 베이스라인 수정 시 반드시 변경요청서(**CR/ECO**)를 발행하여 **CCB(변경통제위원회)**의 기술·ISO 14971 위험성·사이버보안 영향평가 및 승인을 거치고, 구현 후 회귀 테스트로 검증합니다.
- **§8.3 형상 상태 회계 (Status Accounting):** 배포된 버전별 `CI` 목록, 포함된/보류된 `CR`/`PR`, 실제 바이너리 SHA-256 체크섬을 언제든 역추적할 수 있게 기록합니다.

### 2.2 IEC 62304 Clause 9 (문제해결)
- **§9.1–9.5:** 결함 보고(`PR`, 심각도·재현절차) → 근본원인 및 안전 영향 조사 → 유관 부서/현장 통보(`§9.3`) → Clause 8 변경관리 연계(`§9.4`) → 기록 유지 및 위험관리파일 업데이트(`§9.5`).
- **§9.6 경향 분석 (Trend Analysis):** 모듈별·심각도별·SOUP 제조사별 결함 집중도를 주기적으로 분석하여 구조적 문제를 선제 조치합니다.
- **§9.7 해결 검증 (Regression Verification):** 수정 후 회귀 시험(`Test-ID`)으로 결함 해소 및 부작용 없음을 확인해야 종결할 수 있습니다.

### 2.3 IEEE Std 828-2012 SCMP 구조 & 감사 (FCA / PCA)
1. 범위 및 거버넌스 (CCB 구성 및 독립적 QA 검증 권한)
2. 형상 식별 (명명규칙, SemVer, 베이스라인, SHA-256, SOUP)
3. 형상 통제 (Git 보호 브랜치, 서명 태그, PR 리뷰, CR/ECO 절차)
4. 형상 상태 회계 (릴리즈 매니페스트 및 이력)
5. **FCA (기능적 형상감사):** SRS/SDS 전 항목의 검증 통과 및 고아 요구사항 0건 확인
6. **PCA (물리적 형상감사):** 실제 빌드된 바이너리/문서 해시가 태그된 소스코드·툴체인과 정확히 일치함을 확인

### 2.4 ISO 13485:2016 연계 조항
- **§4.2.4 문서 관리**, **§4.2.5 기록 관리** (위변조 방지·보존기간 확보), **§7.3.9 설계·개발 변경 통제**, **§7.5.6 공정/도구 밸리데이션** (CI/빌드 도구 적격성 평가, `ISO/TR 80002-2`).

---

## 3. 3대 규제기관 제출 요건 매핑

### 3.1 한국 식약처 (MFDS — STED / KGMP)
- **소프트웨어 형상관리계획서(SCMP)** → `01_SCMP_Software_Configuration_Management_Plan.md`
- **형상항목(CI) 식별·베이스라인 해시 대장** → `02_CI_Baseline_Register.csv`
- **SOUP 목록 및 이상사례·위험성 평가서** → `03_SOUP_Inventory_and_Risk_Eval.csv` & `.md`
- **변경관리(CR/ECO) 이력** → `04_Change_Control_Request_and_Log.md`
- **문제해결보고서(PR/CAPA)·경향분석·미해결 결함 평가** → `05_Problem_Resolution_and_Unresolved_Anomalies.md`
- **양방향 추적성 매트릭스 (`위해요인 ↔ URS ↔ SRS ↔ SDS ↔ 구현 CI ↔ 검증`)** → `06_Bidirectional_Traceability_Matrix.csv`
- **빌드 재현성·릴리즈 기록서** → `07_Build_Reproducibility_and_Release_Record.md`
- **사이버보안 / SBOM** → `09_SBOM_CycloneDX.json` (`CycloneDX 1.5`)

### 3.2 미국 FDA (2023년 6월 최종 가이던스)
*Content of Premarket Submissions for Device Software Functions*는 기존 2005년의 *Level of Concern (Minor/Moderate/Major)*을 **Basic** vs. **Enhanced Documentation Level**로 개편했습니다.
- **Enhanced 필수 조건:** 위험통제 적용 **전** 소프트웨어 고장으로 사망 또는 심각한 부상 위험이 예상되는 경우 (전동 보행외골격 `21 CFR 890.3480`, Product Code `PHL`은 기본 **Enhanced**).
- **형상관리 제출 경로 (택 1):**
  - **(A) Declaration of Conformity (DoC)** to `ANSI/AAMI IEC 62304` (보완질의 대비 내부 DHF 필수 보유)
  - **(B) 직접 제출 (Enhanced CMP):** 형상 식별, 변경 이력, 소스코드 보관 통제(Git/백업/접근제어), 빌드 환경 재현성, 문제해결 및 **미해결 이상사례(안전성 영향 + 위험기반 정당화 사유)**
- **FD&C Act Section 524B:** *Cyber device*는 문서화 등급과 무관하게 **기계 판독 가능한 SBOM (`CycloneDX`/`SPDX`)** 및 취약점 대응 계획 제출 필수.

### 3.3 유럽 EU MDR 2017/745 (Annex II & MDCG 2019-11)
- **MDCG 2019-11 / Annex VIII Rule 11 & Rule 9:** 치료용 보행외골격 제어 소프트웨어는 보수적으로 **Class IIb** 적용 가능(최고 위험 규칙 우선).
- **Annex II 기술문서:** §2(UDI-DI·버전 식별), §4(GSPR 17.1–17.4 EN 62304 수명주기 및 사이버보안), §6(검증·밸리데이션 추적성).
- **사후감시(PMS/PSUR, MDR Art. 83–86):** Clause 6 유지보수 및 Clause 9.6 경향분석과 직접 연계.

---

## 4. 보행로봇 3계층 소프트웨어 격리 구조 (IEC 62304 §5.3.5)

| 계층 | 플랫폼 / 언어 | 안전 등급 | 하드웨어·프로토콜 격리 |
| :--- | :--- | :---: | :--- |
| **Layer-0 (실시간 안전제어)** | STM32H7 / AURIX (`C99`, FreeRTOS) | **Class C** | 독립 HW STO (`< 10 ms`), 외부 워치독 (`< 2 ms`), HOCBF 토크·ROM 제한, 피부 접촉 온도 `≤ 41°C` 인터록 |
| **Layer-1 (상위 보행/AI)** | Jetson Orin / ROS 2 Jazzy (`C++20`) | **Class B / C** | `CRC-16/CCITT` + 시퀀스 카운터 + 타임아웃으로 Layer-0가 범위 이탈 명령 거부 |
| **Layer-2 (무선/모바일 UI)** | ESP32-S3 / nRF5340 (`Zephyr`) + 앱 | **Class A / B** | 읽기/권고 전용, Layer-0 STO 해제·토크 한계 우회 불가 |

---

## 5. 스킬 #26 CLI 실행 워크플로우

```bash
# 1) 10개 파일 IEC 62304 / IEEE 828 / MFDS / FDA 2023 / EU MDR 패키지 + SBOM 생성
uv run python skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_sw_cm_generator.py \
  --demo --safety-class C --fda-level auto --markets all \
  --out-dir ./iec62304_sw_cm_dossier

# 2) 실제 소스 저장소(--repo-dir)의 Git 메타데이터 및 SHA-256을 포함해 생성
uv run python skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_sw_cm_generator.py \
  --device-name "GaitExo-12DOF" --version 1.0.0 --safety-class C --markets all \
  --repo-dir . --out-dir ./iec62304_sw_cm_dossier

# 3) 12개 결정론적 컴플라이언스 게이트 감사 (JSON + Markdown 리포트)
uv run python skills/gait-robot-iec62304-sw-lifecycle-cm/scripts/iec62304_cm_compliance_auditor.py \
  --dossier-dir ./iec62304_sw_cm_dossier --safety-class C --fda-level enhanced \
  --md-out ./IEC62304_AUDIT_REPORT.md
```

---

## 6. 공식 표준 및 규제 가이던스 참고문헌

1. **IEC 62304:2006+AMD1:2015** — *Medical device software — Software life cycle processes* (Clauses 5, 6, 7, 8, and 9).
2. **IEEE Std 828-2012** — *IEEE Standard for Configuration Management in Systems and Software Engineering*.
3. **ISO 13485:2016** — *Medical devices — Quality management systems — Requirements for regulatory purposes* (§4.2.4, §4.2.5, §7.3.9, §7.5.6).
4. **ISO 14971:2019** — *Medical devices — Application of risk management to medical devices*.
5. **ISO/TR 80002-2:2017** — *Medical device software — Part 2: Validation of software for medical device quality systems*.
6. **IEC 81001-5-1:2021** — *Health software and health IT systems safety, effectiveness and security — Part 5-1: Security — Activities in the product life cycle*.
7. **US FDA (June 2023 Final Guidance)** — *Content of Premarket Submissions for Device Software Functions* (Basic vs. Enhanced Documentation Level).
8. **US FD&C Act Section 524B (2023)** — *Ensuring Cybersecurity of Devices* (SBOM requirement for cyber devices).
9. **EU MDR (EU) 2017/745** — Annex II (Technical Documentation), Annex VIII Rule 9 & Rule 11, GSPR 17.1–17.4.
10. **MDCG 2019-11** — *Guidance on Qualification and Classification of Software in Regulation (EU) 2017/745 and (EU) 2017/746*.
11. **식품의약품안전처 (MFDS)** — *의료기기 소프트웨어 허가·심사 가이드라인*, *의료기기 국제표준화기술문서(STED) 작성 해설서*, 및 *의료기기 제조 및 품질관리 기준(KGMP)*.
12. **CycloneDX v1.5 Specification (OWASP / ECMA-424)** — Machine-readable Software Bill of Materials (SBOM) schema.

> **면책 고지:** 본 문서와 자동화 스크립트는 엔지니어링 준비 및 사전 점검 템플릿 생성 목적이며, 법률/인허가 자문이나 인증 기관·공인시험소·식약처/FDA/Notified Body 심사를 대체하지 않습니다.
