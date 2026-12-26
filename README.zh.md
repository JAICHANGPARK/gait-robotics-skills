<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>面向临床步态康复机器人与轻量化（&lt; 3 kg）日常助行外骨骼的 15 项全栈智能体技能插件套件</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.22.0-06B6D4?style=flat-square" alt="Version v1.22.0" />
  <img src="https://img.shields.io/badge/skills-15%20Full--Stack-0EA5E9?style=flat-square" alt="15 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-137%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="137 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/dependencies-zero%20external-6366F1?style=flat-square" alt="Zero External Dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="./README.md">English</a> ·
  <a href="./README.ko.md">한국어</a> ·
  <a href="./README.ja.md">日本語</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">技能规范文档</a> ·
  <a href="./docs/README.md">深度研究文档</a> ·
  <a href="./CONTRIBUTING.md">贡献指南</a>
</p>

---

> 一套独立、可分享、支持 **Google Antigravity**、**Claude Code** 与 **OpenAI Codex** 的跨智能体插件套件，覆盖从 **感知与主动控制算法、零堆分配 C++20/C99 代码生成、ROS 2 `ros2_control`** 到 **机构与 Blender CAD / URDF / MJCF**、**FOC 固件、模块化 PCB 与电机驱动硬件（IPC-2221 / KiCad / Ngspice）、系统级电气线束与电池/急停设计**、**轻量化日常穿戴体验**、**离线 HTML5 / MuJoCo 3D 仿真** 以及 **HIL / 法规 / 临床 MCID 验证** 的完整研发链路。

---

## 实时 MuJoCo 3D 与机载 RGB-D 视觉演示

<table>
  <tr>
    <th align="center">100 kg 完全截瘫（SCI）12-DOF 物理仿真</th>
    <th align="center">机载 RGB-D 相机与楼梯深度识别</th>
  </tr>
  <tr>
    <td align="center"><img src="assets/demo_mujoco_3d_sim.gif" alt="100 kg SCI 12-DOF MuJoCo 3D Simulation" width="430" /></td>
    <td align="center"><img src="assets/demo_vision_rgbd_stairs.gif" alt="Live Onboard RGB-D Stair Detection" width="430" /></td>
  </tr>
  <tr>
    <td align="center"><sub>主动屈膝平衡 · <code>+80 N</code> 推力恢复 · <code>&lt; 1 ms</code> 抱闸锁定 (<code>GRF 697.6 / 697.5 N</code>)</sub></td>
    <td align="center"><sub>第三人称 + <code>ego_rgbd_cam</code> RGB + 深度: <code>stair_ascent (94%)</code>, <code>踏步高 0.17 m</code>, <code>距离 0.89 m</code></sub></td>
  </tr>
</table>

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

## 15 项全栈技能矩阵

> 完整输入输出契约、CLI 参数、安全不变量与技能间数据流请参见 **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)**（韩语/英语技术标识）。

