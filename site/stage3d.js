/**
 * Apple-style Scroll-Driven Real-Time Three.js WebGL 3D Studio
 * Renders the 3 real B-Rep GLB exoskeletons (EXO-12DOF, GaitLite-W1, TitanStride-H48)
 * with RoomEnvironment PBR reflections, studio lighting, scroll-scrubbed camera beats,
 * direct 360-degree drag orbit, and automatic GPU pause when scrolled offscreen.
 */
import * as THREE from 'three';
import { GLTFLoader } from './vendor/three/GLTFLoader.js';
import { RoomEnvironment } from './vendor/three/RoomEnvironment.js';

const MODEL_SPECS = {
  exo: {
    url: './models/exo12dof.glb',
    targetHeight: 1.92,
    baseY: 0.0,
    frontYaw: Math.PI, // Flip so front open cuffs & QDD joints face viewer heroically
  },
  gaitlite: {
    url: './models/gaitlite_w1.glb',
    targetHeight: 1.05,
    baseY: 0.62,
    frontYaw: Math.PI, // Flip so curved teal front cuffs face viewer
  },
  titanstride: {
    url: './models/titanstride_h48.glb',
    targetHeight: 1.96,
    baseY: 0.0,
    frontYaw: -Math.PI * 0.5, // Flip so front cuffs & orthotic shells face viewer
  },
};

// 5 Scroll-Driven Camera Beats across p in [0, 1]
// Spherical coordinates: az (radians), pol (radians from +Y), dist (world units), ty (target Y)
const BEATS = [
  { p: 0.00, model: 'exo',         az:  0.46, pol: 1.44, dist: 4.15, ty: 0.96 },
  { p: 0.25, model: 'exo',         az: -0.58, pol: 1.38, dist: 2.38, ty: 1.36 }, // Hip QDD macro
  { p: 0.50, model: 'exo',         az:  0.62, pol: 1.48, dist: 2.45, ty: 0.34 }, // Ti Cardan ankle + GRF foot
  { p: 0.75, model: 'gaitlite',    az:  0.34, pol: 1.40, dist: 3.35, ty: 1.06 }, // GaitLite-W1 full-width framing
  { p: 1.00, model: 'titanstride', az: -0.44, pol: 1.44, dist: 4.25, ty: 0.98 }, // TitanStride-H48 heavy 48V
];

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smoothstep = (t) => {
  const x = clamp(t, 0, 1);
  return x * x * (3 - 2 * x);
};

