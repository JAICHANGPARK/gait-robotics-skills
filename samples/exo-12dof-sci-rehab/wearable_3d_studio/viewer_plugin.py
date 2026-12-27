"""Viewer-side Dear ImGui + ImPlot Studio plugin for the clinical rehab exoskeleton.

Provides:
  1. Control & telemetry panel (4 disorder algorithms, full rehab workflow buttons, sliders)
  2. Dedicated live ImPlot trajectory & biomechanics graphs window (4 real-time charts)
  3. Live 3D foot & COM trajectory trails injected into viewer.extra_geoms
"""

import collections

import messages as user_messages
import mujoco
from mujoco.studio import messages
from mujoco.studio import plugin
from mujoco.studio.app import plugins as app_plugins
from mujoco.studio.implot import implot
import numpy as np
from walking_controller import DISORDER_PROFILES

imgui = app_plugins.imgui

DISORDER_KEYS = (
    "complete_sci",
    "stroke_hemiplegia",
    "parkinsons_fog",
    "sarcopenia_strength",
)

MAX_PLOT_SAMPLES = 450
MAX_TRAIL_SAMPLES = 32


class ViewerPlugin(plugin.ViewerPlugin):
  """Clinical Rehab Exo Studio control panel, ImPlot graphs, and 3D trails."""

  session_mode: str = "auto_full"
  disorder: str = "complete_sci"
  target_speed: float = 0.48
  stride_scale: float = 1.0
  squat_depth: float = 0.28
  assist_pct: float = 65.0
  telemetry: user_messages.RehabTelemetry = user_messages.RehabTelemetry()
  window_open: bool = True
  show_plots: bool = True
  show_trails: bool = True
  show_therapists: bool = True

  # Lazy-initialized rolling buffers (safe across hot reloads)
  _buffers_ready: bool = False
  _last_plot_t: float = -1.0
  _last_trail_t: float = -1.0

  def _ensure_buffers(self) -> None:
    if self._buffers_ready:
      return
    self.buf_t: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_l_hip: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_r_hip: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_l_knee: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_r_knee: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_l_ankle: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_r_ankle: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_l_grf: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_r_grf: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_pz_cm: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_pitch: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)
    self.buf_torque: collections.deque[float] = collections.deque(maxlen=MAX_PLOT_SAMPLES)

    self.trail_com: collections.deque[tuple[float, float, float]] = collections.deque(maxlen=MAX_TRAIL_SAMPLES)
    self.trail_lf: collections.deque[tuple[float, float, float]] = collections.deque(maxlen=MAX_TRAIL_SAMPLES)
    self.trail_rf: collections.deque[tuple[float, float, float]] = collections.deque(maxlen=MAX_TRAIL_SAMPLES)
    self._buffers_ready = True

  def _clear_buffers(self) -> None:
    self._ensure_buffers()
    for dq in (
        self.buf_t,
        self.buf_l_hip,
        self.buf_r_hip,
        self.buf_l_knee,
        self.buf_r_knee,
        self.buf_l_ankle,
        self.buf_r_ankle,
        self.buf_l_grf,
        self.buf_r_grf,
        self.buf_pz_cm,
        self.buf_pitch,
        self.buf_torque,
        self.trail_com,
        self.trail_lf,
        self.trail_rf,
    ):
      dq.clear()
    self._last_plot_t = -1.0
    self._last_trail_t = -1.0

  @messages.handler
  def on_telemetry(self, snapshot: user_messages.RehabTelemetry) -> None:
    self._ensure_buffers()
    self.telemetry = snapshot
    t = float(snapshot.sim_time)
    if t < self._last_plot_t - 0.1:
      self._clear_buffers()

    if t - self._last_plot_t >= 0.02 or self._last_plot_t < 0.0:
      self._last_plot_t = t
      self.buf_t.append(t)
      self.buf_l_hip.append(float(snapshot.l_hip_deg))
      self.buf_r_hip.append(float(snapshot.r_hip_deg))
      self.buf_l_knee.append(float(snapshot.l_knee_deg))
      self.buf_r_knee.append(float(snapshot.r_knee_deg))
      self.buf_l_ankle.append(float(snapshot.l_ankle_deg))
      self.buf_r_ankle.append(float(snapshot.r_ankle_deg))
      self.buf_l_grf.append(float(snapshot.left_grf_n))
      self.buf_r_grf.append(float(snapshot.right_grf_n))
      self.buf_pz_cm.append(float(snapshot.pelvis_z) * 100.0)
      self.buf_pitch.append(float(snapshot.pitch_deg))
      self.buf_torque.append(float(snapshot.peak_torque_nm))

    if t - self._last_trail_t >= 0.05 or self._last_trail_t < 0.0:
      self._last_trail_t = t
      self.trail_com.append(tuple(float(v) for v in snapshot.com_xyz))
      self.trail_lf.append(tuple(float(v) for v in snapshot.lf_xyz))
      self.trail_rf.append(tuple(float(v) for v in snapshot.rf_xyz))

  def _append_trail_geoms(
      self,
      pts: collections.deque[tuple[float, float, float]],
      rgba: np.ndarray,
      radius: float,
      budget: int,
  ) -> int:
    if self.viewer is None or len(pts) < 2 or budget <= 0:
      return 0
    added = 0
    pts_list = list(pts)
    zero_size = np.zeros(3, dtype=np.float64)
    zero_pos = np.zeros(3, dtype=np.float64)
    ident_mat = np.eye(3, dtype=np.float64).ravel()
    for i in range(len(pts_list) - 1):
      if added >= budget:
        break
      p0 = np.asarray(pts_list[i], dtype=np.float64)
      p1 = np.asarray(pts_list[i + 1], dtype=np.float64)
      if float(np.linalg.norm(p1 - p0)) < 1e-4:
        continue
      g = mujoco.MjvGeom()
      mujoco.mjv_initGeom(
          g,
          mujoco.mjtGeom.mjGEOM_CAPSULE,
          zero_size,
          zero_pos,
          ident_mat,
          rgba,
      )
      mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, radius, p0, p1)
      self.viewer.extra_geoms.append(g)
      added += 1
    return added

  @messages.handler
  def on_update(self, event: messages.UpdateEvent) -> None:
    del event
    if not self.show_trails or self.viewer is None:
      return
    self._ensure_buffers()
    remaining = 90
    remaining -= self._append_trail_geoms(
        self.trail_com, np.array([0.08, 0.85, 0.95, 0.85], dtype=np.float32), 0.009, min(30, remaining)
    )
    remaining -= self._append_trail_geoms(
        self.trail_lf, np.array([0.15, 0.85, 0.45, 0.85], dtype=np.float32), 0.007, min(30, remaining)
    )
    self._append_trail_geoms(
        self.trail_rf, np.array([0.98, 0.55, 0.14, 0.85], dtype=np.float32), 0.007, min(30, remaining)
    )

  def _send_config(self) -> None:
    self.viewer.send_to_sim(
        user_messages.RehabConfig(
            session_mode=self.session_mode,
            disorder=self.disorder,
            target_speed=self.target_speed,
            stride_scale=self.stride_scale,
            squat_depth=self.squat_depth,
            assist_pct=self.assist_pct,
            show_therapists=self.show_therapists,
        )
    )

  def _send_mode(self, mode: str, reposition: bool = False) -> None:
    self.session_mode = mode
    self._clear_buffers()
    self.viewer.send_to_sim(
        user_messages.ModeCommand(mode=mode, reposition_to_bench=reposition)
    )

  def _build_plots_gui(self) -> None:
    if not self.show_plots:
      return
    expanded, self.show_plots = imgui.Begin(
        "Trajectory & Biomechanics Graphs###RehabTrajectoryPlots",
        self.show_plots,
    )
    try:
      if not expanded:
        return
      self._ensure_buffers()
      ts = list(self.buf_t)
      n = len(ts)
      if n < 2:
        imgui.TextUnformatted("Collecting trajectory samples...")
        return
      t_end = ts[-1]
      t_min = max(0.0, t_end - 10.0)
      t_max = max(10.0, t_end)
      plot_size = imgui.Vec2(-1.0, 170.0)

      # 1. Bilateral Joint Angles (deg)
      if implot.BeginPlot("Bilateral Joint Angles (deg)##JointAngles", plot_size):
        try:
          implot.SetupAxes("Time (s)", "Angle (deg)")
          implot.SetupAxisLimits(implot.Axis.X1, t_min, t_max, implot.Cond.Always)
          implot.SetupAxisLimits(implot.Axis.Y1, -35.0, 115.0, implot.Cond.Once)
          implot.PlotLine("L Hip", ts, list(self.buf_l_hip))
          implot.PlotLine("R Hip", ts, list(self.buf_r_hip))
          implot.PlotLine("L Knee", ts, list(self.buf_l_knee))
          implot.PlotLine("R Knee", ts, list(self.buf_r_knee))
          implot.PlotLine("L Ankle", ts, list(self.buf_l_ankle))
          implot.PlotLine("R Ankle", ts, list(self.buf_r_ankle))
        finally:
          implot.EndPlot()

      # 2. Hip-Knee Phase Cyclogram (deg)
      if implot.BeginPlot("Hip-Knee Phase Cyclogram (deg)##PhaseLoop", plot_size):
        try:
          implot.SetupAxes("Hip Pitch (deg)", "Knee Pitch (deg)")
          implot.SetupAxisLimits(implot.Axis.X1, -25.0, 105.0, implot.Cond.Once)
          implot.SetupAxisLimits(implot.Axis.Y1, -5.0, 115.0, implot.Cond.Once)
          implot.PlotLine("Left Leg", list(self.buf_l_hip), list(self.buf_l_knee))
          implot.PlotLine("Right Leg", list(self.buf_r_hip), list(self.buf_r_knee))
        finally:
          implot.EndPlot()

      # 3. Ground Reaction Force (N)
      if implot.BeginPlot("Ground Reaction Force (N)##GRFPlot", plot_size):
        try:
          implot.SetupAxes("Time (s)", "GRF (N)")
          implot.SetupAxisLimits(implot.Axis.X1, t_min, t_max, implot.Cond.Always)
          implot.SetupAxisLimits(implot.Axis.Y1, 0.0, 1300.0, implot.Cond.Once)
          implot.PlotLine("Left Foot GRF", ts, list(self.buf_l_grf))
          implot.PlotLine("Right Foot GRF", ts, list(self.buf_r_grf))
        finally:
          implot.EndPlot()

      # 4. Pelvis Height (cm) & Trunk Pitch (deg)
      if implot.BeginPlot("Pelvis Height (cm) & Trunk Pitch (deg)##COMPlot", plot_size):
        try:
          implot.SetupAxes("Time (s)", "cm / deg")
          implot.SetupAxisLimits(implot.Axis.X1, t_min, t_max, implot.Cond.Always)
          implot.SetupAxisLimits(implot.Axis.Y1, -10.0, 110.0, implot.Cond.Once)
          implot.PlotLine("Pelvis Z (cm)", ts, list(self.buf_pz_cm))
          implot.PlotLine("Trunk Pitch (deg)", ts, list(self.buf_pitch))
        finally:
          implot.EndPlot()

      imgui.TextUnformatted("3D Trails: Cyan = COM | Green = Left Foot | Orange = Right Foot")
    finally:
      imgui.End()

  @messages.handler
  def on_build_gui(self, event: messages.BuildGuiEvent) -> None:
    del event
    if self.window_open:
      expanded, self.window_open = imgui.Begin(
          "Clinical Rehab Exo Studio###WearableExoGaitStudio", self.window_open
      )
      try:
        if expanded:
          imgui.TextUnformatted("102 kg Wearable 12-DOF Rehab Exoskeleton")
          imgui.Separator()

          # 1. Disorder-specific Algorithm Selector
          imgui.TextUnformatted("Disorder Algorithm Profile:")
          for i, key in enumerate(DISORDER_KEYS):
            prof = DISORDER_PROFILES[key]
            label = prof["label"]
            active = (self.disorder == key)
            if active:
              imgui.PushStyleColor(imgui.Col.Button, imgui.Vec4(0.08, 0.56, 0.68, 1.0))
            try:
              if imgui.Button(f"{label}##dis_{key}"):
                self.disorder = key
                self.target_speed = float(prof["default_speed"])
                self._send_config()
            finally:
              if active:
                imgui.PopStyleColor(1)
            if i % 2 == 0:
              imgui.SameLine()
          active_prof = DISORDER_PROFILES.get(self.disorder, DISORDER_PROFILES["complete_sci"])
          imgui.TextWrapped(f"Active Law: {active_prof['algorithm_summary']}")

          imgui.Separator()
          # 2. Full Clinical Workflow Buttons
          imgui.TextUnformatted("Clinical Rehab Session Controls:")
          if imgui.Button("Auto Full Session (Don -> Stand -> Squat -> Sit -> Walk)"):
            self._send_mode("auto_full", reposition=True)

          if imgui.Button("1. Seated Donning"):
            self._send_mode("seated", reposition=True)
          imgui.SameLine()
          if imgui.Button("2. Sit-to-Stand"):
            self._send_mode("sit_to_stand", reposition=False)

          if imgui.Button("3. Squat Strength"):
            self._send_mode("squat", reposition=False)
          imgui.SameLine()
          if imgui.Button("4. Stand-to-Sit"):
            self._send_mode("stand_to_sit", reposition=False)
          imgui.SameLine()
          if imgui.Button("5. Gait Walk"):
            self._send_mode("gait", reposition=False)

          imgui.Separator()
          # 3. Tuning Sliders
          c1, self.target_speed = imgui.SliderFloat("Target Speed (m/s)", self.target_speed, 0.25, 0.65)
          c2, self.stride_scale = imgui.SliderFloat("Stride Scale", self.stride_scale, 0.70, 1.25)
          c3, self.squat_depth = imgui.SliderFloat("Squat Depth (m)", self.squat_depth, 0.14, 0.34)
          c4, self.assist_pct = imgui.SliderFloat("Assist <-> Resist (%)", self.assist_pct, -30.0, 100.0)
          if c1 or c2 or c3 or c4:
            self._send_config()

          if imgui.Button("Push +80 N"):
            self.viewer.send_to_sim(user_messages.PushEvent(force_x_n=80.0, duration_s=0.15))
          imgui.SameLine()
          if imgui.Button("Reset"):
            self._clear_buffers()
            self.viewer.send_to_sim(messages.ResetEvent())

          imgui.Separator()
          # 4. Visualization Toggles
          _, self.show_plots = imgui.Checkbox("Show Trajectory Graphs", self.show_plots)
          imgui.SameLine()
          _, self.show_trails = imgui.Checkbox("Show 3D Trails", self.show_trails)
          imgui.SameLine()
          if imgui.Button("Clear Graphs"):
            self._clear_buffers()
          th_changed, self.show_therapists = imgui.Checkbox("Show Spotter Therapists (L/R)", self.show_therapists)
          if th_changed:
            self._send_config()

          imgui.Separator()
          # 5. Live Telemetry Summary
          t = self.telemetry
          status = f"{t.phase_label} [PUSH!]" if t.push_active else t.phase_label
          imgui.TextUnformatted(f"Phase:    {status}")
          imgui.TextUnformatted(f"Time:     {t.sim_time:6.2f} s")
          imgui.TextUnformatted(f"Dist X/Y: {t.distance_x:5.2f} / {t.lateral_y:+.2f} m")
          imgui.TextUnformatted(f"Speed:    {t.speed_mps:5.2f} m/s | Steps: {t.steps}")
          imgui.TextUnformatted(f"Squats:   {t.squat_reps} reps ({t.squat_subphase})")
          imgui.TextUnformatted(f"Knee:     {t.knee_deg:5.1f} deg | Tilt: {t.tilt_deg:4.1f} deg")
          imgui.TextUnformatted(f"GRF L/R:  {t.left_grf_n:5.0f} / {t.right_grf_n:5.0f} N")
      finally:
        imgui.End()

    # Dedicated live trajectory & biomechanics ImPlot window
    self._build_plots_gui()