| # | 技能 | 全栈层级 | 入口文档 |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | 感知（**IMU `R_sb`/抗冲击 Madgwick/ZUPT** C++20/C99）、**踝足触地三重融合**、3D-LIPM/ICP/ZMP-MPC、AAN + HOCBF、12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 二自由度拉格朗日 CTC、透明模式、速度型 **DOB** 与 **ADRC/ESO**、**HZD 贝塞尔**、零堆分配 **C++20/C99 代码生成** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`**（`SystemInterface`, `ControllerInterface`）、`pluginlib`、Xacro、TF2、校验器 | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-design-blender`** | BLDC/QDD/谐波选型、**PCB 匹配外壳 CAD 与工厂 DFM/DFA**（`.STEP`/`.scad`/`bpy`/SOP）、Blender CAD、URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 5 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC、**C99 SVPWM/STO**、**专用 IC/MCU/CPU 选型（`DRV8353/LMG1210/TMC4671/STSPIN32G4`, `STM32G474/C2000/Jetson`）与烧录指南** | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 6 | **`gait-robot-pcb-hardware-design`** | 模块化 PCB（A–E）、**电机驱动匹配与 7 模块 `.kicad_sch`**、**Cauer RC 热仿真**、**AI 布局布线** | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 7 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**、**100 kg+ 全栈协同设计**、**线缆 `I²t` 防火/预充/压接校验**、AWG（`≤ 2.5%`）、防呆连接器、E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 日常髋部/软体助行服、`< 50 dBA` UX、鲍登 Capstan、极简传感器 5 模式分类、BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 9 | **`gait-robot-validation-regulatory`** | HIL 测功台架与故障注入、ISO 14971 FMEA、IEC 60601-1/80601-2-78/62304 vs ISO 13482、Perera MCID 临床分析 | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 10 | **`gait-robot-interactive-simulator`** | 离线 **HTML5 Canvas** 60 FPS 步态/ZMP/HOCBF/E-Stop 仿真器 + **MuJoCo 3D**/stdlib 4 场景验证器 | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 11 | **`gait-robot-ai-llm-integration`** | 安全 3 层 **Edge AI/RL** 预算 + 受限 **LLM/VLM** 语音 JSON 工具护栏 + 实测 grounded SOAP 临床报告 | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 12 | **`gait-robot-vision-perception`** | 机载 **RGB-D/双目/ToF 相机** FOV 与隐私设计、深度 **楼梯/坡道/障碍物** 识别、迟滞与 IMU/FSR 回退 | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 13 | **`gait-robot-rl-sim2real`** | **Sim-to-Real 强化学习**、pHRI/执行器/地形 **域随机化**、Layer-0 **HOCBF 与 NaN/看门狗防护**、零堆 **C++20/C99 MLP** 导出 | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 14 | **`gait-robot-medical-certification`** | **MFDS / FDA 510(k) `PHL` / EU MDR** 认证路径 + **16 项门禁设计差距审计器**（`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP） | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 15 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** `10^7` 疲劳与电偶腐蚀优化 + **eGaN vs Si MOSFET**、中空轴走线封装与采购指南 | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |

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
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **全部 15 项技能官方规范（`v1.22.0`）** — 全局不变量、I/O 契约、CLI 与验收门槛 |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI（Miller 2016）、卒中（Mehrholz 2020）、帕金森冻结步态（Kim 2024 *Nature Medicine*）、脑瘫蹲伏步态（Lerner 2017）、Perera（2006）MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins（2015）、Browning（2007）、**Mooney（2014）AF**、**Yandell（2017）**人机界面损耗、至 Luo（2024）的代谢节能研究脉络 |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | 气隙半径标度律、QDD/SEA 物理、**Näf（2019）**对准误差分类、Atalante 与 WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**、**Ames（2019）CBF**、**EES/BSI**（Wagner 2018; Lorach 2023）、Sim-to-Real RL 与 AMP |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 15 项技能 + Antigravity 官方 Robotics / CAD / Blender 插件 7 阶段协同设计指南 |

---

## 跨智能体插件安装

- **完整插件包安装（推荐）：**
  - **Google Antigravity（工作区）：** 复制或软链至 `<project>/.agents/plugins/gait-robotics-skills`
  - **Google Antigravity（全局）：** `~/.gemini/config/plugins/gait-robotics-skills`
  - **Claude Code / OpenAI Codex：** 加载 `.claude-plugin/plugin.json` 或 `.codex-plugin/plugin.json`
- **单项技能安装：** 将 `skills/` 下任意目录复制或软链至 `.agents/skills/`（或 `~/.gemini/config/skills/`、`~/.claude/skills/`、`~/.codex/skills/`）。

---

## 运行完整测试套件

```bash
# 运行全部 15 项技能单元测试（共 137 个测试）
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
├── plugin.json                        # Antigravity 原生清单 (v1.22.0)
├── .claude-plugin/plugin.json         # Claude Code 清单
├── .codex-plugin/plugin.json          # OpenAI Codex 清单
├── .github/workflows/ci.yml           # 自动化 CI (Python 3.12 + Bun)
├── assets/logo.svg                    # 矢量图标
├── rules/AGENTS.md                    # 公共 SI / REP-103 / 软硬件安全规则
├── docs/                              # 深度研究论文整理 + SKILLS-SPECIFICATION.md
├── skills/                            # 15 项独立全栈技能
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
