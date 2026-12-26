<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>面向临床步态康复机器人与轻量化（&lt; 3 kg）日常助行外骨骼的 18 项全栈智能体技能插件套件</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.31.0-06B6D4?style=flat-square" alt="Version v1.31.0" />
  <img src="https://img.shields.io/badge/skills-18%20Full--Stack-0EA5E9?style=flat-square" alt="18 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-181%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="181 Python + 6 TS Tests" />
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
  <sub><strong>使用本技能套件即可完成完整的产品级 3D 临床仿真</strong>：Blender PBR 穿戴式外骨骼 + <strong>左右物理治疗师陪同保护</strong> + 全流程训练（<strong>坐姿穿戴 → 起立 → 深蹲肌力训练 → 坐下 → 4类步态障碍定制步行训练</strong>）+ 实时 3D 轨迹线与关节角/GRF 遥测曲线。</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="真实 OpenCASCADE B-Rep ASM-200A 中空轴 QDD 执行器（102 实体）· 交叉滚子轴承 · 行星齿轮 · FOC 驱动板" width="840" />
</p>
<p align="center">
  <sub><strong>真实 B-Rep 中空轴 QDD 执行器（<code>asm200_qdd_joint_actuator.step</code> · Build123d / OpenCASCADE + Blender 5.3 PBR）</strong>：<strong><code>102</code> 个有效实体</strong>（<code>24</code> 散热鳍片 · <code>RB9016</code> ±45° 交叉滚子 · <code>Z=54/30/12</code> 行星 · <code>PCD52</code> <code>M5</code>+<code>Ø4</code> 销 · <code>2× Ti-6Al-4V</code> 限位 · <code>24 V</code> 抱闸 · <code>JointRing-6L</code>）+ <strong>40 kHz SVPWM</strong>。</sub>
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
  <sub><strong>PCB 分层覆铜版图拆解</strong>：上排 <strong><code>PelvicHub-8L</code> 全 8 层</strong>（<code>F.Cu</code>–<code>B.Cu</code>，分割 <code>PGND+ISO_GND</code> · <code>H7↔LAN9252</code> HBI/<code>100 Ω</code> EtherCAT · <code>48V+3V3</code> · BLE/GRF · <code>AGND</code>），下排 <strong><code>JointRing-6L</code> 全 6 层</strong>（TI SLVA959 栅极 · <code>PGND</code> · <code>48 V</code> · <code>U/V/W</code>+Kelvin · EtherCAT · 散热）。</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="单板电路特写巡览：PelvicHub-8L · JointRing-6L · FootGRF-4L · CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>各电路板独立特写巡览（KiCad 9 风格覆铜焊盘 + 单独 Blender 3D）</strong>：<code>PelvicHub-8L</code>（<code>799</code> 走线, <code>72</code> 电容）· <code>JointRing-6L</code>（<code>942</code> 走线, <code>56</code> 电容, <code>Ø26 mm</code>）· <code>FootGRF-4L</code>（<code>208</code> 走线, <code>20</code> 电容）· <code>CrutchUI-2L</code>（<code>63</code> 走线, <code>5</code> 电容）。</sub>
</p>

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="硬件框架与4部位调节机构 CAD 图纸板（5种零干涉 B-Rep STEP）" width="880" />
</p>
<p align="center">
  <sub><strong>硬件框架与4部位调节机构 CAD 图纸板（<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>）</strong>：OpenCASCADE <code>.STEP</code> 5种（<code>ASM-100/200A/300/400/500</code> · <strong><code>328</code> 实体 · 零干涉</strong>）— 骨盆 <code>310–430</code> · 大腿 <code>360–480</code> · 小腿 <code>340–460</code> · 鞋 <code>220–300</code> / 踝高 <code>65–95</code> / 宽 <code>85–112 mm</code>。</sub>
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="4幕微距调节机构细节 GIF（零干涉 B-Rep STL）" width="840" />
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="真实 OpenCASCADE B-Rep 1,981 零件穿戴式外骨骼调节机构与 ASM-100 IP54 骨盆爆炸图" width="840" />
</p>
<p align="center">
  <sub><strong>真实 B-Rep 穿戴式外骨骼 &amp; 1,981 零件主 eBOM（<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>）</strong>：<strong><code>7</code> 大模块 · <code>157</code> 料号 · 共 <code>1,981</code> 零件（ISO 紧固件 <code>1,004</code> 个）· <code>26.41 kg</code></strong> · <strong><code>155–195 cm</code> 三轴伸缩</strong> + <code>ASM-100</code> <code>PC/ABS</code> IP54 骨盆爆炸图。</sub>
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
  <sub><strong>机载 RGB-D 相机 &amp; 楼梯深度识别</strong>：第三人称 + <code>ego_rgbd_cam</code> RGB + 深度 — <code>stair_ascent (94%)</code>, <code>踏步高 0.17 m</code>, <code>距离 0.89 m</code></sub>
</p>

### 超轻量日常助行髋部机器人（`GaitLite-W1` Rev 2.0 · `1.92 kg` Factory-DFM 全栈设计）

> 详细设计文档（韩语）：**[docs/GAITLITE_W1_DESIGN_SPEC.ko.md](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)**

