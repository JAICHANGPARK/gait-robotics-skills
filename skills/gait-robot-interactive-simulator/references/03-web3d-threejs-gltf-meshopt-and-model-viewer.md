# 03. Web 3D 렌더링·최적화·게시 파이프라인 (`Three.js` · `glTF Transform` · `meshoptimizer` · `Model Viewer`)

CAD에서 내보낸 `.STEP` 어셈블리를 브라우저에서 부드럽게 회전·탐색·리뷰할 수 있는 인터랙티브 3D 뷰어로 변환하는 파이프라인입니다.

---

## 1. 최적화 파이프라인 (`glTF Transform` + `meshoptimizer`)
CAD 직출 `.glb`는 수십 MB에 달할 수 있으므로 웹 배포 전 부품 이름(node name)을 보존한 채 최적화합니다.

```bash
# 1. 중복 노드/버텍스 정리, 텍스처 WebP/KTX2 리사이즈, 드로우콜 최적화
npx @gltf-transform/cli optimize input.glb stage1.glb --compress meshopt --texture-size 1024

# 2. meshoptimizer로 밀집 메시 단순화/압축 (부품 이름 유지)
gltfpack -i stage1.glb -o motor_optimized.glb -kn -cc -si 0.85
```
*(핵심 플래그: `gltfpack -kn` = **keep named nodes**, Three.js에서 부품별 라벨·투명화·클릭 선택 유지)*

---

## 2. Three.js 권장 쇼케이스 애니메이션 시퀀스
1. **0–5초 (Slow Orbit):** 팬/엔코더 → 출력 풀리/플랜지 방향으로 천천히 회전하며 전체 모터 외관을 보여줍니다.
2. **5–8초 (Vertical Edge-Reveal Wipe):** 클리핑 플레인(`localClippingEnabled = true`)으로 하우징을 수직 와이프해 내부 고정자·회전자·베어링을 드러냅니다.
3. **8–11초 (Brushed Silver Finish + Callouts):** 은색 메탈릭 재질(`metalness: 0.85, roughness: 0.25`)로 전환한 뒤 측면 뷰에서 **고정자 엔드와인딩(Stator End Windings)**과 **냉각 팬/엔코더(Cooling Fan / Encoder)** 라벨을 표시합니다.
4. **11–14초 (Seamless Loop):** 초기 카메라 각도로 부드럽게 복귀합니다.
- **필수 배너:** 뷰어 하단에 `"Visual Prototype Only — Simulation Results Must Come From Pyleecan / Elmer / CalculiX"` 안내를 고정 표시합니다.

---

## 3. Model Viewer (`<model-viewer>`) 간편 게시
```html
<model-viewer src="motor_optimized.glb" camera-controls auto-rotate ar shadow-intensity="1"
  alt="Parametric Gait-Robot Actuator Assembly (Visual Prototype)">
</model-viewer>
```
리뷰 PR, 노션/웹 문서, 임상팀 설명 페이지에서 별도 Three.js 코드 없이 바로 회전·확대·AR 검토가 가능합니다.