function createFloorShadowTexture() {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext('2d');
  const grad = ctx.createRadialGradient(256, 256, 18, 256, 256, 250);
  grad.addColorStop(0.0, 'rgba(3, 6, 10, 0.72)');
  grad.addColorStop(0.45, 'rgba(3, 6, 10, 0.34)');
  grad.addColorStop(1.0, 'rgba(3, 6, 10, 0.0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

function initStage3D() {
  const track = document.getElementById('hero3dTrack');
  const stage = document.getElementById('studio3dStage');
  const canvas = document.getElementById('robotCanvas');
  const loaderEl = document.getElementById('studioLoader');
  const fallbackEl = document.getElementById('studioFallback');
  const resetBtn = document.getElementById('resetCamBtn');
  const beatPanels = Array.from(document.querySelectorAll('.beat-panel'));
  const dockBtns = Array.from(document.querySelectorAll('#studioModelDock .dock-btn'));
  const railSegs = Array.from(document.querySelectorAll('#studioRail span'));

  if (!track || !stage || !canvas) return;

  const reducedMotion = Boolean(
    new URLSearchParams(window.location.search).get('reducedMotion') === '1' ||
    (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  );

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
  } catch (_err) {
    if (loaderEl) loaderEl.hidden = true;
    if (fallbackEl) fallbackEl.hidden = false;
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.24;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();

  // Studio environment reflections (PMREM + RoomEnvironment)
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;
  scene.environmentIntensity = 0.72;
  pmrem.dispose();

  // Dark Medical Studio 3-point + hemisphere lighting
  const hemi = new THREE.HemisphereLight(0xaec4dc, 0x070b11, 0.52);
  scene.add(hemi);

  const keyLight = new THREE.DirectionalLight(0xeef5ff, 2.35);
  keyLight.position.set(3.2, 4.8, 3.6);
  scene.add(keyLight);

  const tealRim = new THREE.DirectionalLight(0x2dd4bf, 1.55);
  tealRim.position.set(-3.8, 2.4, -2.8);
  scene.add(tealRim);

  const amberKick = new THREE.DirectionalLight(0xf59e0b, 0.75);
  amberKick.position.set(3.6, 1.0, -2.6);
  scene.add(amberKick);

  // Minimal studio plinth & radial hairline calibration rings (grounded at y = 0)
  const floorGroup = new THREE.Group();
  const shadowPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(3.8, 3.8),
    new THREE.MeshBasicMaterial({ map: createFloorShadowTexture(), transparent: true, depthWrite: false })
  );
  shadowPlane.rotation.x = -Math.PI / 2;
  shadowPlane.position.y = 0.001;
  floorGroup.add(shadowPlane);

  const ringMatOuter = new THREE.MeshBasicMaterial({
    color: 0x2dd4bf,
    transparent: true,
    opacity: 0.22,
    side: THREE.DoubleSide,
  });
  const ringMatInner = new THREE.MeshBasicMaterial({
    color: 0x64748b,
    transparent: true,
    opacity: 0.24,
    side: THREE.DoubleSide,
  });
  const ringOuter = new THREE.Mesh(new THREE.RingGeometry(1.18, 1.192, 128), ringMatOuter);
  ringOuter.rotation.x = -Math.PI / 2;
  ringOuter.position.y = 0.002;
  floorGroup.add(ringOuter);

  const ringInner = new THREE.Mesh(new THREE.RingGeometry(0.76, 0.768, 96), ringMatInner);
  ringInner.rotation.x = -Math.PI / 2;
  ringInner.position.y = 0.002;
  floorGroup.add(ringInner);

  const plinth = new THREE.Mesh(
    new THREE.CylinderGeometry(1.14, 1.18, 0.024, 96),
    new THREE.MeshStandardMaterial({ color: 0x0b1017, metalness: 0.32, roughness: 0.82 })
  );
  plinth.position.y = -0.012;
  floorGroup.add(plinth);
  scene.add(floorGroup);

  const camera = new THREE.PerspectiveCamera(36, 16 / 9, 0.05, 40);

  // Model storage
  const loader = new GLTFLoader();
  const models = { exo: null, gaitlite: null, titanstride: null };
  const loadPromises = {};
  let activeModelKey = 'exo';
  let manualModelKey = null;
  let manualBeatOverride = null;

  // Interactive orbit state (custom drag offset so page wheel scroll stays 100% native)
  let userAz = 0;
  let userPol = 0;
  let targetUserAz = 0;
  let targetUserPol = 0;
  let isDragging = false;
  let lastPtrX = 0;
  let lastPtrY = 0;

  // Smoothed camera state
  const camState = { az: BEATS[0].az, pol: BEATS[0].pol, dist: BEATS[0].dist, ty: BEATS[0].ty, tx: 0 };
  let stageVisible = true;
  let pinnedProgress = null;
  let rafId = null;
  let lastTime = performance.now();
  let idleClock = 0;

  function resize() {
    const w = Math.max(1, stage.clientWidth);
    const h = Math.max(1, stage.clientHeight);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  const SEMANTIC_PBR_FALLBACK = {
    "Al7075+PMSM_24to1": { c: [0.06, 0.14, 0.28], met: 0.86, rgh: 0.25 },
    "Al7075+PMSM_28to1": { c: [0.06, 0.14, 0.28], met: 0.86, rgh: 0.25 },
    "Al7075-T6": { c: [0.50, 0.53, 0.58], met: 0.90, rgh: 0.25 },
    "Al6061-T6_Anod": { c: [0.22, 0.25, 0.30], met: 0.86, rgh: 0.28 },
    "Al7075-T6_LoadPlate": { c: [0.36, 0.39, 0.44], met: 0.88, rgh: 0.28 },
    "Brass_CuZn39Pb3": { c: [0.78, 0.58, 0.18], met: 0.92, rgh: 0.22 },
    "EPDM_65A_Rubber": { c: [0.04, 0.04, 0.05], met: 0.0, rgh: 0.86 },
    "LiFePO4_Pack": { c: [0.04, 0.26, 0.19], met: 0.20, rgh: 0.38 },
    "PA12-CF": { c: [0.07, 0.08, 0.11], met: 0.08, rgh: 0.50 },
    "PA12-CF_Fan_IP68": { c: [0.07, 0.08, 0.11], met: 0.08, rgh: 0.50 },
    "PA12-CF_Amber": { c: [0.85, 0.42, 0.02], met: 0.03, rgh: 0.30 },
    "PA12-CF_Yellow": { c: [0.90, 0.68, 0.03], met: 0.03, rgh: 0.32 },
    "PA12_Red": { c: [0.72, 0.05, 0.04], met: 0.03, rgh: 0.26 },
    "Steel_12.9": { c: [0.08, 0.09, 0.11], met: 0.88, rgh: 0.30 },
    "Steel_12.9_Geomet": { c: [0.08, 0.09, 0.11], met: 0.88, rgh: 0.30 },
    "A4-80_SS": { c: [0.72, 0.74, 0.78], met: 0.96, rgh: 0.20 },
    "Steel_17_4PH_Pin": { c: [0.72, 0.74, 0.78], met: 0.96, rgh: 0.20 },
    "Steel_4140": { c: [0.76, 0.78, 0.81], met: 0.98, rgh: 0.16 },
    "Steel_Hardened_m6": { c: [0.76, 0.78, 0.81], met: 0.98, rgh: 0.16 },
    "Steel_52100_CRB": { c: [0.88, 0.90, 0.93], met: 0.99, rgh: 0.10 },
    "TPU_Soft_ISO10993": { c: [0.12, 0.38, 0.42], met: 0.0, rgh: 0.78 },
  };

  function enhanceMaterials(root) {
    root.traverse((obj) => {
      if (!obj.isMesh || !obj.material) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((m) => {
        if (!m.isMeshStandardMaterial) return;
        const isPlaceholder =
          Math.abs(m.color.r - 0.6) < 0.02 &&
          Math.abs(m.color.g - 0.6) < 0.02 &&
          Math.abs(m.color.b - 0.6) < 0.02 &&
          Math.abs(m.metalness - 0.5) < 0.02 &&
          Math.abs(m.roughness - 0.4) < 0.02;
        if (isPlaceholder) {
          const p = SEMANTIC_PBR_FALLBACK[m.name];
          if (p) {
            m.color.setRGB(p.c[0], p.c[1], p.c[2]);
            m.metalness = p.met;
            m.roughness = p.rgh;
          }
        }
        // Give metals richer studio contrast without flattening colors
        if (m.metalness > 0.6) {
          m.envMapIntensity = 1.15;
          m.roughness = Math.max(0.14, m.roughness * 0.92);
        } else {
          m.envMapIntensity = 0.85;
        }
        m.needsUpdate = true;
      });
    });
  }

  function loadModel(key) {
    if (loadPromises[key]) return loadPromises[key];
    const spec = MODEL_SPECS[key];
    loadPromises[key] = new Promise((resolve, reject) => {
      loader.load(
        spec.url,
        (gltf) => {
          const wrapper = new THREE.Group();
          const raw = gltf.scene;
          enhanceMaterials(raw);

          // Rotate front orientation before bounding box centering
          raw.rotation.y = spec.frontYaw;
          raw.updateMatrixWorld(true);

          const box = new THREE.Box3().setFromObject(raw);
          const size = new THREE.Vector3();
          const center = new THREE.Vector3();
          box.getSize(size);
          box.getCenter(center);

          const scale = spec.targetHeight / Math.max(0.001, size.y);
          raw.scale.setScalar(scale);
          raw.position.set(
            -center.x * scale,
            -box.min.y * scale + spec.baseY,
            -center.z * scale
          );

          wrapper.add(raw);
          wrapper.visible = key === activeModelKey;
          scene.add(wrapper);
          models[key] = wrapper;
          resolve(wrapper);
        },
        undefined,
        (err) => reject(err)
      );
    });
    return loadPromises[key];
  }

  function getScrollProgress() {
    if (pinnedProgress !== null) return pinnedProgress;
    const range = Math.max(1, track.offsetHeight - window.innerHeight);
    return clamp(window.scrollY / range, 0, 1);
  }

  function sampleBeat(p) {
    if (manualBeatOverride !== null) {
      const b = BEATS[manualBeatOverride];
      return { az: b.az, pol: b.pol, dist: b.dist, ty: b.ty, model: b.model, beatIdx: manualBeatOverride };
    }
    const clamped = clamp(p, 0, 1);
    let idx = 0;
    for (let i = 0; i < BEATS.length - 1; i += 1) {
      if (clamped >= BEATS[i].p) idx = i;
    }
    const a = BEATS[idx];
    const b = BEATS[Math.min(BEATS.length - 1, idx + 1)];
    const span = Math.max(0.0001, b.p - a.p);
    const t = smoothstep((clamped - a.p) / span);

    // Closest beat index for active text panel
    let beatIdx = 0;
    let bestDist = Infinity;
    BEATS.forEach((bt, i) => {
      const d = Math.abs(clamped - bt.p);
      if (d < bestDist) {
        bestDist = d;
        beatIdx = i;
      }
    });

    const activeKey = manualModelKey || BEATS[beatIdx].model;
    return {
      az: lerp(a.az, b.az, t),
      pol: lerp(a.pol, b.pol, t),
      dist: lerp(a.dist, b.dist, t),
      ty: lerp(a.ty, b.ty, t),
      model: activeKey,
      beatIdx,
    };
  }

  function syncUI(beatIdx, modelKey) {
    beatPanels.forEach((el) => {
      const i = Number(el.getAttribute('data-beat')) - 1;
      el.classList.toggle('is-active', i === beatIdx);
    });
    dockBtns.forEach((btn) => {
      const match = btn.getAttribute('data-model') === modelKey;
      btn.classList.toggle('is-active', match);
      btn.setAttribute('aria-pressed', match ? 'true' : 'false');
    });
    railSegs.forEach((seg, i) => {
      seg.classList.toggle('is-active', i === beatIdx);
    });
    if (resetBtn) {
      const hasOffset = Math.abs(targetUserAz) > 0.03 || Math.abs(targetUserPol) > 0.03;
      resetBtn.hidden = !hasOffset;
    }
  }

  function switchActiveModel(key) {
    if (key === activeModelKey && models[key]) return;
    activeModelKey = key;
    if (!models[key]) {
      loadModel(key).then(() => {
        Object.entries(models).forEach(([k, grp]) => {
          if (grp) grp.visible = k === activeModelKey;
        });
      }).catch(() => {});
    }
    Object.entries(models).forEach(([k, grp]) => {
      if (grp) grp.visible = k === key;
    });
  }

  function renderFrame(dt, snap) {
    const p = getScrollProgress();
    const target = sampleBeat(p);

    // Clear manual model lock once user scrolls meaningfully to a new model beat
    syncUI(target.beatIdx, target.model);
    switchActiveModel(target.model);

    // Desktop offsets robot cleanly to the right 58% so left editorial copy never overlaps
    const isDesktop = window.innerWidth >= 900;
    const isRTL = document.documentElement.dir === 'rtl';
    const baseTx = isDesktop ? (isRTL ? 0.78 : -0.78) : 0.0;
    const distScale = isDesktop ? 1.0 : 1.34;
    const targetTy = isDesktop ? target.ty - 0.06 : target.ty - 0.14;

    const k = snap || reducedMotion ? 1.0 : Math.min(1.0, dt * 6.5);
    camState.az = lerp(camState.az, target.az, k);
    camState.pol = lerp(camState.pol, target.pol, k);
    camState.dist = lerp(camState.dist, target.dist * distScale, k);
    camState.ty = lerp(camState.ty, targetTy, k);
    camState.tx = lerp(camState.tx, baseTx, k);

    userAz = lerp(userAz, targetUserAz, k);
    userPol = lerp(userPol, targetUserPol, k);

    if (!reducedMotion && !isDragging && pinnedProgress === null) {
      idleClock += dt;
    }
    const idleAz = reducedMotion || pinnedProgress !== null ? 0 : Math.sin(idleClock * 0.42) * 0.045;

    const az = camState.az + userAz + idleAz;
    const pol = clamp(camState.pol + userPol, 0.42, 1.56);
    const r = camState.dist;

    const targetPos = new THREE.Vector3(camState.tx, camState.ty, 0);
    // Shift model slightly right/left opposite targetPos in camera frame
    const sinP = Math.sin(pol);
    const cosP = Math.cos(pol);
    const offX = r * sinP * Math.sin(az);
    const offY = r * cosP;
    const offZ = r * sinP * Math.cos(az);

    // Keep camera looking right of the text column (lookX = -0.78 keeps robot cleanly in right 58%)
    const lookX = isDesktop ? (isRTL ? 0.78 : -0.78) : 0.0;
    camera.position.set(offX + lookX, targetPos.y + offY, offZ);
    camera.lookAt(lookX, targetPos.y, 0);

    renderer.render(scene, camera);
  }

  function loop(now) {
    const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) * 0.001));
    lastTime = now;
    if (stageVisible) {
      renderFrame(dt, false);
    }
    rafId = requestAnimationFrame(loop);
  }

  // Pointer drag for 360-degree rotation (never blocks vertical wheel scroll)
  canvas.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    isDragging = true;
    lastPtrX = e.clientX;
    lastPtrY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
    canvas.classList.add('is-dragging');
  });

  canvas.addEventListener('pointermove', (e) => {
    if (!isDragging) return;
    const dx = e.clientX - lastPtrX;
    const dy = e.clientY - lastPtrY;
    lastPtrX = e.clientX;
    lastPtrY = e.clientY;
    targetUserAz -= dx * 0.0085;
    targetUserPol = clamp(targetUserPol - dy * 0.0055, -0.75, 0.35);
  });

  const endDrag = (e) => {
    if (!isDragging) return;
    isDragging = false;
    try { canvas.releasePointerCapture(e.pointerId); } catch (_err) {}
    canvas.classList.remove('is-dragging');
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      targetUserAz = 0;
      targetUserPol = 0;
      manualModelKey = null;
      manualBeatOverride = null;
    });
  }

  // Dock model switcher jumps smoothly to each robot's hero scroll stop
  const MODEL_TO_BEAT = { exo: 0, gaitlite: 3, titanstride: 4 };
  dockBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const key = btn.getAttribute('data-model');
      if (!key || !MODEL_SPECS[key]) return;
      manualModelKey = null;
      manualBeatOverride = null;
      targetUserAz = 0;
      targetUserPol = 0;
      const beatIdx = MODEL_TO_BEAT[key];
      const range = Math.max(1, track.offsetHeight - window.innerHeight);
      const destY = BEATS[beatIdx].p * range;
      window.scrollTo({ top: destY, behavior: reducedMotion ? 'instant' : 'smooth' });
      switchActiveModel(key);
    });
  });

  // Pause GPU loop automatically when scrolled completely into Engineering Hub
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      stageVisible = entries[0].isIntersecting;
    }, { rootMargin: '120px 0px' });
    io.observe(track);
  }

  window.addEventListener('resize', () => {
    resize();
    renderFrame(0.016, true);
  }, { passive: true });

  resize();

  // Boot: load EXO-12DOF immediately, preload GaitLite-W1 and TitanStride-H48 in background
  loadModel('exo')
    .then(() => {
      if (loaderEl) loaderEl.classList.add('is-done');
      renderFrame(0.016, true);
      setTimeout(() => {
        loadModel('gaitlite').catch(() => {});
        loadModel('titanstride').catch(() => {});
      }, 250);
    })
    .catch(() => {
      if (loaderEl) loaderEl.hidden = true;
      if (fallbackEl) fallbackEl.hidden = false;
    });

  // Expose deterministic QA hooks for Playwright verification
  window.__STAGE3D__ = {
    isReady: (key = 'exo') => Boolean(models[key]),
    allReady: () => Boolean(models.exo && models.gaitlite && models.titanstride),
    setProgress: async (p) => {
      pinnedProgress = clamp(Number(p) || 0, 0, 1);
      manualModelKey = null;
      manualBeatOverride = null;
      targetUserAz = 0;
      targetUserPol = 0;
      userAz = 0;
      userPol = 0;
      const target = sampleBeat(pinnedProgress);
      await loadModel(target.model);
      switchActiveModel(target.model);
      // Snap camera AND UI immediately (disable transition briefly for deterministic captures)
      beatPanels.forEach((el) => { el.style.transition = 'none'; });
      renderFrame(0.016, true);
      syncUI(target.beatIdx, target.model);
      void document.body.offsetHeight;
      beatPanels.forEach((el) => { el.style.transition = ''; });
    },
    setYawOffset: (rad) => {
      targetUserAz = Number(rad) || 0;
      userAz = targetUserAz;
      renderFrame(0.016, true);
    },
    getState: () => ({
      activeModelKey,
      p: getScrollProgress(),
      camPos: camera.position.toArray().map((n) => Number(n.toFixed(3))),
    }),
  };

  rafId = requestAnimationFrame(loop);
}

initStage3D();