<p align="center">
  <img src="assets/demo_lightweight_daily_hip_robot.gif" alt="GaitLite-W1 Rev 2.0 超轻量 1.92 kg 日常助行髋部外骨骼 3 幕 PBR 演示 GIF" width="840" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> Rev 2.0 日常助行髋部机器人（<code>docs/GAITLITE_W1_DESIGN_SPEC.ko.md</code>）</strong>：对标 WIRobotics WIM S/EX、Samsung Bot Fit、Hypershell Carbon X、Dnsys X1 与 Angel Suit H10 — <strong><code>1,922.2 g</code>（51 行 BOM）</strong> · <strong><code>205</code> 单一实体／<code>3,487</code> 面／<code>0</code> 干涉／<code>1</code> 个完全连接装配体</strong> · <strong><code>62</code> 颗 ISO DIN 912 SHCS</strong> · <strong><code>11</code> 个独立加工 <code>.STEP</code> + <code>4</code> 个 CNC <code>.DXF</code></strong> · <strong>DFM 门禁 <code>9/9 PASS</code></strong>。</sub>
</p>

<p align="center">
  <img src="assets/lightweight_hip_manufacturing_drawings.png" alt="GaitLite-W1 Rev 2.0 剖面制造图（Section A-A QDD、Section B-B 外壳/O型圈/磁吸底座、Detail C 开槽腿托/卡扣）与 51 行工厂 BOM" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 2.0 剖面制造图与 51 行工厂 BOM（<code>manufacturing_bom.csv</code>）</strong>：<strong>Section A-A</strong>（<code>Ø68×26 mm</code> QDD 16 件内部叠层：定子・12 线圈・<code>14× N52SH</code>・<code>6802ZZ</code>・<code>AS5047P</code>・6:1 行星・双滚道 <code>RU42</code>）・<strong>Section B-B</strong>（<code>2.5 mm</code> PC/ABS 壳体・<code>IP54</code> O 型圈・4 针弹簧针底座）・<strong>Detail C</strong>（<code>34×4.0 mm</code> 织带槽 <code>PA12-CF30</code> 腿托・<code>32 mm</code> 环绕绑带・3 杠梯扣・分体磁吸快扣）・<strong><code>1,922.2 g</code>／<code>62</code> 颗 ISO DIN 912 SHCS／<code>11</code> 个 <code>.STEP</code>／<code>4</code> 个 CNC <code>.DXF</code></strong>。</sub>
</p>

<p align="center">
  <img src="assets/lightweight_hip_cad_blueprint.png" alt="GaitLite-W1 Rev 2.0 正交 CAD 图纸、1.92 kg 质量预算与商业产品对标表" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_pcb_artwork.png" alt="GaitLite-4L 88x46 mm 4 层 2 oz 单一主板 A* 零短路布线图" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> 单一 4 层 2 oz 集成主板（<code>88×46 mm</code>）</strong>：<code>STM32G474</code> + <code>2× DRV8316CR</code> + <code>BQ25792</code> USB-C PD 65 W + <code>nRF54L15</code> BLE 6.0 + <code>ICM-42688-P</code> · <strong><code>436</code> 条 A* 走线・<code>199</code> 过孔・短路 <code>0</code>・未布线 <code>0</code></strong>。</sub>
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

## 18 项全栈技能矩阵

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
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 日常髋部/软体助行服、**腰/大腿绑带与压力计算（`waist_thigh_belt_sizing.py`）**、**Factory-DFM 门禁（`dfm_manufacturing_audit.py`）**、`< 50 dBA` UX、鲍登 Capstan、极简传感器 5 模式、BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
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
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **全部 18 项技能官方规范（`v1.31.0`）** — 全局不变量、I/O 契约、CLI 与验收门槛 |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI（Miller 2016）、卒中（Mehrholz 2020）、帕金森冻结步态（Kim 2024 *Nature Medicine*）、脑瘫蹲伏步态（Lerner 2017）、Perera（2006）MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins（2015）、Browning（2007）、**Mooney（2014）AF**、**Yandell（2017）**人机界面损耗、至 Luo（2024）的代谢节能研究脉络 |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | 气隙半径标度律、QDD/SEA 物理、**Näf（2019）**对准误差分类、Atalante 与 WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**、**Ames（2019）CBF**、**EES/BSI**（Wagner 2018; Lorach 2023）、Sim-to-Real RL 与 AMP |
| [05-open-source-mechanical-cae-and-eda-stack.md](./docs/05-open-source-mechanical-cae-and-eda-stack.md) | **14 仓库开源栈**：SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD、Pyleecan/Elmer/CalculiX、Three.js/glTF/meshopt/Model Viewer、**OpenPE & Backplane Works** |
| [06-electric-motor-and-driver-physics-research.md](./docs/06-electric-motor-and-driver-physics-research.md) | **电机与驱动器深层物理**：Seok(2015)、Yu(2020 `36s42p`)、麦克斯韦剪切、**Bertotti(1988)**、NdFeB 退磁、**Kolar & Round(2006)**、**Harnefors & Nee(1998)**、Si vs eGaN 与 Miller `dV/dt` |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16 个开源人形 RL / Sim2Real / VLA 仓库**：`IsaacLab`、`mujoco_playground`、`mujoco_menagerie`、`HumanoidBench`、`loco-mujoco`、`GMR`、`PHC`、`ASAP`、`HOVER`、`holosoma`、`Isaac-GR00T`、`unitree_sdk2`（标注旧版 Isaac Gym + 外骨骼 HOCBF 安全映射） |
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
├── plugin.json                        # Antigravity 原生清单 (v1.31.0)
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
