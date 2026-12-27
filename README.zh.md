<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>面向临床步态康复机器人与轻量化（&lt; 3 kg）日常助行外骨骼的 25 项全栈智能体技能插件套件</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.42.0-06B6D4?style=flat-square" alt="Version v1.42.0" />
  <img src="https://img.shields.io/badge/skills-25%20Full--Stack-0EA5E9?style=flat-square" alt="25 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-436%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="436 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/dependencies-zero%20external-6366F1?style=flat-square" alt="Zero External Dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="./README.md">English</a> ·
  <a href="./README.ko.md">한국어</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">技能规范文档</a> ·
  <a href="./docs/README.md">深度研究文档</a> ·
  <a href="./CHANGELOG.md">更新日志</a> ·
  <a href="./CONTRIBUTING.md">贡献指南</a>
</p>

---

> 一套独立、可分享、支持 **Google Antigravity**、**Claude Code** 与 **OpenAI Codex** 的跨智能体插件套件，覆盖从 **感知与主动控制算法、零堆分配 C++20/C99 代码生成、ROS 2 `ros2_control`** 到 **机构与 Blender CAD / URDF / MJCF**、**FOC 固件、模块化 PCB 与电机驱动硬件（IPC-2221 / KiCad / Ngspice）、系统级电气线束与电池/急停设计**、**轻量化日常穿戴体验**、**离线 HTML5 / MuJoCo 3D 仿真** 以及 **HIL / 法规 / 临床 MCID 验证** 的完整研发链路。

---

## 实时临床 3D 仿真演示

<p align="center">
  <img src="assets/system_master_blueprint.png" alt="步态康复外骨骼整机系统主架构蓝图 (17 PCBs, 12-DOF, 双源供电, 15x IMU, BLE 6.0/6.2, 16x TC2030 SWD, 794 PDN 电容)" width="880" />
</p>
<p align="center">
  <sub><strong>整机系统主架构蓝图</strong>：<code>100–240 VAC 2×MOPP</code> + <code>48 V 15S4P LiFePO4</code> 双源供电 · <strong>BLE 6.0/6.2 / Wi-Fi 6（<code>nRF54L15</code> / <code>ESP32-C5</code>）</strong>手机应用防火墙 · <strong><code>15× ICM-42688-P</code> IMU</strong> · <strong><code>16× TC2030</code> 弹簧针 SWD</strong> · <strong><code>794</code> 颗 PDN 电容</strong>（<code>Z_pdn &lt; 99 mΩ</code>）· 双通道常闭 STO。</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_clinical_rehab.gif" alt="102 kg 穿戴式 12-DOF 临床康复外骨骼 + 左右物理治疗师陪同保护 3D 仿真" width="860" />
</p>
<p align="center">
  <sub><strong>使用本技能套件即可完成完整的产品级 3D 临床仿真</strong>：<strong>真实 Rev 6.1 OpenCASCADE B-Rep CAD 1:1 导入 MuJoCo（<code>ASM-100..500</code> · 73个 OBJ）</strong> + <strong>双手 <code>CrutchUI-2L</code> 前臂拐杖与临床平行杠扶手</strong> + <strong><code>PEL-125</code> 治疗师扶手与 <code>PEL-126</code> 顶挂 BWS D 型环</strong> + <strong>左右物理治疗师陪同保护</strong> + 全流程训练（<strong>坐姿穿戴 → 起立 → 深蹲肌力训练 → 坐下 → 临床 ZMP 4-摇杆步行训练</strong>：<code>48–51 spm</code> · 步幅 <code>41.1–41.3 cm</code> · 双足支撑 <code>45–47%</code> · 屈膝 <code>58.4°</code> · 髋伸展 <code>−13.8°</code> · 躯干倾角 <code>≤ 7.2°</code>）+ 实时 3D 轨迹与 GRF 曲线（<a href="assets/demo_mujoco_3d_sim.gif"><strong>侧面 3/4 平行杠·拐杖步行 GIF</strong></a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_treadmill_bws_rehab.gif" alt="医用康复跑步机 + 天花板减重(BWS)安全吊带龙门架（20% 减重）· PEL-125 扶手与 PEL-126 ISO 10535 D 型环" width="860" />
</p>
<p align="center">
  <sub><strong>医用康复跑步机 + 天花板减重(BWS)吊带龙门架（<code>ZeroG / LiteGait</code> 级）</strong>：伽利略无滑移传送带、双侧扶手与急停按钮、<strong><code>PEL-126</code> 锻造 D 型环（<code>ISO 10535 ≥ 2,500 N</code>）</strong>直连吊带及<strong>直连内部 <code>PEL-101</code> 铝脊梁的 <code>PEL-125</code> 治疗师扶手</strong>。已验证 <code>0% / 20% / 30%</code> 部分减重与单摆稳态（<code>20% BWS: 201 N · GRF 802 N · 46–50 spm · 40.3–40.5 cm · 47–48% DS · 零跌倒</code>）。轻量 <code>GaitLite-W1</code>（<code>2.44 kg</code>）按设计不装配。</sub>
</p>

<p align="center">
  <img src="assets/demo_coronal_sway_stress_test.gif" alt="左右晃动(Coronal Sway)与极限侧向冲击实地压力测试 MuJoCo 3D 仿真" width="860" />
</p>
<p align="center">
  <sub><strong>左右晃动（Coronal Sway）&amp; 三级极限实地压力测试（500 Hz MuJoCo）</strong>：三幕连续步行（<code>+95 N</code> 偏侧倾斜 → <code>±105–230 N</code> 左右晃动 → <code>+180 N</code> 冲击 + <code>+75 Nm</code> 膝痉挛；<code>最大侧倾 12.0° · 11 步 · 零跌倒</code>）。实测边界：<strong>外骨骼裸机</strong> <code>+60–70 N PASS / ≥90 N 倾倒</code> · <strong>+<code>CrutchUI-2L</code> 拐杖</strong> <code>+60..260 N PASS (≤4.8°)</code> · <strong><code>PEL-126</code> 20% BWS</strong> <code>+160 N PASS / +220 N 吊带拉住 (23.4°)</code>（<a href="assets/coronal_sway_field_stress_matrix.png"><strong>8 场景三级压力矩阵 PNG</strong></a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_full_load_135kg_motor_telemetry.gif" alt="135.30 kg 满载（100 kg 患者 + 35.3 kg 外骨骼）实时 PMSM FOC 电流·电压·力矩·跟踪误差示波器 GIF" width="860" />
</p>
<p align="center">
  <sub><strong><code>135.30 kg</code> 满载动力学 &amp; 实时 FOC 电机电流·电压·力矩遥测（500 Hz MuJoCo）</strong>：四通道实时示波器（<code>q_ref vs q_act</code> <strong><code>2.87°</code> RMS</strong> · 力矩 <code>≤260 Nm</code> · FOC <code>Iq_pk 47.4 A</code> · <code>48 V 15S4P</code> <strong><code>44.5–48.01 V</code></strong> / <code>I_bus_pk 63.0 A</code> / <code>SVPWM 64.0%</code> / <strong><code>521 W · 1.88 h</code></strong>）。实测发现旧绕组瓶颈（<code>qdd_9p75: 3,738 W · 151.5% SVPWM</code>）并修正为 <code>clinical_24_1</code>（<code>24:1/20:1</code>，<a href="assets/motor_voltage_current_torque_135kg.png"><strong>12 关节电压·电流·力矩报告 PNG</strong></a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_disorder_before_after_exo.gif" alt="4种步态障碍 Before（未穿戴）vs After（穿戴 Rev 6.1 12-DOF 外骨骼）MuJoCo 500 Hz 对比 GIF" width="860" />
