# 소프트웨어 특이점이 하드웨어에도 오고 있는 것 같다 — 연말 개인 프로젝트 회고

> **커버 영상 (Article Cover Video):** [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) (`960×540 · 16:9 · 50초 · H.264 MP4 · 7.6 MB`)  
> **정적 커버 이미지 대안(마크다운 프리뷰·썸네일용):** 아래 `TitanStride-H48` 4분할 쇼케이스 또는 텍스트 없는 단독 매크로 컷 [titanstride_h48_qdd_closeup_cycles.png](../samples/heavy-48v-gait-assist/cad/titanstride_h48_qdd_closeup_cycles.png)

![TitanStride-H48 중량급 보행 보조 로봇 커버 프리뷰](../samples/heavy-48v-gait-assist/cad/titanstride_h48_cad_overview.png)

---

며칠 전 Claude Code를 만든 Boris Cherny가 쓴 [**We are entering the software singularity**](https://borischerny.com/ai/2026/12/21/software-singularity.html)라는 글을 읽었습니다. 소프트웨어를 계획하는 시간보다 실제로 만드는 시간이 더 짧아지는 순간을 '소프트웨어 특이점'이라고 표현한 글입니다. 이제 개발자의 일은 직접 코드를 치는 것보다 무엇을 만들지, 어떤 구조로 검증할지를 정리하는 쪽으로 넘어가고 있다는 내용이었습니다.

그 글을 보고 나서 묘한 기분이 들었습니다. 마침 이번 연말에 개인 프로젝트 삼아 며칠 붙잡고 해본 보행로봇 설계 실험에서 겪은 일과 너무 닮아 있었기 때문입니다. 다만 한 가지 다른 점이 있다면, 이번에는 소프트웨어 이야기가 아니라 **하드웨어** 이야기였습니다.

---

로보틱스를 조금이라도 접해 보신 분들은 로봇 한 대를 처음부터 설계해서 상용화 단계까지 끌고 가는 일이 얼마나 무거운지 잘 아실 것입니다.

보통 로봇 하나를 제대로 만들려면 정말 많은 사람과 팀이 붙어야 합니다. 논문과 원리를 파고드는 리서치 팀, 프레임과 관절을 그리는 기구 팀, 전원부와 기판을 설계하는 회로·PCB 팀, 모터와 센서를 다루는 펌웨어 팀, 가상 환경에서 넘어뜨려 보며 확인하는 시뮬레이션 팀, 거기에 생산 문서와 인허가를 챙기는 사람들까지 필요합니다. 각 분야의 전문가가 따로 있고, 기구 도면에서 치수 하나만 바뀌어도 기판 모양과 배선, 소프트웨어가 줄줄이 흔들리기 때문에 팀 간 조율에만 몇 달씩 걸리는 게 당연한 세계입니다.

저 역시 보행로봇을 업으로 만들고 있는 것은 아니다 보니, 처음 이 개인 프로젝트를 시작할 때는 반신반의했습니다. 소프트웨어야 AI가 잘 짜준다지만, 회로 설계나 PCB, 3D 하드웨어까지 진짜 가능할지 호기심이 컸습니다.

---

이번 연말 개인 프로젝트에서 제가 한 일은 생각보다 단순했습니다. 직접 도면을 그리거나 부품 데이터시트를 일일이 찾아보는 대신, 보행로봇에 필요한 핵심 개념과 방향, 그리고 실제로 작동하려면 꼭 지켜야 할 조건들만 정리해서 넘겨주었습니다.

깊은 리서치부터 AI에게 맡기고, 그 결과를 바탕으로 제어 알고리즘을 짜고, 회로도와 PCB 기판을 그리고, 3D 기구 모델링까지 이어서 진행해 보았습니다. 솔직히 중간에 막힐 줄 알았던 구간이 여러 번 있었습니다. 특히 전자 회로와 다층 PCB 아트워크, 부품 간 간섭이 없어야 하는 3D 기구 설계는 사람이 직접 손대지 않으면 안 될 것이라 생각했습니다.

그런데 실제로 되었습니다. 그냥 보기 좋은 컨셉 그림 수준이 아니라, 전용 툴에서 오류 검사를 통과하는 기판 파일과 3D 프린터나 가공기로 넘길 수 있는 부품 데이터, 인체 근육 모델에 입혀서 걸어보는 물리 시뮬레이션, 심지어 레고 설명서처럼 단계별로 따라 할 수 있는 조립 매뉴얼까지 한 번에 연결되어 나왔습니다.

작업을 마치고 결과물들을 쭉 훑어보면서, "정말 특이점이 멀지 않았구나"라는 생각이 처음으로 현실감 있게 다가왔습니다.

> **[영상 삽입 위치 — 전체 프로젝트 하이라이트 (60초)]**  
> 링크드인 아티클 에디터의 `+` 버튼에서 영상 업로드(또는 YouTube/Vimeo 임베드)로 아래 파일을 넣을 수 있습니다.  
> - 60초 하이라이트 영상: [gait-robotics-skills-x-highlight-60s.mp4](../assets/videos/gait-robotics-skills-x-highlight-60s.mp4) (`27 MB`)  
> - 전체 쇼케이스 영상: [gait-robotics-skills-showcase.mp4](../assets/videos/gait-robotics-skills-showcase.mp4) (`31 MB`)  
> - GIF 대체용(조립 쇼케이스 / 임상 시뮬레이션): [gait_robot_commercial_showcase.gif](../samples/blender-step-assembly/gait_robot_commercial_showcase.gif) / [demo_wearable_clinical_rehab.gif](../assets/demo_wearable_clinical_rehab.gif)

![보행로봇 실제 설계 부품 조립 시퀀스 쇼케이스](../samples/blender-step-assembly/gait_robot_commercial_showcase.gif)

<sub>모터 코일, 관절, 전자 기판, 배터리, 외장 커버가 실제 설계 데이터 그대로 조립되는 시퀀스입니다.</sub>

---

한 모델만 운 좋게 나온 것인지 확인해 보고 싶어서, 용도와 무게가 전혀 다른 샘플 로봇 세 종류를 같은 방식으로 처음부터 끝까지 설계해 보았습니다.

첫 번째는 병원에서 완전마비 환자의 보행 재활을 돕는 **12관절 외골격 로봇(`EXO-12DOF`)**입니다. 환자 체중을 온전히 버텨야 해서 구조가 꽤 복잡하고 관절 수도 많습니다.

![EXO-12DOF 병원용 완전마비 재활 외골격 로봇](../samples/exo-12dof-sci-rehab/hardware/brep_assemblies/exo12dof_studio_cycles_showcase.png)

![EXO-12DOF 중공축 관절 구동부 3면도 및 단면 CAD 도면](../assets/exo12dof_iso_qdd_drawing.png)

<sub>관절 내부에 들어가는 모터와 감속기, 베어링, 원형 전자 기판의 배치를 한눈에 볼 수 있는 3면도 및 단면 CAD 도면입니다.</sub>

> **[영상 삽입 — `EXO-12DOF` 조립 쇼케이스]** [gait_robot_commercial_showcase.mp4](../samples/blender-step-assembly/gait_robot_commercial_showcase.mp4) (`5.5 MB`)

두 번째는 정반대 성격의 **일상용 초경량 보행 보조 로봇(`GaitLite-W1`)**입니다. 시니어분들이나 걷기가 불편한 분들이 일상에서 부담 없이 걸칠 수 있도록 2kg대 무게로 줄이는 데 초점을 맞췄습니다.

![GaitLite-W1 일상용 초경량 보행 보조 로봇](../samples/gaitlite-w1-daily-wearable/cad/gaitlite_w1_studio_cycles_showcase.png)

![GaitLite-W1 주요 부품 분해 조립 CAD 도면](../assets/gaitlite_iso_sheet4_exploded.png)

<sub>관절 구동부와 허벅지 길이 조절 장치가 어떤 부품 순서로 맞물리는지 정리한 분해 조립 CAD 도면입니다.</sub>

> **[영상 삽입 — `GaitLite-W1` 조립 쇼케이스]** [gaitlite_w1_commercial_assembly.mp4](../samples/gaitlite-w1-daily-wearable/sim/gaitlite_w1_commercial_assembly.mp4) (`3.0 MB`)

세 번째는 최대 150kg 하중을 가정한 **고하중 보행 보조 로봇(`TitanStride-H48`)**입니다. 높은 출력과 발열을 견뎌야 해서 훨씬 두꺼운 배선과 냉각 팬 구조까지 함께 다뤘습니다.

![TitanStride-H48 고관절 구동부 매크로 렌더](../samples/heavy-48v-gait-assist/cad/titanstride_h48_qdd_closeup_cycles.png)

![TitanStride-H48 전체 3면도 및 배치 CAD 도면](../samples/heavy-48v-gait-assist/cad/drawings/TS_Sheet1_GA.png)

<sub>로봇 전체 치수와 관절 배치, 주요 검증 항목을 함께 담은 전체 3면도 CAD 도면입니다.</sub>

> **[영상 삽입 — `TitanStride-H48` 조립 쇼케이스]** [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) (`50초 · 7.6 MB`)

![TitanStride-H48 주요 조립 단계 9컷 요약](../samples/heavy-48v-gait-assist/sim/titanstride_h48_assembly_contact_sheet.png)

<sub>모터 코일부터 기어와 전자 기판, 대용량 배터리 팩, 듀얼 쿨링 팬, 완성 조립까지의 과정을 9컷으로 요약한 이미지입니다.</sub>

![TitanStride-H48 고하중 보행 시뮬레이션](../samples/heavy-48v-gait-assist/sim/demo_titanstride_h48_heavy_gait.gif)

기구 외형만 뽑은 것이 아니라 전자 기판과 포트, 냉각 통풍구가 케이스 안에 어떻게 들어가는지 보여주는 내부 3D CAD와 3D 프린터 출력용 부품 배치도까지 함께 구성했습니다. 여기에 각 로봇에 들어가는 전자 기판(PCB)도 총 10종을 설계해 보았고, 가상의 인체 근육 모델에 로봇을 입혀 마비나 뇌졸중, 파킨슨병 환자의 보행이 착용 전후로 어떻게 달라지는지 시뮬레이션까지 돌려보았습니다. 마지막에는 조립할 때 헷갈리지 않도록 레고 매뉴얼 형태의 안내서까지 만들어 두었습니다.

![백팩 및 허리 케이스 내부 3D CAD 투시 설계](../assets/EXO_GW1_Backpack_Case_Thermal_IO_Redesign.png)

<sub>백팩과 허리 케이스 내부에 전자 기판, 충전 포트, 통풍구, 온도 센서가 어떻게 배치되는지 나타낸 3D CAD 설계입니다.</sub>

![EXO-12DOF 3D 프린터 출력용 전체 부품 베드 배치도](../assets/EXO_AllParts_3DP_BuildPlates.png)

<sub>3D 프린터로 바로 출력할 수 있도록 전체 부품을 프린터 베드 크기에 맞춰 나눈 배치도입니다.</sub>

![JointRing-6L 관절 내부 원형 PCB 3D 렌더](../assets/exo_joint_ring_6l_kelvin_studio.png)

![인체 근육 모델 기반 착용 전후 보행 시뮬레이션](../assets/demo_myosuite_80muscle_cosim.gif)

<sub>인체 근육 모델 기반 착용 전후 보행 시뮬레이션입니다. GIF 대신 영상 파일로 올리려면 [demo_myosuite_80muscle_cosim.mp4](../samples/_archive/gait-robotics-skills-video/public/assets/demo_myosuite_80muscle_cosim.mp4) (`5.2 MB`) 파일을 사용할 수 있습니다.</sub>

![EXO-12DOF 레고 스타일 조립 매뉴얼 프리뷰](../assets/EXO12DOF_LEGO_Manual_Preview.png)

---

물론 이 결과물이 곧바로 병원에 납품할 수 있는 완제품이라는 뜻은 아닙니다. 실제로 사람이 입고 걷는 로봇을 상용화하려면 실물을 깎아 조립해 봐야 하고, 내구성과 안전 시험, 의료기기 인증, 임상 검증, 특허 검토처럼 현실에서 반드시 거쳐야 하는 길고 험난한 과정이 남아 있습니다. 그 영역까지 AI가 대신 책임져 주지는 못합니다.

다만 예전에는 여러 전문 팀이 몇 달씩 붙어야 겨우 초안이 나오던 리서치, 회로, PCB, 3D 기구 설계와 시뮬레이션의 큰 줄기를 이제는 개념과 방향만 잘 잡아주면 연말 개인 프로젝트로도 여기까지 밀어붙일 수 있게 되었다는 사실 자체가 꽤 충격적이었습니다.

무엇보다 가장 무섭고도 기대되는 점은 지금 우리가 보고 있는 이 수준이 시작점에 불과하다는 것입니다. 지금도 이 정도인데 앞으로 몇 년만 더 지나면 어디까지 발전해 있을지 쉽게 가늠이 되지 않습니다. 부품 간 간섭이나 발열, 단가 계산, 제작 발주까지 훨씬 매끄럽게 이어질 것이고, 하드웨어를 만든다는 일의 진입 장벽 자체가 완전히 달라져 있을 것 같습니다.

결국 앞으로 더 중요해지는 것은 툴을 다루는 속도보다도, 진짜 필요한 개념을 짚어내고 "이게 물리적으로, 상식적으로 맞는 설계인가"를 끝까지 따져 물을 수 있는 감각이 아닐까 싶습니다.

이번 연말에 정리한 에이전트 스킬들과 샘플 로봇 3종의 설계·시뮬레이션 파일은 전부 오픈소스로 올려두었습니다. 시간 되실 때 한 번 둘러보시고 편하게 의견 남겨주시면 좋겠습니다.

- GitHub: https://github.com/JAICHANGPARK/gait-robotics-skills
- 쇼케이스 페이지: https://jaichangpark.github.io/gait-robotics-skills/
- 인트로에 언급한 글: [We are entering the software singularity (Boris Cherny)](https://borischerny.com/ai/2026/12/21/software-singularity.html)

`#AI` `#Singularity` `#Robotics` `#Hardware` `#로보틱스` `#하드웨어` `#특이점`

---

## 업로드용 영상 파일 모아보기

링크드인 아티클 에디터에서 직접 영상 업로드 또는 외부 링크 임베드(YouTube/Vimeo)로 활용할 수 있는 주요 MP4 파일 목록입니다.

| 삽입 위치 | 역할 | 파일 경로 | 크기 |
| :--- | :--- | :--- | :---: |
| **아티클 상단 커버 영상** | 헤비 모델(`TitanStride-H48`) 조립 쇼케이스 (`16:9 · 50초`) | [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) | `7.6 MB` |
| 인트로 / 전체 요약 | 60초 하이라이트 영상 (전체 쇼케이스 대안: `gait-robotics-skills-showcase.mp4`) | [gait-robotics-skills-x-highlight-60s.mp4](../assets/videos/gait-robotics-skills-x-highlight-60s.mp4) | `27 MB` |
| `EXO-12DOF` 섹션 | 병원용 12관절 모델 부품 조립 쇼케이스 | [gait_robot_commercial_showcase.mp4](../samples/blender-step-assembly/gait_robot_commercial_showcase.mp4) | `5.5 MB` |
| `GaitLite-W1` 섹션 | 일상용 초경량 모델 부품 조립 쇼케이스 | [gaitlite_w1_commercial_assembly.mp4](../samples/gaitlite-w1-daily-wearable/sim/gaitlite_w1_commercial_assembly.mp4) | `3.0 MB` |
| `TitanStride-H48` 섹션 | 고하중 모델 부품 조립 쇼케이스 (커버와 동일 파일) | [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) | `7.6 MB` |
| 시뮬레이션 섹션 | 인체 근육 모델 착용 전후 보행 시뮬레이션 | [demo_myosuite_80muscle_cosim.mp4](../samples/_archive/gait-robotics-skills-video/public/assets/demo_myosuite_80muscle_cosim.mp4) | `5.2 MB` |

---

## 함께 올릴 피드 공유용 글 (네이티브 영상 첨부용)

> 추천 첨부 영상: [gait-robotics-skills-x-highlight-60s.mp4](../assets/videos/gait-robotics-skills-x-highlight-60s.mp4) *(전체 요약본)*, 또는 로봇 조립 단독 컷인 [titanstride_h48_commercial_assembly.mp4](../samples/heavy-48v-gait-assist/sim/titanstride_h48_commercial_assembly.mp4) / [gait_robot_commercial_showcase.mp4](../samples/blender-step-assembly/gait_robot_commercial_showcase.mp4)

```text
며칠 전 Claude Code를 만든 Boris Cherny가 '소프트웨어 특이점'에 대한 글을 올렸습니다.
이번 연말에 개인 프로젝트 삼아 해본 보행로봇 설계 실험을 돌아보니, 이 흐름이 이미 하드웨어 쪽에도 오고 있는 것 같습니다.

원래 로봇 한 대를 만들고 상용화하기까지는 리서치, 기구, 회로·PCB, 펌웨어, 시뮬레이션까지 정말 많은 사람과 팀의 협업이 필요했습니다.
이번에는 반신반의하면서 보행로봇에 필요한 개념과 조건들만 던져주고, 리서치부터 회로·PCB, 3D 하드웨어 설계, 인체 근육 시뮬레이션, 레고식 조립 매뉴얼까지 AI에게 맡겨 끝까지 밀어붙여 보았습니다.

영상은 단순 컨셉 렌더링이 아니라, 그렇게 설계된 부품들과 PCB 기판이 실제로 조립되는 모습입니다.
지금도 이 정도인데 앞으로 몇 년 뒤에는 얼마나 더 좋아질지 솔직히 조금 무섭기도 하고 기대도 됩니다.

병원용 재활 로봇, 2kg대 일상 보행 로봇, 150kg 고하중 로봇까지 3종을 연말 개인 프로젝트로 설계해 보며 느낀 점을 아티클로 정리했습니다.
전체 글과 오픈소스 링크는 댓글에 남겨두었습니다.
```
