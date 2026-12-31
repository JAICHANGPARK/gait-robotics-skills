# 03. Blender (`bpy`) 파라메트릭 외골격 설계 및 MCP 워크플로우

본 문서는 **Blender Python API (`bpy`)**와 공식 **Blender Lab MCP**를 이용해 보행 로봇의 3D 조립체, 액추에이터 하우징, 관절 리그(rig), 충돌 메쉬(collision hull), STL/GLB 자산을 생성하는 표준 절차를 정의합니다.

> **툴 경계 안내:** Blender는 **시각적 파라메트릭 조립, 보행 애니메이션, 렌더링, URDF/MuJoCo/웹용 메쉬 생성**에 최적입니다. `±0.02 mm` 베어링 압입 공차나 STEP 기반 정밀 CNC 제조 도면·구조 FEA가 필요할 때는 확정된 치수를 **FreeCAD / CadQuery / SolidWorks** 같은 B-Rep CAD로 이전하세요.

---

## 1. 좌표계 및 단위 정렬 (REP-103 / URDF / MuJoCo 일치)

Blender 기본 단위와 ROS/MuJoCo 좌표계는 정확히 일치하므로 **반드시 아래 규약을 유지**합니다.

- **단위:** `1 Blender Unit = 1.0 m` (`scene.unit_settings.system = 'METRIC'`, `scale_length = 1.0`)
- **오른손 좌표계 (Z-up, REP-103):**
  - `+X`: 전방 (보행 방향, Anterior)
  - `+Y`: 좌측 (Left)
  - `+Z`: 상방 (Superior)
- **오른손 법칙 기반 시상면 관절 회전 부호 (`-Z` 방향 다리 기준):**
  - **고관절 굴곡 (Hip Flexion, 다리가 `+X` 전방으로 스윙):** **`-Y` 축 회전**
  - **슬관절 굴곡 (Knee Flexion, 종아리가 `-X` 후방으로 접힘):** **`+Y` 축 회전**
  - **족관절 배측굴곡 (Ankle Dorsiflexion, `+X` 발끝이 `+Z` 위로 들림):** **`-Y` 축 회전**
  - *(주의: 제어기 내부 ISB 굴곡 양(+) 규약과 매핑할 때 `hip`/`ankle` 회전 부호 반전을 반드시 명시적으로 처리하세요.)*
- **변환 적용(Apply Scale):** STL/OBJ/DAE 내보내기 전에 스케일이 `(1, 1, 1)`이 아니면 URDF/MuJoCo에서 크기가 왜곡되므로 반드시 `transform_apply(location=False, rotation=False, scale=True)`를 적용합니다.

---

## 2. 공식 Blender Lab MCP 안전 규칙

1. **`bpy.ops.wm.read_factory_settings()` 절대 호출 금지!** 호출 시 MCP 애드온이 언로드되어 연결이 끊어집니다.
   대신 기존 오브젝트만 안전하게 삭제합니다:
   ```python
   import bpy
   for obj in list(bpy.data.objects):
       bpy.data.objects.remove(obj, do_unlink=True)
   ```
2. **PyPI의 `blender-mcp` 패키지 설치 금지:** 공식 Blender Lab MCP 서버와 무관한 별개 패키지입니다.
3. **컬렉션 계층 구조 유지:**
   - `Exo_Frame` (골반 빔, 대퇴/하퇴 튜브, 발판)
   - `Exo_Actuators` (고·슬·족 QDD 또는 하모닉 드럼 하우징)
   - `Exo_Cuffs_HardStops` (인체 결합 커프, 기계적 ROM 하드 스톱 러그)
   - `Exo_Collision` (단순화된 박스/캡슐 충돌 형상, 필요 시 별도 내보내기)
   - `Exo_Rig` (카메라, 조명, 바닥 참조 평면)
4. **시각 검증 필수:** 씬 생성·수정 후 반드시 `render_viewport_to_path` 또는 `get_screenshot_of_area_as_image`로 **측면(Sagittal), 정면(Frontal), 등각(Isometric)** 3면에서 관절 축 정렬, 부품 간섭, 발바닥 지면 접지를 확인합니다.

---

## 3. 헤드리스 CLI 실행 및 STL 내보내기

Blender가 로컬에 설치되어 있으면 GUI 없이 배치 생성·렌더링·STL 내보내기가 가능합니다:

```bash
# 1. Blender 없이 파라메트릭 치수/키프레임 JSON 사전 검증 (표준 Python 3)
python3 scripts/blender_exoskeleton_generator.py --dry-run

# 2. Blender 헤드리스 실행 (.blend 저장 + STL 내보내기 + 미리보기 PNG 렌더링)
blender --background --python scripts/blender_exoskeleton_generator.py -- \
  --height 1.75 --mass 70 --mode incomplete_qdd \
  --export-dir ./out/meshes \
  --render ./out/preview_iso.png \
  --save-blend ./out/exoskeleton.blend
```

### Blender 버전 호환 STL Export 팁
- Blender 4.x 이상에서는 `bpy.ops.wm.stl_export(filepath=..., export_selected_objects=True)` 사용 (구버전 `bpy.ops.export_mesh.stl` 대체). 스크립트에서 `hasattr(bpy.ops.wm, "stl_export")` 분기로 양쪽 모두 호환되게 작성합니다.

---

## 4. Rancho 8단계 키프레임 애니메이션 검증

[`scripts/blender_exoskeleton_generator.py`](../scripts/blender_exoskeleton_generator.py)는 `1..60` 프레임에 걸쳐 좌/우 다리 `180°` 위상차(좌측 `φ`, 우측 `φ + 0.5`)로 1보행 주기 시상면 애니메이션을 자동 삽입합니다.
- **시각 점검 항목:**
  - `IC` (0%): 무릎 거의 신전, 발뒤꿈치 접지.
  - `LR` (10%): 충격 흡수를 위한 무릎 `~15°` 굴곡.
  - `PSw` (55%): 발목 저측굴곡 추진.
  - `MSw` (80%): 무릎 `~60°` 굴곡 및 발목 중립/배측굴곡으로 지면 이격(MTC) 확보.
  - 대퇴·하퇴 커프와 액추에이터 드럼이 보행 전 주기 동안 서로 관통(clipping)하지 않는지 확인.

---

## 5. 실행 스크립트
- [`scripts/blender_exoskeleton_generator.py`](../scripts/blender_exoskeleton_generator.py): `--dry-run` 순수 Python 스펙 검증 + Blender `bpy` 모델/리깅/애니메이션/STL/렌더 생성 듀얼 모드 스크립트.
- [`scripts/blender_53_asset_qa_gate.py`](../scripts/blender_53_asset_qa_gate.py): Blender 5.3 헤드리스 라운드트립 `.glb/.stl/.blend` QA(`web_viewer`/`render`/`print`, exit `0/1/2/3`), 카메라 세이프 영역(`frame-check`), 4면 Workbench 컨택트 시트(`review-shots`) 게이트 ([상세 가이드](./blender53_asset_qa_and_framing.md), `EL4CTEO/blender-skills` MIT 패턴 반영). **주의:** `--factory-startup`은 독립된 `--background` CLI QA 서브프로세스 전용이며 라이브 Blender Lab MCP 세션에서는 절대 사용하지 마세요.