</p>
<p align="center">
  <sub><strong>4 种步态障碍 Before/After 对比 &amp; 3 档体型自适应（<code>500 Hz</code> MuJoCo · <code>175 cm / 75 kg / EU 41</code>）</strong>：左 = 未穿戴，右 = <strong>Rev 6.1 12-DOF 外骨骼</strong>。<strong>完全性 SCI</strong> <code>0 Nm 塌陷 (0.29 s)</code> → <strong><code>39.1 cm · 6.1°</code></strong> · <strong>脑卒中</strong> <code>17.0 cm / R-Clr 2.1 cm</code> → <strong><code>37.8 cm / 5.8 cm</code></strong> · <strong>帕金森 FOG</strong> <code>1.5 s 冻结 / 3.3 cm</code> → <strong><code>40.4 cm / 0 ms</code></strong> · <strong>肌少症</strong> <code>9.0 cm / 9.4°</code> → <strong><code>36.6 cm / 6.2°</code></strong>。<code>155/175/195 cm</code> 全部 <strong>3/3 PASS</strong>（<a href="assets/disorder_and_anthropometry_verification.png"><strong>四面板验证图 PNG</strong></a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="真实 OpenCASCADE B-Rep ASM-200A 中空轴 QDD 执行器（102 实体）· 交叉滚子轴承 · 行星齿轮 · FOC 驱动板" width="840" />
</p>
<p align="center">
  <sub><strong>真实 B-Rep 中空轴 QDD 执行器（<code>asm200_qdd_joint_actuator.step</code> · Build123d / OpenCASCADE + Blender 5.3 PBR）</strong>：<strong><code>108</code> 个有效实体</strong>（<code>24</code> 散热鳍片 · <code>OD94 / THK RB6013</code> STEP=<code>ASM-200B</code>, Rev 6.0 eBOM <code>ASM-200A</code> 为 <code>THK RB8016</code> · <code>2段 9.75:1</code> 行星 · <code>PCD52</code> <code>M5</code>+<code>Ø4</code> 销 · <code>2× Ti-6Al-4V</code> 限位 · <code>24 V</code> 抱闸 · <code>JointRing-6L</code>）+ <strong>40 kHz SVPWM</strong>。</sub>
</p>

<p align="center">
  <img src="assets/demo_circuit_pcb_artwork.gif" alt="17-PCB GaitExo-17PCB-Suite-v5 (8L/6L/4L/2L) A3 原理图 · 焊盘级芯片互联 2D PCB 版图 · Blender 3D" width="840" />
</p>
<p align="center">
  <sub><strong>17-PCB 临床步态外骨骼全栈 EDA 套件（<code>full_eda_board_generator.py</code>）</strong>：A3 原理图 3 张 · <strong><code>15× ICM-42688-P</code></strong> · <strong>BLE 6.0/6.2 <code>nRF54L15</code></strong> · <strong><code>16× TC2030</code> SWD</strong> · <strong><code>153/794</code> 颗 PDN 电容</strong> · <strong><code>2,012</code> 焊盘级芯片互联走线 / <code>1,225</code> 过孔 / <code>22</code> 覆铜区</strong>（<code>ERC 0 · DRC 0 · Unrouted 0</code>）。</sub>
</p>

<p align="center">
  <img src="assets/pcb_layer_by_layer_breakdown.png" alt="PCB 分层覆铜版图拆解：PelvicHub-8L 全8层与 JointRing-6L 全6层" width="880" />
</p>
<p align="center">
  <sub><strong>[KiCad 10.0.9 + Kelvin v0.2.6 Rev 3.3 Apple Matte Black + ENIG 实测验证 — 全部 7 款 / <code>830</code> FPs]</strong> <code>GaitLite-4L</code> (235 FPs, 2,914 trk) · <code>GaitLite-BMS-6S</code> (55 FPs, 458 trk) · <code>PelvicHub-8L</code> (171 FPs, 1,394 trk) · <code>Exo-BMS-Charger-4L</code> (137 FPs, 1,466 trk) · <code>JointRing-6L</code> (106 FPs, 826 trk) · <code>FootGRF-4L</code> (72 FPs, 750 trk) · <code>CrutchUI-2L</code> (54 FPs, 342 trk) — <strong>全部 7 款官方 KiCad 10 DRC/ERC：<code>0 Errors · 0 Unconnected · warnings −84.5% (1,438→223) · 7/7 Turnkey ZIPs</code></strong>（<a href="./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md">综合审计报告</a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="单板电路特写巡览：PelvicHub-8L · JointRing-6L · FootGRF-4L · CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>各电路板独立特写巡览（KiCad 9 风格覆铜焊盘 + 单独 Blender 3D）</strong>：<code>PelvicHub-8L</code>（<code>799</code> 走线, <code>72</code> 电容）· <code>JointRing-6L</code>（<code>942</code> 走线, <code>56</code> 电容, <code>Ø26 mm</code>）· <code>FootGRF-4L</code>（<code>208</code> 走线, <code>20</code> 电容）· <code>CrutchUI-2L</code>（<code>63</code> 走线, <code>5</code> 电容）。</sub>
</p>

### 全部 7 款电路板官方 KiCad 10 原理图（Rev 3.3 · Apple Matte Black + ENIG · `830 FPs` · `ERC 0`）

