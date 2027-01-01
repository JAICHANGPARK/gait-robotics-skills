# 소프트웨어 특이점이 하드웨어에도 오고 있는 것 같다 (연말 개인 프로젝트 회고)

> **커버 영상 (Article Cover Video):** [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) (`960×540 · 16:9 · 55초 · H.264 MP4 · 8.3 MB`)  
> **커버 영상 대안(로봇 3종 동시 조립):** [gait_robot_trilogy_simultaneous_assembly.mp4](../samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4) (`960×540 · 16:9 · 45초 · H.264 MP4 · 3.3 MB`)  
> **정적 커버 이미지 대안(마크다운 프리뷰·썸네일용):** 아래 `TitanStride-H48` 4분할 쇼케이스 또는 텍스트 없는 단독 매크로 컷 [titanstride_h48_qdd_closeup_cycles.png](../samples/heavy-48v-gait-assist/cad/titanstride_h48_qdd_closeup_cycles.png)

![TitanStride-H48 중량급 보행 보조 로봇 커버 프리뷰](../samples/heavy-48v-gait-assist/cad/titanstride_h48_cad_overview.png)

---

며칠 전 Claude Code를 만든 Boris Cherny가 쓴 [**We are entering the software singularity**](https://borischerny.com/ai/2026/12/21/software-singularity.html)라는 글을 읽었습니다. 소프트웨어를 계획하는 시간보다 실제로 만드는 시간이 더 짧아지는 순간을 '소프트웨어 특이점'이라고 표현한 글입니다. 이제 개발자의 일은 직접 코드를 치는 것보다 무엇을 만들지, 어떤 구조로 검증할지를 정리하는 쪽으로 넘어가고 있다는 내용이었습니다.

그 글을 보고 나서 묘한 기분이 들었습니다. 다만 한 가지 다른 점이 있다면, 이번에는 소프트웨어 이야기뿐만 아니라 **하드웨어**도 포함될 수 있다는 가능성이 보였기 때문입니다.

---

## 로봇 한 대를 만든다는 것의 무게

로보틱스를 조금이라도 접해 보신 분들은 로봇 한 대를 처음부터 설계해서 상용화 단계까지 끌고 가는 일이 얼마나 많은 시간과 과정이 들어가는지 잘 아실 것입니다.

보통 로봇 하나를 제대로 만들려면 정말 많은 사람과 팀이 붙어야 합니다. 논문과 원리를 파고드는 리서치 팀, 프레임과 관절을 그리는 기구 팀, 전원부와 기판을 설계하는 회로·PCB 팀, 모터와 센서를 다루는 펌웨어 팀, 가상 환경에서 넘어뜨려 보며 확인하는 시뮬레이션 팀, 거기에 생산 문서와 각종 인증을 챙기는 사람들까지 필요합니다.

각 분야의 전문가가 따로 있고, 사용하는 툴도 다릅니다. 기구 도면에서 치수 하나만 바뀌어도 기판 모양과 배선, 소프트웨어가 줄줄이 흔들리기 때문에 팀 간 조율에만 몇 달씩 걸리는 게 당연한 세계입니다.

---

## 프롬프트 한 줄이 아니라, '28개의 전문 스킬'부터 만들었습니다

소프트웨어야 AI가 잘 짜준다지만, 회로 설계나 PCB, 3D 하드웨어까지 진짜 가능할지 호기심이 컸습니다. 다만 처음부터 AI에게 "보행로봇 하나 설계해 줘"라고 막연히 던지면 결과는 뻔합니다. 겉보기에는 그럴듯하지만 실제로 조립하면 부품끼리 부딪히고, 배선도 연결되지 않는 그림만 나오기 때문입니다.

그래서 이번 연말 개인 프로젝트에서는 로봇을 곧바로 그리는 대신, **로봇 회사 안의 각 전문 팀 역할을 대신할 '28개의 모듈형 스킬'**부터 먼저 설계했습니다. 크게 네 묶음으로 나눴습니다.

- **보행 원리와 제어 소프트웨어:** 보행 알고리즘, 모터 제어, 주변 지형 인식, 사용자 맞춤 조정
- **3D 기구·하드웨어 설계:** 관절과 프레임 모델링, 모터·베어링·소재 선정, 2D 제작 도면, 3D 프린팅 준비
- **전자 회로·기판·전력:** 회로도와 PCB 기판 설계, 배터리와 배선 하네스, 무선 통신, 펌웨어
- **검증과 조립:** 발열 확인, 가상 물리 시뮬레이션, 안전 기준 점검, 단계별 조립 매뉴얼, 그리고 전체 과정을 조율하는 통합 관리 스킬

제가 한 일은 생각보다 단순했습니다. 직접 도면을 그리거나 부품 데이터시트를 일일이 찾아보는 대신, 보행로봇에 필요한 핵심 개념과 방향, 그리고 실제로 작동하려면 꼭 지켜야 할 조건들만 정리해서 넘겨주었습니다.

그다음에는 이 28개의 스킬이 깊은 리서치부터 시작해 제어 알고리즘을 짜고, 회로도와 PCB 기판을 그리고, 3D 기구 모델링까지 이어서 수행하도록 만들었습니다. 중간에 부품 간섭이 생기거나 발열·전력 한계에 걸리는 부분은 서로 교차 검증하며 다시 고쳤습니다.

솔직히 중간에 막힐 줄 알았던 구간이 여러 번 있었습니다. 특히 전자 회로와 다층 PCB 아트워크, 부품 간 간섭이 없어야 하는 3D 기구 설계는 사람이 직접 손대지 않으면 안 될 것이라 생각했습니다. 그런데 실제로 되었습니다.

그냥 보기 좋은 컨셉 그림 수준이 아니라, 전용 툴에서 오류 검사를 통과하는 기판 파일과 3D 프린터나 가공기로 넘길 수 있는 부품 데이터, 인체 근육 모델에 입혀서 걸어보는 물리 시뮬레이션, 심지어 레고 설명서처럼 단계별로 따라 할 수 있는 조립 매뉴얼까지 한 번에 연결되어 나왔습니다. 작업을 마치고 결과물들을 쭉 훑어보면서, "정말 특이점이 멀지 않았구나"라는 생각이 처음으로 현실감 있게 다가왔습니다.

> **[영상 삽입 위치: 로봇 3종 동시 조립 & 전체 프로젝트 하이라이트]**  
> 링크드인 아티클 에디터의 `+` 버튼에서 영상 업로드(또는 YouTube/Vimeo 임베드)로 아래 파일을 넣을 수 있습니다.  
> - 로봇 3종 동시 조립 영상(추천): [gait_robot_trilogy_simultaneous_assembly.mp4](../samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4) (`45초 · 3.3 MB`)  
> - 60초 하이라이트 영상: [gait-robotics-skills-x-highlight-60s.mp4](../assets/videos/gait-robotics-skills-x-highlight-60s.mp4) (`59초 · 27 MB`)  
> - 전체 쇼케이스 영상: [gait-robotics-skills-showcase.mp4](../assets/videos/gait-robotics-skills-showcase.mp4) (`31 MB`)  
> - GIF 대체용(3종 동시 조립 / 보행 시뮬레이션): [gait_robot_trilogy_simultaneous_assembly.gif](../samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.gif) (`7.3 MB`) / [demo_wearable_clinical_rehab.gif](../assets/demo_wearable_clinical_rehab.gif)

![로봇 3종 동시 조립 시퀀스 GIF](../samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.gif)

![로봇 3종 동시 조립 주요 단계 9컷 요약](../samples/blender-step-assembly/gait_robot_trilogy_contact_sheet.png)

<sub>고하중·전신형·초경량 모델 3종의 핵심 프레임, 배터리와 전자 기판, 관절 구동부, 하네스가 동시에 조립되고 폭과 길이가 조절되는 모습입니다.</sub>

---

## 한 모델이 아니라, 성격이 다른 로봇 3종으로 검증해 보았습니다

한 모델만 운 좋게 나온 것인지 확인해 보고 싶어서, 이 28개의 스킬을 그대로 돌려 용도와 무게가 전혀 다른 샘플 로봇 세 종류를 처음부터 끝까지 설계해 보았습니다.

### 1. 하체 전신을 지지하는 12관절 외골격 로봇 (`EXO-12DOF`)

하체 전신의 체중을 온전히 지지하며 보행을 돕도록 설계한 12관절 전신형 외골격 로봇입니다. 하중을 버티면서 여러 관절이 자연스럽게 움직여야 해서 구조가 꽤 복잡하고 들어가는 부품도 많습니다.

![EXO-12DOF 12관절 전신형 외골격 로봇](../samples/exo-12dof-sci-rehab/hardware/brep_assemblies/exo12dof_studio_cycles_showcase.png)

![EXO-12DOF 중공축 관절 구동부 3면도 및 단면 CAD 도면](../assets/exo12dof_iso_qdd_drawing.png)

<sub>관절 내부에 들어가는 모터와 감속기, 베어링, 원형 전자 기판의 배치를 한눈에 볼 수 있는 3면도 및 단면 CAD 도면입니다.</sub>

> **[영상 삽입: `EXO-12DOF` 조립 쇼케이스]** [gait_robot_commercial_showcase.mp4](../samples/blender-step-assembly/gait_robot_commercial_showcase.mp4) (`55초 · 5.5 MB`)

![EXO-12DOF 주요 조립 단계 12컷 요약](../samples/blender-step-assembly/commercial_contact_sheet.png)

<sub>모터 코일과 자석, 관절 플랜지, 배터리와 전자 기판, 케이블 하네스, 외장 커버, 길이 조절부까지의 조립 과정을 12컷으로 정리한 이미지입니다.</sub>

### 2. 일상용 초경량 보행 보조 로봇 (`GaitLite-W1`)

두 번째는 정반대 성격의 초경량 모델입니다. 시니어분들이나 걷기가 불편한 분들이 일상에서 부담 없이 걸칠 수 있도록 **2kg대 무게**로 줄이는 데 초점을 맞췄습니다. 전신형과 달리 꼭 필요한 부위만 가볍게 감싸는 구조입니다.

![GaitLite-W1 일상용 초경량 보행 보조 로봇](../samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_studio_cycles_showcase.png)

![GaitLite-W1 주요 부품 분해 조립 CAD 도면](../assets/gaitlite_iso_sheet4_exploded.png)

<sub>관절 구동부와 허벅지 길이 조절 장치가 어떤 부품 순서로 맞물리는지 정리한 분해 조립 CAD 도면입니다.</sub>

> **[영상 삽입: `GaitLite-W1` 조립 쇼케이스]** [gaitlite_w1_commercial_assembly.mp4](../samples/gaitlite-w1-daily-wearable/sim/gaitlite_w1_commercial_assembly.mp4) (`40초 · 4.0 MB`)

![GaitLite-W1 주요 조립 단계 9컷 요약](../samples/gaitlite-w1-daily-wearable/sim/gaitlite_w1_assembly_contact_sheet.png)

<sub>초경량 고관절 구동부와 배터리 셀·버스바·BMS 기판, 내부 투시 케이스, 허리 폭과 앞뒤 길이 조절부까지의 조립 과정을 9컷으로 요약한 이미지입니다.</sub>

### 3. 최대 150kg 하중을 가정한 고하중 보행 보조 로봇 (`TitanStride-H48`)

세 번째는 높은 하중을 버텨야 하는 중량급 모델입니다. 큰 출력과 발열을 견뎌야 해서 훨씬 단단한 프레임과 두꺼운 배선, 전용 냉각 팬 구조까지 함께 다뤘습니다.

![TitanStride-H48 고관절 구동부 매크로 렌더](../samples/heavy-48v-gait-assist/cad/titanstride_h48_qdd_closeup_cycles.png)

![TitanStride-H48 전체 3면도 및 배치 CAD 도면](../samples/heavy-48v-gait-assist/cad/drawings/TS_Sheet1_GA.png)

<sub>로봇 전체 치수와 관절 배치, 주요 검증 항목을 함께 담은 전체 3면도 CAD 도면입니다.</sub>

> **[영상 삽입: `TitanStride-H48` 조립 쇼케이스]** [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) (`55초 · 8.3 MB`)

![TitanStride-H48 주요 조립 단계 9컷 요약](../samples/heavy-48v-gait-assist/sim/titanstride_h48_assembly_contact_sheet.png)

<sub>모터 코일부터 기어와 전자 기판, 배터리와 메인 보드, 듀얼 쿨링 팬, 허리와 다리 길이 조절부까지의 과정을 9컷으로 요약한 이미지입니다.</sub>

![TitanStride-H48 고하중 보행 시뮬레이션](../samples/heavy-48v-gait-assist/sim/demo_titanstride_h48_heavy_gait.gif)

---

## 겉모습만이 아니라 내부 기판, 3D 프린팅, 시뮬레이션, 조립 매뉴얼까지

기구 외형만 예쁘게 뽑았다면 큰 의미가 없었을 것입니다. 실제 제작과 검증에 필요한 뒷단의 결과물들까지 같은 흐름으로 이어졌습니다.

먼저 케이스 내부 3D CAD를 통해 전자 기판과 충전 포트, 냉각 통풍구, 온도 센서가 빈틈없이 들어가는지 확인했습니다. 시제품 제작을 염두에 두고 전체 부품을 일반 3D 프린터 베드 크기에 맞춰 나눈 배치도도 함께 구성했습니다.

![백팩 및 허리 케이스 내부 3D CAD 투시 설계](../assets/EXO_GW1_Backpack_Case_Thermal_IO_Redesign.png)

<sub>백팩과 허리 케이스 내부에 전자 기판, 충전 포트, 통풍구, 온도 센서가 어떻게 배치되는지 나타낸 3D CAD 설계입니다.</sub>

![EXO-12DOF 3D 프린터 출력용 전체 부품 베드 배치도](../assets/EXO_AllParts_3DP_BuildPlates.png)

<sub>3D 프린터로 바로 출력할 수 있도록 전체 부품을 프린터 베드 크기에 맞춰 나눈 배치도입니다.</sub>

가장 놀라웠던 부분은 전자 기판(PCB)이었습니다. 로봇 세 종류에 들어가는 **맞춤형 전자 기판 총 10종**을 실제 부품 배치와 배선까지 설계해 전용 툴의 오류 검사를 통과시켰습니다. 관절 내부에 도넛 모양으로 들어가는 원형 기판부터 고전류 전원·제어 기판까지 모두 포함됩니다.

![JointRing-6L 관절 내부 원형 PCB 3D 렌더](../assets/exo_joint_ring_6l_kelvin_studio.png)

![TitanStride-H48 고전류 3종 PCB 3D 아트워크 시트](../samples/heavy-48v-gait-assist/pcb_eda/artwork_renders/TitanStride_H48_PCB_3D_Artwork_Sheet.png)

<sub>고하중 모델에 들어가는 메인 허브·관절 드라이버·스마트 BMS 기판 3종의 앞뒷면 3D 렌더입니다.</sub>

설계가 물리적으로도 말이 되는지 확인하기 위해 가상의 인체 근육 모델에 로봇을 그대로 입혀 보행 시뮬레이션도 돌려보았습니다. 다리 힘이 약해졌거나 보행이 어려운 여러 상황에서 착용 전과 후가 어떻게 달라지는지 직접 비교했습니다. 그리고 마지막에는 처음 보는 사람도 조립할 때 헷갈리지 않도록 레고 설명서 스타일의 단계별 매뉴얼까지 만들어 두었습니다.

![인체 근육 모델 기반 착용 전후 보행 시뮬레이션](../assets/demo_myosuite_80muscle_cosim.gif)

<sub>인체 근육 모델 기반 착용 전후 보행 시뮬레이션입니다. 리포지토리에 포함된 원본 GIF 파일은 [demo_myosuite_80muscle_cosim.gif](../assets/demo_myosuite_80muscle_cosim.gif) (`3.3 MB`)입니다.</sub>

![EXO-12DOF 레고 스타일 조립 매뉴얼 프리뷰](../assets/EXO12DOF_LEGO_Manual_Preview.png)

---

## 현실의 선, 그리고 앞으로 3~5년 뒤의 하드웨어

물론 이 결과물이 곧바로 현장에 투입할 수 있는 완제품이라는 뜻은 아닙니다. 실제로 사람이 입고 걷는 로봇을 상용화하려면 실물을 깎아 조립해 봐야 하고, 내구성과 안전성 시험, 각종 공식 인증과 실사용 검증, 특허 검토처럼 현실에서 반드시 거쳐야 하는 길고 험난한 과정이 남아 있습니다. 그 영역까지 AI가 대신 책임져 주지는 못합니다.

다만 예전에는 여러 전문 팀이 몇 달씩 붙어야 겨우 초안이 나오던 리서치, 회로, PCB, 3D 기구 설계와 시뮬레이션의 큰 줄기를 이제는 **스킬 구조와 방향만 잘 잡아주면 연말 개인 프로젝트로도 여기까지 밀어붙일 수 있게 되었다**는 사실 자체가 꽤 충격적이었습니다.

무엇보다 가장 무섭고도 기대되는 점은 지금 우리가 보고 있는 이 수준이 시작점에 불과하다는 것입니다. 지금도 이 정도인데 앞으로 몇 년만 더 지나면 부품 간 간섭이나 발열, 단가 계산, 제작 발주까지 훨씬 매끄럽게 이어질 것이고, 하드웨어를 만든다는 일의 진입 장벽 자체가 완전히 달라져 있을 것 같습니다.

결국 앞으로 더 중요해지는 것은 툴을 다루는 속도보다도, 진짜 필요한 개념을 짚어내고 "이게 물리적으로, 상식적으로 맞는 설계인가"를 끝까지 따져 물을 수 있는 감각이 아닐까 싶습니다.

이번 연말에 정리한 **28종의 에이전트 스킬**과 **샘플 로봇 3종의 설계·시뮬레이션 파일**은 전부 오픈소스로 올려두었습니다. 시간 되실 때 한 번 둘러보시고 편하게 의견 남겨주시면 좋겠습니다.

앞으로 3~5년 뒤에는 어떻게 변하게 될까요? 다가올 2027년도 기대가 되는 한 해입니다. Happy New Year!

- GitHub: https://github.com/JAICHANGPARK/gait-robotics-skills
- 쇼케이스 페이지 (실시간 3D WebGL): https://jaichangpark.github.io/gait-robotics-skills/
- 인트로에 언급한 글: [We are entering the software singularity (Boris Cherny)](https://borischerny.com/ai/2026/12/21/software-singularity.html)

`#AI` `#Singularity` `#Robotics` `#Hardware` `#로보틱스` `#하드웨어` `#특이점`

---

## 업로드용 영상 파일 모아보기

링크드인 아티클 에디터에서 직접 영상 업로드 또는 외부 링크 임베드(YouTube/Vimeo)로 활용할 수 있는 주요 MP4 파일 목록입니다.

| 삽입 위치 | 역할 | 파일 경로 | 크기 |
| :--- | :--- | :--- | :---: |
| **아티클 상단 커버 영상** | 헤비 모델(`TitanStride-H48`) 조립 쇼케이스 (`16:9 · 55초`) | [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) | `8.3 MB` |
| **인트로 / 커버 대안** | 로봇 3종 동시 조립 쇼케이스 (`16:9 · 45초`, 추천) | [gait_robot_trilogy_simultaneous_assembly.mp4](../samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4) | `3.3 MB` |
| 인트로 / 전체 요약 | 60초 하이라이트 영상 (`59초`, 전체 쇼케이스 대안: `gait-robotics-skills-showcase.mp4`) | [gait-robotics-skills-x-highlight-60s.mp4](../assets/videos/gait-robotics-skills-x-highlight-60s.mp4) | `27 MB` |
| `EXO-12DOF` 섹션 | 12관절 전신형 모델 부품 조립 쇼케이스 (`55초`) | [gait_robot_commercial_showcase.mp4](../samples/blender-step-assembly/gait_robot_commercial_showcase.mp4) | `5.5 MB` |
| `GaitLite-W1` 섹션 | 일상용 초경량 모델 부품 조립 쇼케이스 (`40초`) | [gaitlite_w1_commercial_assembly.mp4](../samples/gaitlite-w1-daily-wearable/sim/gaitlite_w1_commercial_assembly.mp4) | `4.0 MB` |
| `TitanStride-H48` 섹션 | 고하중 모델 부품 조립 쇼케이스 (`55초`, 커버와 동일 파일) | [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) | `8.3 MB` |
| 시뮬레이션 섹션 | 인체 근육 모델 착용 전후 보행 시뮬레이션 (GIF) | [demo_myosuite_80muscle_cosim.gif](../assets/demo_myosuite_80muscle_cosim.gif) | `3.3 MB` |

---

## 함께 올릴 피드 공유용 글 (네이티브 영상 첨부용)

> 추천 첨부 영상: [gait_robot_trilogy_simultaneous_assembly.mp4](../samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4) *(45초 · 3.3 MB, 로봇 3종 동시 조립)*, 또는 단독 컷인 [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) / [gait-robotics-skills-x-highlight-60s.mp4](../assets/videos/gait-robotics-skills-x-highlight-60s.mp4)

```text
며칠 전 Claude Code를 만든 Boris Cherny가 '소프트웨어 특이점'에 대한 글을 올렸습니다.
이번 연말에 개인 프로젝트 삼아 해본 보행로봇 설계 실험을 돌아보니, 이 흐름이 하드웨어에도 올 수 있다는 가능성이 보였습니다.

원래 로봇 한 대를 만들고 상용화하기까지는 리서치, 기구, 회로·PCB, 펌웨어, 시뮬레이션까지 정말 많은 사람과 팀의 협업이 필요했습니다.
이번에는 AI에게 막연히 시키는 대신 각 분야의 역할을 나눈 28개의 스킬을 먼저 만들고, 개념과 조건들만 넘겨 리서치부터 회로·PCB, 3D 하드웨어 설계, 인체 근육 시뮬레이션, 레고식 조립 매뉴얼까지 끝까지 밀어붙여 보았습니다.

영상은 단순 컨셉 렌더링이 아니라, 그렇게 설계된 부품들과 PCB 기판이 실제로 조립되는 모습입니다.
전신형 외골격, 2kg대 초경량 일상 보행 로봇, 150kg 고하중 로봇까지 3종을 연말 개인 프로젝트로 설계해 보며 느낀 점을 아티클로 정리했습니다.

앞으로 3~5년 뒤에는 어떻게 변하게 될까요? 다가올 2027년도 기대가 되는 한 해입니다. Happy New Year!
전체 글과 오픈소스 링크는 댓글에 남겨두었습니다.
```