> 审计: [PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md](./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) · 电池/BMS/充电: [BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md](./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · 线束: [ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md](./docs/ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) · 通信SI: [COMM_BUS_AND_HARNESS_SPEC.ko.md](./docs/COMM_BUS_AND_HARNESS_SPEC.ko.md)

<p align="center">
  <img src="assets/exo_joint_ring_6l_kelvin_studio.png" alt="JointRing-6L 中空关节电机驱动 6L 2oz/1oz 3D PCB (106 FPs, OD94/ID26, min 0.13mm)" width="880" />
</p>
<p align="center">
  <sub><strong><code>JointRing-6L</code> 关节驱动电机驱动板 PCB（12关节通用 · <code>OD 94 / ID 26 mm</code> · 6L 2oz/1oz 混合 · <code>min 0.13 mm</code> · <code>106 FPs</code> · 0 DRC / 0 Unc）</strong>：<code>DRV8353RS</code> + <code>6× IPT015N10N5</code> + <strong><code>AS5047P</code></strong> + <strong><code>ICM-42688-P</code></strong> + <code>3× RC 吸收</code> + <code>5 V Pi 滤波</code>。</sub>
</p>

<p align="center">
  <img src="assets/exo_pelvic_hub_8l_kelvin_studio.png" alt="PelvicHub-8L 中央主控 8L 3D PCB (171 FPs)" width="880" />
</p>

<p align="center">
  <img src="assets/exo_all_boards_3d_gallery.png" alt="BMS / 充电器 / FootGRF / CrutchUI 4板 3D 图库" width="880" />
</p>

<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L Rev 3.3 Apple Matte Black + ENIG 3D Studio" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_4l_schematic.png" alt="GaitLite-4L 原理图 Rev 3.3 (235 FPs · ERC 0)" width="880" />
</p>
<p align="center">
  <img src="assets/bms_charger_schematics.png" alt="Smart BMS 与充电器原理图 Rev 3.3 (ERC 0)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_4board_schematics.png" alt="12-DOF Exo 4板原理图 Rev 3.3 (ERC 0)" width="880" />
</p>
<p align="center">
  <img src="assets/thermal_and_extreme_stress_simulation.png" alt="Skill #24 极限应力与6节点 Cauer RC 热设计/散热验证" width="880" />
</p>
<p align="center">
  <img src="assets/demo_airflow_thermal_cfd.gif" alt="强迫风冷散热片/风扇风道 vs 自然对流滞留 2D CHT 气流仿真动图" width="860" />
</p>
<p align="center">
  <img src="assets/airflow_cfd_heatsink_simulation.png" alt="Skill #24 强迫风冷风道 2D CHT CFD 与风扇 P-Q 曲线匹配 (OpenFOAM chtMultiRegionFoam 导出)" width="880" />
</p>
<p align="center">
  <sub><strong>强迫风冷散热片/风扇风道 &amp; 2D CHT 气流 CFD（<code>airflow_cfd_heatsink_simulator.py</code>）</strong>：<code>40×40×10 mm</code> 鼓风机 <code>P–Q</code> × Al6061 16翅片 + IP54 防尘网（<strong><code>3.58 CFM @ 10.6 Pa · 1.42 m/s</code></strong>）· <code>MOSFET 127.3 → 38.6°C (−88.7°C)</code> · <code>皮肤接触 48.3 [FAIL] → 29.6°C [IEC 60601-1 PASS]</code> · <strong><code>pelvic_cooling_duct_heatsink.step</code></strong> + <strong>OpenFOAM <code>chtMultiRegionFoam</code></strong> 导出。</sub>
</p>
<p align="center">
  <img src="assets/emc_kc_global_certification_guide.png" alt="Skill #25 全球 EMC/无线认证 (KC, FCC, CE RED, TELEC, SRRC) 与接地设计" width="880" />
</p>

<p align="center">
  <img src="assets/regen_emi_and_swing_sts_analysis.png" alt="Rev 3.3 反电动势回生斩波·EMI Pi滤波·防拖脚摆动与100kg起立(STS)力矩验证" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 3.3 电磁保护与临床控制验证</strong>：硬件自主<strong>有源回生制动斩波</strong>（<code>Exo 365.4 → 56.48 V</code>, <code>130.5 J</code> · <code>GaitLite 307.5 → 26.53 V</code>, <code>22.6 J</code>）· <strong><code>4.7 Ω + 1 nF</code> 三相 RC 吸收</strong> · <strong><code>600 Ω</code> 5 V Pi 滤波</strong>（<code>−62.0 dB</code>, <code>0.38 mVpp</code>）· <strong>防拖脚摆动</strong>（<code>−33.5 → +54.4 mm</code>, <code>MAS 4</code> 保护）· <strong><code>100 kg</code> 起立(STS)余量</strong>（<code>1.39–1.42×</code>）。</sub>
</p>

<p align="center">
  <img src="assets/battery_bms_charger_architecture.png" alt="电池容量计算与BMS PCB (Rev 3.3)" width="880" />
</p>
<p align="center">
  <img src="assets/swd_firmware_flashing_map.png" alt="SWD / BOOT0 / NRST 烧录接口图" width="880" />
</p>
<p align="center">
  <img src="assets/electrical_harness_and_comm_architecture.png" alt="电气线束与通信架构图" width="880" />
</p>
<p align="center">
  <img src="assets/comm_bus_oscilloscope_si_guide.png" alt="通信 SI 示波器指南 (Skill #23)" width="880" />
</p>

### KiCad 10.0.9 vs Kelvin v0.2.6 (Rust) 对比与混合工作流

| 指标 | KiCad 10.0.9 | Kelvin v0.2.6 (Rust) | 推荐职责 |
| :--- | :---: | :---: | :--- |
| 官方封装与 `.kicad_sch`/`.kicad_pcb` | **权威源 (100%)** | 原生兼容 | **KiCad 10** 设计管理 |
| 自动布线 (`235 FPs / 380 nets`) | 手动/外部 | **`27.7 s` (`0 open`)** | **Kelvin v0.2.6** 高速布线 |
| 最终 DRC/ERC · Gerber/Excellon/POS | **投产门禁** | 辅助 | **KiCad 10 CLI** 终检导出 |
| GPU Studio 3D 渲染 (`64 samples`) | 基础 | **`15.3 s` (`188/195` 3D)** | **Kelvin v0.2.6** 视觉评审 |

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="硬件框架与4部位调节机构 CAD 图纸板（5种零干涉 B-Rep STEP）" width="880" />
</p>
<p align="center">
  <sub><strong>硬件框架与4部位调节机构 CAD 图纸板（<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>）</strong>：OpenCASCADE <code>.STEP</code> 5种（<code>ASM-100/200A/300/400/500</code> · <strong><code>365</code> 实体 · <code>3,691</code> 面 · 零干涉</strong>）— 骨盆 <code>310–430</code> (+ <code>PEL-125/122</code>) · 大腿 <code>360–480</code> · 小腿 <code>340–460</code> · 鞋 <code>220–300</code> / 踝高 <code>65–95</code> / 宽 <code>85–112 mm</code> · <a href="assets/structural_fracture_fatigue_audit.png"><strong>Rev 5.0 抗断裂审计</strong></a> · <a href="assets/multidisciplinary_ergo_coronal_audit.png"><strong>Rev 6.0 冠状面与人因审计</strong></a>。</sub>
</p>

#### 12-DOF 临床外骨骼 ISO 128 / 5457 / 7200 工程图纸集（`Exo12DOF_ISO_Drawing_Pack.pdf`，8 张）

<p align="center">
  <img src="assets/exo12dof_iso_sheet1_pelvis.png" alt="12-DOF ISO 128 Sheet 1 骨盆机架 (EXO-ASM100-101)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_qdd_drawing.png" alt="12-DOF ISO 128 Sheet 2 ASM-200A QDD 执行器 (EXO-QDD-201)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet3_legs.png" alt="12-DOF ISO 128 Sheet 3 大腿/小腿伸缩模块 (EXO-ASM340-301)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet4_afo.png" alt="12-DOF ISO 128 Sheet 4 AFO 鞋托组件 Rev 4.0 (EXO-ASM500-401)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet5_motor_gears.png" alt="12-DOF ISO 128 Sheet 5 电机内部·24V抱闸·中空渐开线齿轮 Z=30/12/54 (EXO-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet6_bearings_fasteners.png" alt="12-DOF ISO 128 Sheet 6 历史轴承图纸 (Rev 6.0 已升级为 THK RB8016/RB6013)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cover_exploded_drawing.png" alt="12-DOF ISO 128 Sheet 7 外壳爆炸图 (EXO-COV-701)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_length_adjuster_detail_drawing.png" alt="12-DOF ISO 128 Sheet 8 长度/宽度/高度调节机构详图 (EXO-ADJ-801)" width="880" />
</p>
<p align="center">
  <sub><strong>12-DOF 临床外骨骼 8 张 ISO 128 HLR 图纸集</strong>：<code>EXO-ASM100-101</code>～<code>EXO-ADJ-801</code>（双锁长度调节·<code>0.5 mm G10</code>·<code>140 mm</code> 线束余量环·8 页合并 PDF）。</sub>
</p>

### 3D 线束 · Nailboard 图纸 · 工厂标准模块装配图（ISO 128 / 13485）

<p align="center">
  <img src="assets/gaitlite_length_adjuster_detail_drawing.png" alt="GaitLite-W1 ISO 128 Sheet 7 调节机构详图 (GW1-ADJ-701)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_cable_harness_assembly.png" alt="GaitLite-W1 线束与 Nailboard 图纸 (GW1-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cable_harness_assembly.png" alt="12-DOF Exo 线束与 Nailboard 图纸 (EXO-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_modular_assembly_diagrams.png" alt="GaitLite-W1 工厂标准模块装配图 (GW1-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/pcb_in_enclosure_assembly_drawings.png" alt="ISO 128 真实 B-Rep HLR 机壳内 PCB 与电池集成装配图 (ALL-PCBA-BAT-ASM-001 Rev 4.0)" width="880" />
</p>
<p align="center">
  <sub><strong>机壳内 PCB 与电池集成装配图（真实 OpenCASCADE B-Rep HLR · <code>ALL-PCBA-BAT-ASM-001 Rev 4.0</code>）</strong>：<strong><code>PelvicHub-8L + 48V 15S4P LiFePO4 + BMS-4L + 16翅片/40mm风扇风道</code></strong>（<code>STN-A</code>）· <strong><code>JointRing-6L</code> OD94/ID26</strong> <code>AS5047P 1.0±0.15 mm</code> 气隙（<code>STN-B</code>）· <strong><code>GaitLite-4L + 21.6V 6S1P (6× 21700) + BMS-6S</code></strong> 弹簧针底座与 <code>BLE 6.0</code> RF 窗口（<code>STN-C</code>）。</sub>
</p>
<p align="center">
  <img src="assets/exo12dof_modular_assembly_diagrams.png" alt="12-DOF Exo 工厂标准模块装配图 (EXO-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/product_industrial_design_covers.png" alt="产品外观外壳 (PC-ABS · 1,549.4 g)" width="880" />
</p>
<p align="center">
  <img src="assets/illustrate_gaitlite_w1_cutaway.png" alt="GaitLite-W1 boraiks/illustrate 3D 剖视图" width="435" />
  <img src="assets/illustrate_exo12dof_qdd_cutaway.png" alt="12-DOF QDD boraiks/illustrate 3D 剖视图" width="435" />
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="4幕微距调节机构细节 GIF（零干涉 B-Rep STL）" width="840" />
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="真实 OpenCASCADE B-Rep 1,993 零件穿戴式外骨骼调节机构与 ASM-100 IP54 骨盆爆炸图" width="840" />
</p>
<p align="center">
  <sub><strong>真实 B-Rep 穿戴式外骨骼 &amp; 1,993 零件主 eBOM（<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>）</strong>：<strong><code>7</code> 大模块 · <code>160</code> 料号 · 共 <code>1,993</code> 零件（ISO 紧固件 <code>1,012</code> 个）· <code>35.30 kg</code></strong> · <strong><code>155–195 cm</code> 三轴伸缩</strong> + <code>ASM-100</code> <code>PC/ABS</code> IP54 骨盆爆炸图（<code>HGR15R</code> / <code>PEL-125/122</code> / <code>RB8016/RB6013</code> / Y 轴孔 / <code>±15 mm</code> ICR）。</sub>
</p>

<p align="center">
  <img src="assets/demo_hardware_enclosure_cad.gif" alt="Blender PBR 3D 机械硬件与 IP54 外壳爆炸图 DFA CAD" width="840" />
</p>
<p align="center">
  <sub><strong>3D 硬件与 IP54 外壳设计（Blender PBR 爆炸图 DFA）</strong>：CNC <code>Al 7075-T651</code> + PC/ABS 关节环形驱动外壳（<code>Ø90×23.6 mm</code>，<code>85.6 g</code>，<code>73 s</code> DFA）与注塑 <code>UL 94 V-0 PC/ABS</code> 骨盆 15S4P 背板仓（<code>147×112×33.5 mm</code>，<code>165.8 g</code>，<code>11/11 DFM/DFA PASS</code>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_vision_rgbd_stairs.gif" alt="机载 RGB-D 相机与楼梯深度识别" width="520" />
</p>
<p align="center">
  <sub><strong>机载 RGB-D 相机与楼梯深度识别</strong>：第三人称 + <code>ego_rgbd_cam</code> RGB + 深度 — <code>stair_ascent (94%)</code>, <code>踏步高 0.17 m</code>, <code>距离 0.89 m</code></sub>
</p>

### 超轻量日常助行髋部机器人（`GaitLite-W1` Rev 6.0 · `2.44 kg` 实测质量 · `ANSUR II` `330–420 mm` · 仅限非承重辅助）

> 详细设计文档（韩语）：**[docs/GAITLITE_W1_DESIGN_SPEC.ko.md](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)**

<p align="center">
  <img src="assets/demo_lightweight_daily_hip_robot.gif" alt="GaitLite-W1 实测 2.44 kg 日常助行髋部外骨骼" width="840" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_manufacturing_drawings.png" alt="GaitLite-W1 Rev 2.0 剖面制造图与 BOM" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_cad_blueprint.png" alt="GaitLite-W1 Rev 2.0 正交 CAD 图纸" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet1_ga.png" alt="GaitLite-W1 ISO 128 Sheet 1 (GW1-GA-101)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet2_sections.png" alt="GaitLite-W1 ISO 128 Sheet 2 (GW1-SEC-201)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet3_parts.png" alt="GaitLite-W1 ISO 128 Sheet 3 (GW1-DET-301)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet4_exploded.png" alt="GaitLite-W1 ISO 128 Sheet 4 (GW1-EXP-401)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet5_motor_gears.png" alt="GaitLite-W1 ISO 128 Sheet 5 电机内部·14极转子·渐开线齿轮 Z=18/12/42 (GW1-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet6_bearings_fasteners.png" alt="GaitLite-W1 ISO 128 Sheet 6 6802ZZ·RU42 轴承与 ISO 4762 M2.5–M4 (GW1-BRG-601)" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_pcb_artwork.png" alt="GaitLite-4L 118x64 mm 4 层 2 oz 主板 KiCad 10.0.9 + Kelvin v0.2.6 Rust (Rev 3.3 Apple Matte Black + ENIG)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L Kelvin v0.2.6 棚拍级 3D PCB 渲染图 (Apple Matte Black + ENIG)" width="435" />
  <img src="assets/gaitlite_pcb_kelvin_studio-hero.png" alt="GaitLite-4L STM32G474 微距 3D 渲染图" width="435" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> 单一 4 层 2 oz 集成主板（<code>118×64 mm</code> · Rev 3.3 Apple Matte Black + ENIG · KiCad 10.0.9 + Kelvin v0.2.6）</strong>：官方封装 <code>208</code> 个 · <code>STM32G474RET6</code> + <code>2× DRV8316CR</code> + <code>STUSB4500</code> PD 3.0 + <strong><code>TI BQ25756RRVR</code></strong> + <code>nRF54L15</code> BLE 6.0 + <strong><code>ICM-42688-P</code> + <code>BMM350</code>（距电机 <code>54.45 mm</code>）</strong> + <code>J_ESTOP</code> + 4按键 + <code>3×FID / 5×ICT</code> · <strong><code>2,759</code> 条走线 · <code>359</code> 过孔 · <code>DRC/ERC: 0 Errors · 0 Unconnected</code>（64-sample Studio）</strong>。</sub>
</p>
<p align="center">
  <img src="assets/gaitlite_mold_and_3dp_dfm.png" alt="GaitLite-W1 注塑模具（.STEP）与 3D 打印（.3MF/.STL）DFM 交付包" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> 注塑模具（<code>.STEP</code>）&amp; 3D 打印（<code>.3MF</code>/<code>.STL</code>）DFM 交付包</strong>：模具 <code>3/3 PASS</code>・3DP <code>4/4 PASS</code>（<code>250×250 mm</code> 集成打印盘 <code>123.9 KB</code>）。</sub>
</p>

#### 分零件装配指南（作业指导书 — `gait-robot-assembly-guide`, ISO 13485）
<p align="center">
  <img src="assets/parts_assembly_guide_overview.png" alt="GaitLite-W1 与 12-DOF 临床外骨骼 ISO 13485 分零件装配指南总览海报" width="880" />
</p>
<p align="center">
  <sub><strong><code>gait-robot-assembly-guide</code> 已验证（<code>7/7 Unit Tests OK</code> · Pure Python 3 Stdlib）</strong>：<strong>GaitLite-W1</strong>（<code>51</code> PNs / <code>146</code> pcs · 9 步 · 156 分钟 · <a href="./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md">装配指南 KO</a>）· <strong>12-DOF 临床外骨骼</strong>（<code>160</code> PNs / <code>1,993</code> pcs · 7 模块 15 步 · 454 分钟 · <a href="./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md">装配指南 KO</a>）· 技能：<a href="./skills/gait-robot-assembly-guide/SKILL.md">SKILL.md</a>。</sub>
</p>

---

## 核心亮点

- **完全截瘫（SCI）12-DOF 与患者个性化人体尺寸** — 支持 X+Y 耦合 3D-LIPM 步态平衡、解析二连杆 IK/FK，并可显式覆盖骨盆宽度、躯干高度、大腿/小腿长度、踝关节高度、足部尺寸与体重。
- **安全 3 层 AI / LLM 集成** — 严格将 LLM 隔离在 1 kHz/原始力矩环路之外；提供边缘 NPU/GPU/CPU 延迟预算、5 项受限 JSON 语音工具规范、确定性增量/权限/防注入护栏及基于实测数据的 Perera MCID SOAP 临床报告。
- **多地形步态算法自动生成（5 模式）** — 面向 **平地（`level_walk`）、上坡（`ramp_ascent`）、下坡（`ramp_descent`，再生制动）、上楼梯（`stair_ascent`，`1.65×` 力矩/扩展 ROM）、下楼梯（`stair_descent`，防屈曲阻尼/再生制动）** 的 C1 余弦过渡 Python、零堆分配 **C++20** 与 **C99** 控制器，以及 HTML5 仿真器实时坡道/楼梯可视化。
- **一键生成正常步态矫正软件套件** — 面向 6 类步态障碍（`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`），自动生成介入前后对比 Python 仿真器、零堆分配 C++20 `ros2_control` 头文件、STM32 C99 头文件、可选 13 文件 ROS 2 功能包及 JSON 规范。
- **轻量化日常助行设备（`< 3 kg`）** — 鲍登线 Capstan 摩擦与软组织柔顺建模、`< 50 dBA` 低噪声指标、30–60 秒单人穿脱、极简传感器 5 模式分类器、BLE/签名 OTA。
- **完整硬件链路：PCB + 系统级电气线束** — 4 类机器人模块化 PCB 划分、三相 MOSFET/栅极驱动/开尔文采样电阻/直流母线电容计算、IPC-2221 线宽（`1/2/3 oz`）、BOM、KiCad DRC JSON、Ngspice `.cir`、`S×P` 锂电/磷酸铁锂电池包（`IEC 62133-2`）、AWG 往返压降（`≤ 2.5–3%`）、活动关节弯曲半径（`≥ 8× OD`）、防呆键控连接器、双通道常闭 E-Stop/STO 以及 Mermaid 单线系统图。
- **真实 3D 物理引擎（MuJoCo + Gazebo Sim）** — 含 `human_torso`、软组织 **pHRI** 绑定柔顺关节、双足 8 点 **GRF** `<touch>`/IMU 传感器与 `flat`/`slope`/`uneven` 地形的 MJCF；真实 `mj_contactForce`、`xfrc_applied` 推力与跌倒检测（已通过 `uv run --with mujoco` 验证）；以及含 `worlds/gait_lab.sdf` 与 `launch/gazebo_sim.launch.py`（`gz_ros2_control`）的 15 文件 ROS 2 功能包。
- **零外部依赖** — 所有 Python 脚本仅依赖 **Python 3 标准库**（`bpy` 仅在 Blender/MCP 中导入，`mujoco` 为可选）；TypeScript 桥接仅使用 **Bun 内置能力**。

---

## 全栈系统架构

```mermaid
flowchart LR
  A["控制与感知 (DOB/ESO/HZD/HOCBF)"] --> B["ROS 2 Jazzy/Humble (ros2_control 1 kHz)"]
  A --> C["机构与 Blender CAD (URDF / MJCF)"]
  C --> B
  C --> D["电控与 FOC 固件 (CAN-FD / EtherCAT)"]
  D --> E["模块化 PCB 与电机驱动 (KiCad / Ngspice)"]
  E --> F["系统电气与线束 (电池 / AWG / 急停)"]
  B --> S["交互式 Web 与 MuJoCo 3D 仿真器"]
  C --> S
  L["Edge AI 与 LLM 副驾驶 (3 层护栏)"] --> A
  L --> G
  S --> G["V&V / FMEA / 临床评估 (HIL / IEC / ISO / MCID)"]
  F --> G
```

---

## 22 项全栈技能矩阵

> 完整输入输出契约、CLI 参数、安全不变量与技能间数据流请参见 **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)**（韩语/英语技术标识）。

| # | 技能 | 全栈层级 | 入口文档 |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | 感知（**IMU `R_sb`/抗冲击 Madgwick/ZUPT** C++20/C99）、**踝足触地三重融合**、3D-LIPM/ICP/ZMP-MPC、AAN + HOCBF、12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 二自由度拉格朗日 CTC、透明模式、速度型 **DOB** 与 **ADRC/ESO**、**HZD 贝塞尔**、零堆分配 **C++20/C99 代码生成** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`**（`SystemInterface`, `ControllerInterface`）、`pluginlib`、Xacro、TF2、校验器 | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-design-blender`** | BLDC/QDD/谐波选型、**PCB 匹配外壳 CAD 与工厂 DFM/DFA**（`.STEP`/`.scad`/`bpy`/SOP）、Blender CAD、URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 5 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC、**C99 SVPWM/STO**、**专用 IC/MCU/CPU 选型（`DRV8353/LMG1210/TMC4671/STSPIN32G4`, `STM32G474/C2000/Jetson`）与烧录指南** | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 6 | **`gait-robot-pcb-hardware-design`** | **17-PCB（`8L/6L/4L/2L`）**、**真实逐引脚网表与多层 A\* 布线器（`2,372 segs / 1,088 vias`，7项DRC `0`／短路 `0`／飞线 `0`）**、KiCad 9/10 焊盘/网表/`lib_symbols` 与 **Specctra `.dsn`**、**Kelvin(`trykelvin.app`) / OpenPE / Backplane Works**、Cauer 热仿真 | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 7 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**、**100 kg+ 全栈协同设计**、**线缆 `I²t` 防火/预充/压接校验**、AWG（`≤ 2.5%`）、防呆连接器、E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 日常髋部/软体助行服、`< 50 dBA` UX、鲍登 Capstan、极简传感器 5 模式分类、BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 9 | **`gait-robot-validation-regulatory`** | HIL 测功台架与故障注入、ISO 14971 FMEA、IEC 60601-1/80601-2-78/62304 vs ISO 13482、Perera MCID 临床分析 | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 10 | **`gait-robot-interactive-simulator`** | 离线 **HTML5 Canvas** 60 FPS 步态/ZMP/HOCBF/E-Stop 仿真器 + **MuJoCo 3D**/stdlib 4 场景验证器 | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 11 | **`gait-robot-ai-llm-integration`** | 安全 3 层 **Edge AI/RL** 预算 + 受限 **LLM/VLM** 语音 JSON 工具护栏 + 实测 grounded SOAP 临床报告 | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 12 | **`gait-robot-vision-perception`** | 机载 **RGB-D/双目/ToF 相机** FOV 与隐私设计、深度 **楼梯/坡道/障碍物** 识别、迟滞与 IMU/FSR 回退 | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 13 | **`gait-robot-rl-sim2real`** | **Sim-to-Real 强化学习**、pHRI/执行器/地形 **域随机化**、Layer-0 **HOCBF 与 NaN/看门狗防护**、零堆 **C++20/C99 MLP** 导出 | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 14 | **`gait-robot-medical-certification`** | **MFDS / FDA 510(k) `PHL` / EU MDR** 认证路径 + **16 项门禁设计差距审计器**（`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP） | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 15 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** 疲劳与电偶腐蚀优化 + **eGaN vs Si**、中空轴封装 + **MISUMI KR / Mouser KR / DeviceMart / Eleparts 选型搜索与 6 文件 PCB/结构 BOM CSV 导出** | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |
| 16 | **`gait-robot-wireless-ble-mobile-control`** | **BLE 6.0/6.2 & Wi-Fi 6（`nRF54L15` / `ESP32-C5` + `nRF5340/52840/ESP32-S3/C6`）**、`2.44 GHz` `50 Ω` RF 布线与金属/CFRP U.FL 链路预算、KiCad 原理图、GATT 与 **零堆 C99 安全桥接** | [SKILL.md](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) |
| 17 | **`gait-robot-opensource-cad-cae-web3d`** | **12 仓库开源 CAD/CAE/Web3D**（`SolidCraft`、`FreeCAD`、`CadQuery`、`build123d`、`OpenSCAD`、`Pyleecan`、`Elmer`、`CalculiX`、`Three.js`、`glTF Transform`、`meshoptimizer`、`Model Viewer`）+ 轴径干涉传播测试 | [SKILL.md](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) |
| 18 | **`gait-robot-bearings-motors-and-drivetrain`** | **THK `RB`/`RU` 交叉滚子轴承（`ISO 281/76` `2M/dp`）**、定制电机制造与 **爆炸图 SVG/SOP**、市售电机（`AK80-9`、`RI70/80`、`Maxon`、`TQ ILM`、`Kollmorgen`）及 **8 项驱动器兼容性** | [SKILL.md](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) |
| 19 | **`gait-robot-3d-engineering-builds`** | **`@meta_pavy` 13 面板 3D 数字孪生 + 子系统剖视讲解器**（`36` 水密零件、`GA-01`/`GA-02` SVG、12 物理、`.3MF/.STL/.STEP/.GLB` 12 文件、**6 种 `subject.json` 剖视・原文引用核验・4 状态视觉 QA**） | [SKILL.md](./skills/gait-robot-3d-engineering-builds/SKILL.md) |
| 20 | **`gait-robot-esp32-nrf-firmware`** | **ESP32 & Nordic nRF 固件软件开发**（`nRF54L15/5340/52840` Zephyr/NCS + MCUboot A/B · `ESP32-C5/C6/S3` ESP-IDF v5.x + NimBLE · 双分区 OTA/RAM/BLE 预算 · 零堆 C99 `CRC-16`/OTA 门禁 · **Flutter BLE SDK**） | [SKILL.md](./skills/gait-robot-esp32-nrf-firmware/SKILL.md) |
| 21 | **`gait-robot-technical-drawings`** | **ISO 128 / 5457 / 7200 单色工程制图引擎**（`OCP.HLRBRep_Algo` 消隐、剖面线、爆炸图 BOM、`1–16 × A–M` 图幅分区、`.SVG/.PDF/.PNG` 自动导出） | [SKILL.md](./skills/gait-robot-technical-drawings/SKILL.md) |
| 22 | **`gait-robot-assembly-guide`** | **ISO 13485 分零件装配指南（Work Instructions）生成器**（100% BOM/eBOM 核对、Mermaid DAG、扭矩/Loctite 表、防呆设计、`ESD`/`G10 电偶隔离`/`Battery-Last` 校验、`.md/.json/.csv` 导出） | [SKILL.md](./skills/gait-robot-assembly-guide/SKILL.md) |
| 23 | **`gait-robot-comm-bus-signal-integrity`** | **步态机器人通信总线信号完整性（SI）与线束设计器**（`I2C/UART` 2 m 极限校验 · `CAN-FD 5 Mbps` split `60.4+60.4 Ω+4.7 nF` / `stub ≤ 0.10 m` · `RS-485 3.3 V` `470 Ω` 偏置 · `EtherCAT` 线束） | [SKILL.md](./skills/gait-robot-comm-bus-signal-integrity/SKILL.md) |

---

## 快速上手示例

### 1. 生成患者定制 12-DOF 完全截瘫（SCI）正常步态软件套件
```bash
python3 skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot
```

### 2. 导出同尺寸 12-DOF URDF（含 `<ros2_control>`）与 MuJoCo MJCF
```bash
python3 skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --ros2-control \
  --height 1.72 --mass 70 --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --foot-len 0.27 --foot-width 0.10 --out-dir ./my_sci_robot/models
```

### 3. 生成模块化 PCB、电机驱动 BOM、KiCad DRC 与 Ngspice `.cir`
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/pcb
```

### 4. 生成系统级电气方案：电池包、线束裁切表、引脚表与 Mermaid 单线图
```bash
python3 skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/electrical
```

### 5. 启动离线交互式 HTML5 Web 仿真器与 MuJoCo 3D 场景验证
```bash
# 无需安装额外依赖或联网，直接用浏览器打开
python3 skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py \
  --disorder complete_sci --out ./my_sci_robot/gait_simulator.html

# 自动验证 4 大场景 (flat_walk, push_perturbation, estop_fault, sensor_dropout)
python3 skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./my_sci_robot/models/gait_exo_complete_sci.xml --scenario all
```

---

## 深度研究知识库与规范文档（`docs/`）

| 文档 | 内容摘要 |
| :--- | :--- |
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **全部 25 项技能官方规范（`v1.42.0`）** — 全局不变量、I/O 契约、CLI 与验收门槛 |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI（Miller 2016）、卒中（Mehrholz 2020）、帕金森冻结步态（Kim 2024 *Nature Medicine*）、脑瘫蹲伏步态（Lerner 2017）、Perera（2006）MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins（2015）、Browning（2007）、**Mooney（2014）AF**、**Yandell（2017）**人机界面损耗、至 Luo（2024）的代谢节能研究脉络 |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | 气隙半径标度律、QDD/SEA 物理、**Näf（2019）**对准误差分类、Atalante 与 WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**、**Ames（2019）CBF**、**EES/BSI**（Wagner 2018; Lorach 2023）、Sim-to-Real RL 与 AMP |
| [05-open-source-mechanical-cae-and-eda-stack.md](./docs/05-open-source-mechanical-cae-and-eda-stack.md) | **14 仓库开源栈**：SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD、Pyleecan/Elmer/CalculiX、Three.js/glTF/meshopt/Model Viewer、**OpenPE & Backplane Works** |
| [06-electric-motor-and-driver-physics-research.md](./docs/06-electric-motor-and-driver-physics-research.md) | **电机与驱动器深层物理**：Seok(2015)、Yu(2020 `36s42p`)、麦克斯韦剪切、**Bertotti(1988)**、NdFeB 退磁、**Kolar & Round(2006)**、**Harnefors & Nee(1998)**、Si vs eGaN 与 Miller `dV/dt` |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16 个开源人形 RL / Sim2Real / VLA 仓库**：`IsaacLab`、`mujoco_playground`、`mujoco_menagerie`、`HumanoidBench`、`loco-mujoco`、`GMR`、`PHC`、`ASAP`、`HOVER`、`holosoma`、`Isaac-GR00T`、`unitree_sdk2`（标注旧版 Isaac Gym + 外骨骼 HOCBF 安全映射） |
| [08-ai-gemini-pcb-design-tips-and-ecosystem.md](./docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md) | **X.com 15 篇 PCB 实战技巧 · Gemini 电路/PCB · PrimePCB(`17.2%`/`44.1%`/`74.7%`) · 2026 GitHub AI-PCB 技能/MCP** |
| [09-wearable-gait-robot-ble-gatt-specification.md](./docs/09-wearable-gait-robot-ble-gatt-specification.md) | **穿戴式步态机器人 BLE GATT 规范与 `56` UUID 注册表**（`7a40xxxx-...` · C99/Dart/Swift/Kotlin 生成） |
| [10-joint-to-central-sensor-bus-architecture.md](./docs/10-joint-to-central-sensor-bus-architecture.md) | **关节↔中央主板两层传感器总线与距离/`I2C ≤ 400 pF` 检查规范**（`CAN-FD`/`EtherCAT`/`RS-422`/`SPI`/`UART`、`CRC-16` `16B/24B/20B` 与 ROS 2 编解码） |
| [11-interactive-cutaway-explainers-and-visual-qa.md](./docs/11-interactive-cutaway-explainers-and-visual-qa.md) | **子系统剖视讲解器・4 状态视觉 QA・原文引用核验**（`boraiks/illustrate` MIT 模式、6 种步态机器人子系统、配套技能指南） |
| [12-motor-angle-encoders-magnetic-offaxis-inductive.md](./docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md) | **电机角度编码器选型与检查器**（`AS5600`/`AS5047P`/`MT6835`/`TLE5012B`/`RM44` vs `RJ45`、`AksIM-2`/`iC-MU`/`IncOder`、8 项规则与 C99） |
| [13-gait-odometry-distance-speed-and-cadence.md](./docs/13-gait-odometry-distance-speed-and-cadence.md) | **实时步态里程计**（FK + ZUPT 融合、距离・速度・步幅・步频・`10MWT`/`6MWT`・C++20/C99） |
| [14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md](./docs/14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md) | **临床主 FSM・转向/后退・绊倒/打滑/跌倒恢复・阵挛抑制・人体尺寸传播**（拖脚集成・`6.5 Hz` 陷波・肌疲劳 AAN・ICP・跑步机/BWS） |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 18 项技能 + Antigravity 官方 Robotics / CAD / Blender 插件 7 阶段协同设计指南 |

---

## 安装方法（Claude Code · OpenAI Codex · Google Antigravity）

支持在三大编程智能体中**将全部 18 项技能作为完整插件一键安装**。

### 1. Claude Code

**通过 Marketplace 安装（推荐 — 在 Claude Code 对话框中执行）：**
```text
/plugin marketplace add JAICHANGPARK/gait-robotics-skills
/plugin install gait-robotics-skills@gait-robotics-skills
```

**或通过终端 CLI 安装：**
```bash
claude plugin marketplace add JAICHANGPARK/gait-robotics-skills
claude plugin install gait-robotics-skills@gait-robotics-skills
```

**免全局安装（本地开发模式加载）：**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
claude --plugin-dir ./gait-robotics-skills
```

输入 `/plugin` 检查安装状态，使用 `/gait-robotics-skills:<技能名>` 可显式调用指定技能。

### 2. OpenAI Codex

**Skills CLI（最快一行命令）：**
```bash
npx skills add JAICHANGPARK/gait-robotics-skills
```

**仓库／本地插件市场（`.agents/plugins/marketplace.json` + `.codex-plugin/plugin.json`）：**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
cd gait-robotics-skills && codex
# 在 /plugins 菜单中选择 "Gait Robotics Full-Stack Suite"
# （或将克隆路径注册至 ~/.agents/plugins/marketplace.json）
```

**手动链接技能目录（项目级或全局）：**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
# 项目级
mkdir -p .agents/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* .agents/skills/
# 全局（用户级）
mkdir -p ~/.codex/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* ~/.codex/skills/
```

### 3. Google Antigravity

**工作区插件安装（推荐）：**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git .agents/plugins/gait-robotics-skills
```

**全局插件安装（macOS / Linux）：**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git ~/.gemini/config/plugins/gait-robotics-skills
```

**全局插件安装（Windows PowerShell）：**
```powershell
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git "$env:USERPROFILE\.gemini\config\plugins\gait-robotics-skills"
```

完成后请在 Antigravity **Customizations → Plugins** 中启用 **Gait Robotics Full-Stack Suite**（若未立即显示请刷新或重启）。

### 4. 仅安装单项技能

将 `skills/<技能名>` 目录复制或软链至以下任意位置：
- `.agents/skills/`（跨智能体工作区）
- `~/.claude/skills/`（Claude Code）
- `~/.codex/skills/`（OpenAI Codex）
- `~/.gemini/config/skills/`（Google Antigravity）

---

## 使用指南（提示词与技能调用）

### 技能触发方式
- **自然语言自动调用（通用）：** 直接描述患者体型、步态障碍、电机/PCB、外壳或法规认证需求，智能体会自动匹配并运行对应零依赖计算器与代码生成器。
- **显式调用指定技能：**
  - **Claude Code：** `/gait-robotics-skills:<技能名>`（例如 `/gait-robotics-skills:gait-robotics-algorithms`）
  - **OpenAI Codex：** `$<技能名>`（例如 `$gait-robot-pcb-hardware-design`）
  - **Google Antigravity：** 在对话中直接提及技能名，或使用 `plugin.json` 内置推荐提示词

### 开箱即用实战提示词示例（6 选）

1. **成人 100 kg 完全截瘫（SCI）全栈协同设计**
   > "为体重 100 kg、身高 1.78 m 成人（骨盆宽 0.37 m、大腿 0.44 m、小腿 0.43 m、足长 0.28 m）设计 12-DOF 完全截瘫康复外骨骼，一次性生成 C++20/C99/ROS 2 控制包、同尺寸 URDF/MJCF、15S 电池与 AWG 线束，并运行 4 场景仿真验证。"
2. **电机驱动匹配、`.kicad_sch` 原理图与 FOC 固件**
   > "为 48 V / 峰值 60 A 的 QDD BLDC 执行器（相电感 45 µH）匹配电机驱动器，导出 7 模块 `.kicad_sch` 原理图与 BOM，推荐驱动芯片/MCU（`DRV8353RS`/`LMG1210`、`STM32G474`/`C2000`）与烧录调试步骤，并生成零堆分配 C99 FOC/SVPWM/STO 固件。"
3. **PCB 匹配外壳 CAD 与工厂装配（DFM/DFA）**
   > "围绕 96×96 mm 关节驱动 PCB 生成 IP54 铝合金 CNC 外壳（`.STEP`、`.scad`、Blender 脚本），包含 O 型圈槽、导热垫压缩率、防呆定位销、`+Z` 单向装配及 `FACTORY_ASSEMBLY_SOP.md`。"
4. **IMU 标定与足部接地三重融合**
   > "以零堆分配 C++20/C99 头文件生成 PCB 安装误差 `R_sb` 自动对齐、冲击门控 Madgwick 姿态解算、在线陀螺偏置/ZUPT、躯干倾角力矩补偿与踝关节/足底三重接触融合模块。"
5. **轻量化材料疲劳、GaN 器件与线缆防火审计**
   > "对比 CFRP T700、Al 7075-T6 与 Ti-6Al-4V 的 `10^7` 次循环 Goodman 疲劳与电偶腐蚀，对比中空轴封装 eGaN 与 Si MOSFET，并审计线束的 Onderdonk `I²t` 熔断、预充电及压接温升防火风险。"
6. **医疗器械认证路径与 16 项差距审计**
   > "整理基于 IEC 80601-2-78 的 MFDS / FDA 510(k)（`PHL`） / EU MDR 认证路线图，并结合我的机器人配置与 BOM 执行 16 项设计差距审计。"
7. **BLE 6.0/6.2 & Wi-Fi 6 无线硬件（`nRF54L15`/`ESP32-C5`）与安全手机控制**
   > "为铝合金外壳 12-DOF 外骨骼选型无线 SoC（BLE 6.0/6.2 `nRF54L15 NORA-B206` vs Wi-Fi 6 `ESP32-C5-WROOM-1`；兼容 `nRF5340/52840/ESP32-S3/C6`），校核 TX 突发电源/掉电与外置 U.FL 天线 `2.44 GHz` 链路余量，并导出 KiCad 9 原理图、BOM、BLE GATT 与零堆 C99 `CRC-16` 安全桥接头文件。"
8. **开源 CAD/CAE/Web3D 电机总成与轴径干涉传播测试**
   > "用 CadQuery/build123d/FreeCAD/OpenSCAD 生成分离命名零件并标注假设的中空轴电机总成，运行轴径 `+4 mm` 干涉传播测试，并导出 Pyleecan/CalculiX 模板、`gltf-transform`+`meshoptimizer` 优化脚本及区分视觉原型与仿真的 Three.js + `<model-viewer>` 预览。"
9. **关节轴承寿命（`ISO 281`）、电机制造装配图与市售电机/驱动兼容性**
   > "在 `120 Nm` 倾覆力矩下对比 `THK RU66` 与 `6806-2RS` 寿命与安全系数，推荐中空轴市售电机，校核与 `Elmo` / `EPOS4` / `ODrive Pro` / `Custom STM32G474+DRV8353` 的 8 项兼容性，并导出爆炸图 SVG 与装配 SOP。"
10. **韩国/全球器件搜索与 PCB/结构 BOM 导出（`MISUMI KR` · `Mouser KR` · `DeviceMart` · `Eleparts`）**
    > "生成 `complete_sci_12dof` 所需的 MISUMI Korea、Mouser KR、DeviceMart 与 Eleparts 官方搜索 URL（零爬虫），标注医疗 CoC 必选器件，并导出 6 文件 BOM 包（Mouser、韩国打样、JLCPCB SMT、MISUMI 结构件 CSV、JSON 与采购指南）。"

---

## 运行完整测试套件

```bash
# 运行全部 18 项技能单元测试（共 181 个测试）
for d in skills/*/scripts; do
  python3 -m unittest discover -s "$d" -p "test_*.py" -v
done

# 运行 TypeScript 桥接测试（共 6 项检查）
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

---

## 仓库目录结构

```text
gait-robotics-skills/
├── plugin.json                        # Antigravity 原生清单 (v1.42.0)
├── .claude-plugin/
│   ├── plugin.json                    # Claude Code 插件清单
│   └── marketplace.json               # Claude Code 市场目录
├── .codex-plugin/plugin.json          # OpenAI Codex 插件清单
├── .agents/plugins/marketplace.json   # OpenAI Codex 市场目录
├── .github/workflows/ci.yml           # 自动化 CI (Python 3.12 + Bun)
├── assets/logo.svg                    # 矢量图标
├── rules/AGENTS.md                    # 公共 SI / REP-103 / 软硬件安全规则
├── docs/                              # 深度研究论文整理 + SKILLS-SPECIFICATION.md
├── skills/                            # 18 项独立全栈技能
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE                            # MIT
├── README.md
├── README.ko.md
├── README.ja.md
└── README.zh.md
```

---

## 参与贡献

欢迎提交 Issue 与 PR！贡献前请阅读 [CONTRIBUTING.md](./CONTRIBUTING.md)。所有 Python 脚本需保持仅依赖标准库、遵循 SI 单位与 REP-103 坐标系，并仅引用经核实的论文与标准。

## 医疗与法规免责声明

本仓库内的全部理论、算法、电路/PCB/电气线束规范、3D 模型、URDF/MJCF、FMEA 模板及仿真器仅用于**教育、研究、仿真与早期原型开发**，**并非经认证的医疗器械**。在任何真实人体穿戴及商业化之前，必须完成专业 B-Rep CAD 公差/FEA、经认可实验室的 **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482** 测试、IRB 临床试验及监管部门（NMPA / FDA / MFDS / CE MDR）注册审批。

## 许可证

[MIT](./LICENSE)
