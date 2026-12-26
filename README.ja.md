<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>臨床用歩行リハビリテーションロボット・軽量（&lt; 3 kg）日常歩行アシスト機器のための 18 種フルスタック・エージェントスキルスイート</strong>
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
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">スキル仕様書</a> ·
  <a href="./docs/README.md">ディープリサーチ文書</a> ·
  <a href="./CHANGELOG.md">変更履歴</a> ·
  <a href="./CONTRIBUTING.md">コントリビューション</a>
</p>

---

> **Google Antigravity**、**Claude Code**、**OpenAI Codex** でそのまま利用できる独立型クロスエージェント・プラグインスイートです。**知覚・能動制御アルゴリズム、ゼロヒープ C++20/C99 コード生成、ROS 2 `ros2_control`** から、**機構・Blender CAD・URDF/MJCF**、**FOC ファームウェア・モジュール型 PCB/モータドライバ（IPC-2221/KiCad/Ngspice）・システム電装部（バッテリー/ハーネス/コネクタ/E-Stop）**、**軽量日常装着 UX**、**オフライン HTML5 / MuJoCo 3D シミュレーション**、**HIL・規制・臨床 MCID 検証**までを一貫してカバーします。

---

## リアルタイム臨床 3D シミュレーション実演

<p align="center">
  <img src="assets/system_master_blueprint.png" alt="歩行リハビリ外骨格 システム全体マスター設計図 (17 PCBs, 12-DOF, 二重電源, 15x IMU, BLE 6.0/6.2, 16x TC2030 SWD, 794 PDN コンデンサ)" width="880" />
</p>
<p align="center">
  <sub><strong>全体システム・マスター設計図</strong>：<code>100–240 VAC 2×MOPP</code> + <code>48 V 15S4P LiFePO4</code> 二重電源・<strong>BLE 6.0/6.2 / Wi-Fi 6（<code>nRF54L15</code> / <code>ESP32-C5</code>）</strong>スマホ連携・<strong><code>15× ICM-42688-P</code> IMU</strong>・<strong><code>16× TC2030</code> ポゴピン SWD</strong>・<strong><code>794</code> 個の PDN コンデンサ</strong>（<code>Z_pdn &lt; 99 mΩ</code>）・二重化 NC STO。</sub>
</p>

<p align="center">
  <img src="assets/demo_wearable_clinical_rehab.gif" alt="102 kg 装着型 12-DOF 臨床リハビリ外骨格 + 左右理学療法士介助 3D シミュレーション" width="860" />
</p>
<p align="center">
  <sub><strong>本スキルスイートでここまで本格的な 3D 臨床シミュレーションを構築できます</strong>：Blender PBR 装着型外骨格 + <strong>左右の理学療法士による介助同行</strong> + 全臨床フロー（<strong>着座装着 → 起立 → スクワット筋力訓練 → 着座 → 4大歩行障害別 歩行訓練</strong>）+ リアルタイム 3D 軌跡トレイル・関節角/GRF グラフ。</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="OpenCASCADE B-Rep ASM-200A 中空軸 QDD アクチュエータ（102 ソリッド）・クロスローラ軸受・遊星ギア・FOC ドライバ" width="840" />
</p>
<p align="center">
  <sub><strong>実 B-Rep 中空軸 QDD アクチュエータ（<code>asm200_qdd_joint_actuator.step</code>・Build123d / OpenCASCADE + Blender 5.3 PBR）</strong>：<strong>有効ソリッド <code>102</code> 個</strong>（冷却フィン <code>24</code>・<code>RB9016</code> ±45° クロスローラ・<code>Z=54/30/12</code> 遊星・<code>PCD52</code> <code>M5</code>+<code>Ø4</code> ピン・<code>2× Ti-6Al-4V</code> 終端ストッパ・<code>24 V</code> ブレーキ・<code>JointRing-6L</code>）＋ <strong>40 kHz SVPWM</strong>。</sub>
</p>

<p align="center">
  <img src="assets/demo_circuit_pcb_artwork.gif" alt="17-PCB GaitExo-17PCB-Suite-v5 (8L/6L/4L/2L) A3 回路図・パッド基準チップ間配線 2D PCB・Blender 3D" width="840" />
</p>
<p align="center">
  <sub><strong>17-PCB 臨床歩行外骨格フルスタック EDA スイート（<code>full_eda_board_generator.py</code>）</strong>：A3 回路図 3 枚・<strong><code>15× ICM-42688-P</code></strong>・<strong>BLE 6.0/6.2 <code>nRF54L15</code></strong>・<strong><code>16× TC2030</code> SWD</strong>・<strong><code>153/794</code> PDN コンデンサ</strong>・<strong><code>2,012</code> パッド基準チップ間配線 / <code>1,225</code> ビア / <code>22</code> 銅箔ゾーン</strong>（<code>ERC 0 · DRC 0 · Unrouted 0</code>）。</sub>
</p>

<p align="center">
  <img src="assets/pcb_layer_by_layer_breakdown.png" alt="PCB レイヤ別銅箔アートワーク分解図：PelvicHub-8L 全8層・JointRing-6L 全6層" width="880" />
</p>
<p align="center">
  <sub><strong>PCB レイヤ別銅箔アートワーク分解図</strong>：上段 <strong><code>PelvicHub-8L</code> 全 8 層</strong>（<code>F.Cu</code>〜<code>B.Cu</code>、分割 <code>PGND+ISO_GND</code>・<code>H7↔LAN9252</code> HBI/<code>100 Ω</code> EtherCAT・<code>48V+3V3</code>・BLE/GRF・<code>AGND</code>）、下段 <strong><code>JointRing-6L</code> 全 6 層</strong>（TI SLVA959 ゲート・<code>PGND</code>・<code>48 V</code>・<code>U/V/W</code>+Kelvin・EtherCAT・放熱）。</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="個別回路基板クローズアップ：PelvicHub-8L・JointRing-6L・FootGRF-4L・CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>基板別クローズアップ（KiCad 9 風銅箔ゾーン・パッド + 単独 Blender 3D）</strong>：<code>PelvicHub-8L</code>（<code>799</code> 配線, <code>72</code> caps）・<code>JointRing-6L</code>（<code>942</code> 配線, <code>56</code> caps, <code>Ø26 mm</code>）・<code>FootGRF-4L</code>（<code>208</code> 配線, <code>20</code> caps）・<code>CrutchUI-2L</code>（<code>63</code> 配線, <code>5</code> caps）。</sub>
</p>

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="ハードウェアフレーム & 4部位調節機構 CAD 図面プレート（5種無干渉 B-Rep STEP）" width="880" />
</p>
<p align="center">
  <sub><strong>ハードウェアフレーム &amp; 4部位調節機構 CAD 図面プレート（<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>）</strong>：OpenCASCADE <code>.STEP</code> 5種（<code>ASM-100/200A/300/400/500</code>・<strong><code>328</code> ソリッド・干渉 <code>0</code></strong>）— 骨盤 <code>310–430</code>・大腿 <code>360–480</code>・下腿 <code>340–460</code>・靴 <code>220–300</code> / 足関節高 <code>65–95</code> / 幅 <code>85–112 mm</code>。</sub>
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="4幕マクロ調節機構ディテール GIF（無干渉 B-Rep STL）" width="840" />
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="OpenCASCADE B-Rep 1,981 部品 装着型外骨格サイズ調整・ASM-100 IP54 骨盤分解図" width="840" />
</p>
<p align="center">
  <sub><strong>実 B-Rep 装着型外骨格 &amp; 1,981 部品マスター eBOM（<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>）</strong>：<strong><code>7</code> モジュール・<code>157</code> 品番・総 <code>1,981</code> 部品（ISO 締結部品 <code>1,004</code> 個）・<code>26.41 kg</code></strong>・<strong><code>155–195 cm</code> 3 軸伸縮</strong>＋<code>ASM-100</code> <code>PC/ABS</code> IP54 骨盤分解図。</sub>
</p>

<p align="center">
  <img src="assets/demo_hardware_enclosure_cad.gif" alt="Blender PBR 3D 機構・IP54 エンクロージャ分解/組立 DFA CAD" width="840" />
</p>
<p align="center">
  <sub><strong>3D ハードウェア &amp; IP54 エンクロージャ設計（Blender PBR 分解 DFA）</strong>：CNC <code>Al 7075-T651</code> + PC/ABS 関節リング型ドライバ筐体（<code>Ø90×23.6 mm</code>・<code>85.6 g</code>・<code>73 s</code> DFA）および成形 <code>UL 94 V-0 PC/ABS</code> 骨盤 15S4P バックプレーン筐体（<code>147×112×33.5 mm</code>・<code>165.8 g</code>・<code>11/11 DFM/DFA PASS</code>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_vision_rgbd_stairs.gif" alt="車載 RGB-D カメラおよび階段深度認識" width="520" />
</p>
<p align="center">
  <sub><strong>車載 RGB-D カメラ &amp; 階段深度認識</strong>：3人称 + <code>ego_rgbd_cam</code> RGB + 深度 — <code>stair_ascent (94%)</code>, <code>蹴上げ 0.17 m</code>, <code>距離 0.89 m</code></sub>
</p>

### 超軽量日常歩行アシストロボット（`GaitLite-W1` Rev 2.0 · `1.92 kg` Factory-DFM フルスタック）

> 詳細設計書（韓国語）：**[docs/GAITLITE_W1_DESIGN_SPEC.ko.md](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)**

<p align="center">
  <img src="assets/demo_lightweight_daily_hip_robot.gif" alt="GaitLite-W1 Rev 2.0 超軽量 1.92 kg 日常歩行アシスト股関節ウェアラブル 3幕 PBR デモ GIF" width="840" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> Rev 2.0 日常歩行アシスト股関節ロボット（<code>docs/GAITLITE_W1_DESIGN_SPEC.ko.md</code>）</strong>：WIRobotics WIM S/EX・Samsung Bot Fit・Hypershell Carbon X・Dnsys X1・Angel Suit H10 ベンチマーク反映 — <strong><code>1,922.2 g</code>（51行 BOM）</strong>・<strong><code>205</code> 単一ソリッド／<code>3,487</code> 面／干渉 <code>0</code>／完全結合 <code>1</code> アセンブリ</strong>・<strong><code>62</code> ISO DIN 912 SHCS</strong>・<strong>個別加工 <code>.STEP</code> 11種＋CNC <code>.DXF</code> 4種</strong>・<strong>DFM ゲート <code>9/9 PASS</code></strong>。</sub>
</p>

<p align="center">
  <img src="assets/lightweight_hip_manufacturing_drawings.png" alt="GaitLite-W1 Rev 2.0 断面製造図（Section A-A QDD、Section B-B クラムシェル/Oリング/ドック、Detail C スロット付パドル/バックル）および 51行工場 BOM" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 2.0 断面製造図 &amp; 51行工場 BOM（<code>manufacturing_bom.csv</code>）</strong>：<strong>Section A-A</strong>（<code>Ø68×26 mm</code> QDD 16点内部スタック：ステータ・12コイル・<code>14× N52SH</code>・<code>6802ZZ</code>・<code>AS5047P</code>・6:1遊星・2レース <code>RU42</code>）・<strong>Section B-B</strong>（<code>2.5 mm</code> PC/ABS クラムシェル・<code>IP54</code> Oリング・4ピンポゴドック）・<strong>Detail C</strong>（<code>34×4.0 mm</code> スロット付 <code>PA12-CF30</code> パドル・<code>32 mm</code> ラップストラップ・3バーラダーロック・2部品マグネットバックル）・<strong><code>1,922.2 g</code>／<code>62</code> ISO DIN 912 SHCS／個別 <code>.STEP</code> 11種／CNC <code>.DXF</code> 4種</strong>。</sub>
</p>

<p align="center">
  <img src="assets/lightweight_hip_cad_blueprint.png" alt="GaitLite-W1 Rev 2.0 正投影 CAD 図面・1.92 kg 質量予算・市販品ベンチマーク比較表" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_pcb_artwork.png" alt="GaitLite-4L 88x46 mm 4層 2 oz 単一メインボード A* ゼロ短絡アートワーク" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> 単一 4層 2 oz 統合メインボード（<code>88×46 mm</code>）</strong>：<code>STM32G474</code> + <code>2× DRV8316CR</code> + <code>BQ25792</code> USB-C PD 65 W + <code>nRF54L15</code> BLE 6.0 + <code>ICM-42688-P</code> · <strong><code>436</code> A* 配線・<code>199</code> ビア・短絡 <code>0</code>・未配線 <code>0</code></strong>。</sub>
</p>

---

## 主な特徴

- **完全麻痺（SCI）12-DOF & 患者別人体寸法** — X+Y 連成 3D-LIPM バランス、解析的 2 リンク IK/FK、骨盤幅・体幹高・大腿/下腿長・足関節高・足サイズ・体重の個別オーバーライドに対応。
- **安全な 3 層 AI / LLM 統合** — LLM を 1 kHz/生トルク制御から完全分離。Edge NPU/GPU/CPU 遅延予算、5 種の制限付き JSON 音声ツール、決定論的差分/権限/インジェクションガードレール、根拠ベース Perera MCID SOAP 臨床レポート。
- **多地形歩行アルゴリズム自動生成（5 モード）** — **平地（`level_walk`）・坂道上り（`ramp_ascent`）・坂道下り（`ramp_descent`、回生）・階段上り（`stair_ascent`、`1.65×` トルク/拡張 ROM）・階段下り（`stair_descent`、回生/屈曲防止減衰）**向け C1 コサイン補間 Python・ゼロヒープ **C++20**・**C99** 制御器および Web シミュレータの坂道/階段描画。
- **ワンコマンド正常歩行矯正ソフトウェア生成** — 6 種の歩行障害（`complete_sci`, `stroke_hemiparesis`, `foot_drop`, `parkinsons_fog`, `cp_crouch`, `geriatric_frailty`）向けに、介入前後比較 Python シミュレータ、ゼロヒープ C++20 `ros2_control` ヘッダ、STM32 C99 ヘッダ、任意出力の 13 ファイル ROS 2 パッケージ、JSON 仕様書を一括生成。
- **軽量日常歩行アシスト（`< 3 kg`）** — ボーデンケーブルの Capstan 摩擦・軟部組織コンプライアンス、`< 50 dBA` 低騒音、30–60 秒単独着脱、最小センサ 5 モード分類器、BLE/署名付き OTA。
- **ハードウェア完全対応：PCB + 電装システム設計** — 4 種ロボットプロファイル別モジュール型 PCB 分割、三相 MOSFET/ゲート/ケルビンシャント/DC-Link サイジング、IPC-2221 配線幅（`1/2/3 oz`）、BOM、KiCad DRC JSON、Ngspice `.cir`、`S×P` Li-ion/LiFePO4 パック（`IEC 62133-2`）、AWG 往復電圧降下（`≤ 2.5–3%`）、関節部配線曲げ半径（`≥ 8× OD`）、誤挿入防止キー付きコネクタ、二重化 NC E-Stop/STO、Mermaid 単線結線図。
- **実戦 3D 物理エンジン（MuJoCo + Gazebo Sim）** — `human_torso`・軟部組織 **pHRI** カフコンプライアンス・両足 8 点 **GRF** `<touch>`/IMU センサ・`flat`/`slope`/`uneven` 地形付き MJCF、実 `mj_contactForce`・`xfrc_applied` 外乱・転倒判定（`uv run --with mujoco` 検証済み）、`worlds/gait_lab.sdf`・`launch/gazebo_sim.launch.py`（`gz_ros2_control`）付き 15 ファイル ROS 2 パッケージ。
- **外部依存ゼロ** — すべての Python スクリプトは **Python 3 標準ライブラリのみ**で動作します（`bpy` は Blender/MCP 実行時のみ、`mujoco` は任意）。TypeScript ブリッジは **Bun 標準機能のみ**を使用します。

---

## フルスタック・アーキテクチャ

```mermaid
flowchart LR
  A["制御・知覚 (DOB/ESO/HZD/HOCBF)"] --> B["ROS 2 Jazzy/Humble (ros2_control 1 kHz)"]
  A --> C["機構・Blender CAD (URDF / MJCF)"]
  C --> B
  C --> D["電装・FOC ファームウェア (CAN-FD / EtherCAT)"]
  D --> E["モジュール型 PCB・モータドライバ (KiCad / Ngspice)"]
  E --> F["電装システム・ハーネス (バッテリー / AWG / E-Stop)"]
  B --> S["対話型 Web & MuJoCo 3D シミュレータ"]
  C --> S
  L["Edge AI & LLM コパイロット (3 層ガードレール)"] --> A
  L --> G
  S --> G["V&V・FMEA・臨床評価 (HIL / IEC / ISO / MCID)"]
  F --> G
```

---

## 18 種スキル一覧

> 各スキルの入出力仕様、CLI フラグ、安全不変条件、スキル間データフローの詳細は **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)**（韓国語/英語技術識別子）をご参照ください。

| # | スキル | フルスタック層 | エントリー文書 |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | 知覚（**IMU `R_sb`/衝撃 Madgwick/ZUPT** C++20/C99）、**足首・接地 3 重融合**、3D-LIPM/ICP/ZMP-MPC、AAN + HOCBF、12-DOF SCI | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2 自由度ラグランジュ CTC、透明モード、速度型 **DOB**・**ADRC/ESO**、**HZD ベジェ**、ゼロヒープ **C++20/C99 コード生成** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`**（`SystemInterface`, `ControllerInterface`）、`pluginlib`、Xacro、TF2、検証ツール | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-design-blender`** | BLDC/QDD/波動歯車サイジング、**PCB 整合筐体 CAD & 工場 DFM/DFA**（`.STEP`/`.scad`/`bpy`/SOP）、Blender CAD、URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 5 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC、**C99 SVPWM/STO**、**専用 IC/MCU/CPU 選定（`DRV8353/LMG1210/TMC4671/STSPIN32G4`, `STM32G474/C2000/Jetson`）& 書込みガイド** | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 6 | **`gait-robot-pcb-hardware-design`** | **17-PCB（`8L/6L/4L/2L`）**、**実ピン別ネットリスト & 多層 A\* ルータ（`2,372 segs / 1,088 vias`、7項目DRC `0`／短絡 `0`／未配線 `0`）**、KiCad 9/10 パッド・ネット・`lib_symbols`＋ **Specctra `.dsn`**、**Kelvin(`trykelvin.app`) / OpenPE / Backplane Works**、Cauer 熱解析 | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 7 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**, **100 kg+ 統合設計**, **ケーブル `I²t` 発火/プリチャージ/圧着検証**, AWG（`≤ 2.5%`）、キー付きコネクタ、E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 8 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 日常股関節/ソフトエクソスーツ、**腰・大腿ベルト/圧迫サイジング（`waist_thigh_belt_sizing.py`）**、**Factory-DFM ゲート（`dfm_manufacturing_audit.py`）**、`< 50 dBA` UX、ボーデン Capstan、最小センサ 5 モード、BLE/OTA | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 9 | **`gait-robot-validation-regulatory`** | HIL ダイナモベンチ・故障注入、ISO 14971 FMEA、IEC 60601-1/80601-2-78/62304 vs ISO 13482、Perera MCID 分析 | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 10 | **`gait-robot-interactive-simulator`** | オフライン **HTML5 Canvas** 60 FPS 歩行・ZMP・HOCBF・E-Stop シミュレータ＋ **MuJoCo 3D**/stdlib 4 シナリオ検証 | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 11 | **`gait-robot-ai-llm-integration`** | 安全な 3 層 **Edge AI/RL** 予算＋制限付き **LLM/VLM** 音声 JSON ガードレール＋根拠ベース SOAP 臨床レポート | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 12 | **`gait-robot-vision-perception`** | 車載 **RGB-D/ステレオ/ToF カメラ** の FOV・プライバシー設計、深度ベースの **階段/坂道/障害物** 認識、ヒステリシス・IMU/FSR フォールバック | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 13 | **`gait-robot-rl-sim2real`** | **Sim-to-Real 強化学習**、pHRI/地形 **Domain Randomization**、Layer-0 **HOCBF・NaN/ウォッチドッグ**、ゼロヒープ **C++20/C99 MLP** | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 14 | **`gait-robot-medical-certification`** | **MFDS / FDA 510(k) `PHL` / EU MDR** 認証経路＋ **16 ゲート設計ギャップ監査**（`IEC 80601-2-78`, `ISO 10993`, `IEC 62304`, `524B` SBOM, AI PCCP） | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 15 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** 疲労・ガルバニック腐食解析＋ **eGaN vs Si**・中空軸配線＋ **MISUMI KR / Mouser KR / DeviceMart / Eleparts 部品検索 & 6 ファイル PCB/機構 BOM CSV 出力** | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |
| 16 | **`gait-robot-wireless-ble-mobile-control`** | **BLE 6.0/6.2 & Wi-Fi 6（`nRF54L15` / `ESP32-C5` + `nRF5340/52840/ESP32-S3/C6`）**、`2.44 GHz` `50 Ω` RF 配線・金属/CFRP U.FL リンクバジェット、KiCad 回路図・GATT・**ゼロヒープ C99 安全ブリッジ** | [SKILL.md](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) |
| 17 | **`gait-robot-opensource-cad-cae-web3d`** | **12 リポジトリ OSS CAD/CAE/Web3D**（`SolidCraft`・`FreeCAD`・`CadQuery`・`build123d`・`OpenSCAD`・`Pyleecan`・`Elmer`・`CalculiX`・`Three.js`・`glTF Transform`・`meshoptimizer`・`Model Viewer`）＋軸径変更干渉テスト | [SKILL.md](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) |
| 18 | **`gait-robot-bearings-motors-and-drivetrain`** | **THK `RB`/`RU` クロスローラベアリング（`ISO 281/76` `2M/dp`）**、カスタムモータ製作・**分解 SVG/SOP 図面**、市販モータ（`AK80-9`・`RI70/80`・`Maxon`・`TQ ILM`・`Kollmorgen`）& **8 ゲートドライバ互換性** | [SKILL.md](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) |

---

## クイックスタートレシピ

### 1. 患者個別 12-DOF 完全麻痺（SCI）正常歩行ソフトウェアバンドル生成
```bash
python3 skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot
```

### 2. 同一寸法 12-DOF URDF（`<ros2_control>`）& MuJoCo MJCF 出力
```bash
python3 skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --ros2-control \
  --height 1.72 --mass 70 --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --foot-len 0.27 --foot-width 0.10 --out-dir ./my_sci_robot/models
```

### 3. モジュール型 PCB・モータドライバ BOM・KiCad DRC・Ngspice `.cir` 生成
```bash
python3 skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/pcb
```

### 4. 電装システム：バッテリーパック・ハーネス切断表・ピン配列・Mermaid 単線結線図
```bash
python3 skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/electrical
```

### 5. オフライン対話型 HTML5 Web シミュレータ & MuJoCo 3D 検証
```bash
# 追加インストール・ネット接続不要でブラウザからそのまま実行
python3 skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py \
  --disorder complete_sci --out ./my_sci_robot/gait_simulator.html

# 4 シナリオ (flat_walk, push_perturbation, estop_fault, sensor_dropout) を自動検証
python3 skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./my_sci_robot/models/gait_exo_complete_sci.xml --scenario all
```

---

## ディープリサーチ知識ベース & 仕様書（`docs/`）

| 文書 | 内容 |
| :--- | :--- |
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **全 18 スキル公式仕様書（`v1.31.0`）** — 共通不変条件、入出力契約、CLI、検証ゲート |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI（Miller 2016）、脳卒中（Mehrholz 2020）、パーキンソン病 FOG（Kim 2024 *Nature Medicine*）、CP 尖足/クラウチ歩行（Lerner 2017）、Perera（2006）MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins（2015）、Browning（2007）、**Mooney（2014）AF**、**Yandell（2017）**インターフェース損失、Luo（2024）までの代謝効率系譜 |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | ギャップ半径スケーリング、QDD/SEA 物理、**Näf（2019）**アライメント誤差分類、Atalante・WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**、**Ames（2019）CBF**、**EES/BSI**（Wagner 2018; Lorach 2023）、Sim-to-Real RL & AMP |
| [05-open-source-mechanical-cae-and-eda-stack.md](./docs/05-open-source-mechanical-cae-and-eda-stack.md) | **14 種 OSS スタック**: SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD、Pyleecan/Elmer/CalculiX、Three.js/glTF/meshopt/Model Viewer、**OpenPE & Backplane Works** |
| [06-electric-motor-and-driver-physics-research.md](./docs/06-electric-motor-and-driver-physics-research.md) | **モータ & ドライバ深層物理**: Seok(2015)、Yu(2020 `36s42p`)、Maxwell せん断、**Bertotti(1988)**、NdFeB 減磁、**Kolar & Round(2006)**、**Harnefors & Nee(1998)**、Si vs eGaN・Miller `dV/dt` |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16 種オープンソース人型 RL / Sim2Real / VLA リポジトリ**: `IsaacLab`、`mujoco_playground`、`mujoco_menagerie`、`HumanoidBench`、`loco-mujoco`、`GMR`、`PHC`、`ASAP`、`HOVER`、`holosoma`、`Isaac-GR00T`、`unitree_sdk2`（旧 Isaac Gym 警告 + 外骨格 HOCBF 適用） |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 18 スキル + Antigravity 公式 Robotics / CAD / Blender プラグイン 7 段階 Co-Design ガイド |

---

## インストール方法（Claude Code · OpenAI Codex · Google Antigravity）

3 つの主要エージェントすべてに **18 種フルスタック・スキル一式をプラグインとして導入**できます。

### 1. Claude Code

**マーケットプレイスから導入（推奨 — Claude Code チャット内で実行）:**
```text
/plugin marketplace add JAICHANGPARK/gait-robotics-skills
/plugin install gait-robotics-skills@gait-robotics-skills
```

**またはターミナル CLI から実行:**
```bash
claude plugin marketplace add JAICHANGPARK/gait-robotics-skills
claude plugin install gait-robotics-skills@gait-robotics-skills
```

**グローバル導入なしでローカル／開発モード起動:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
claude --plugin-dir ./gait-robotics-skills
```

確認は `/plugin`、スキル明示呼び出しは `/gait-robotics-skills:<スキル名>` を使用します。

### 2. OpenAI Codex

**Skills CLI（最速ワンライナー）:**
```bash
npx skills add JAICHANGPARK/gait-robotics-skills
```

**リポジトリ／ローカルプラグイン・マーケットプレイス（`.agents/plugins/marketplace.json` + `.codex-plugin/plugin.json`）:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
cd gait-robotics-skills && codex
# /plugins メニューから "Gait Robotics Full-Stack Suite" を選択
# （またはクローン先を ~/.agents/plugins/marketplace.json に登録）
```

**手動配置（プロジェクトまたはグローバル）:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git
# プロジェクト単位
mkdir -p .agents/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* .agents/skills/
# グローバル（ユーザー単位）
mkdir -p ~/.codex/skills && ln -s "$(pwd)/gait-robotics-skills/skills/"* ~/.codex/skills/
```

### 3. Google Antigravity

**ワークスペースプラグイン（推奨）:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git .agents/plugins/gait-robotics-skills
```

**グローバルプラグイン（macOS / Linux）:**
```bash
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git ~/.gemini/config/plugins/gait-robotics-skills
```

**グローバルプラグイン（Windows PowerShell）:**
```powershell
git clone https://github.com/JAICHANGPARK/gait-robotics-skills.git "$env:USERPROFILE\.gemini\config\plugins\gait-robotics-skills"
```

導入後、Antigravity の **Customizations → Plugins** で **Gait Robotics Full-Stack Suite** を有効化してください（反映されない場合は再読み込み／再起動）。

### 4. 個別スキルのみ導入

`skills/<スキル名>` フォルダのみを以下へコピーまたはシンボリックリンクしてください：
- `.agents/skills/`（ワークスペース共通）
- `~/.claude/skills/`（Claude Code）
- `~/.codex/skills/`（OpenAI Codex）
- `~/.gemini/config/skills/`（Google Antigravity）

---

## 使い方（プロンプト & スキル呼び出しガイド）

### スキルの起動方法
- **自然言語による自動選択（共通）：** 患者体型・歩行障害・モータ/PCB・筐体・薬事認証など目的を伝えるだけで、該当スキルを自動選択して計算機・コード生成器を実行します。
- **明示的な呼び出し：**
  - **Claude Code:** `/gait-robotics-skills:<スキル名>`（例：`/gait-robotics-skills:gait-robotics-algorithms`）
  - **OpenAI Codex:** `$<スキル名>`（例：`$gait-robot-pcb-hardware-design`）
  - **Google Antigravity:** チャット内でスキル名を指定、または `plugin.json` の推奨プロンプトを選択

### コピーしてすぐ使える実践プロンプト例（6 選）

1. **成人 100 kg 完全麻痺（SCI）フルスタック統合設計**
   > 「体重 100 kg・身長 1.78 m（骨盤幅 0.37 m、大腿 0.44 m、下腿 0.43 m、足長 0.28 m）向けの 12-DOF 完全麻痺リハビリ外骨格を設計して。C++20/C99/ROS 2 制御バンドル、同寸法の URDF/MJCF、15S バッテリー・AWG ハーネス設計、4 シナリオ検証まで一括生成して。」
2. **モータドライバ選定・`.kicad_sch`・FOC ファームウェア**
   > 「48 V / ピーク 60 A の QDD BLDC アクチュエータ（相インダクタンス 45 µH）に適したモータドライバを選定し、7 ブロック `.kicad_sch` 回路図・BOM・専用 IC/MCU（`DRV8353RS`/`LMG1210`、`STM32G474`/`C2000`）の書き込み／立ち上げ手順とゼロヒープ C99 FOC/SVPWM/STO コードを生成して。」
3. **PCB 適合筐体 CAD & 工場組立（DFM/DFA）**
   > 「96×96 mm の関節ドライバ PCB に適合する IP54 アルミ CNC 筐体（`.STEP` / `.scad` / Blender スクリプト）を作成して。O リング溝、サーマルパッド圧縮率、ポカヨケピン、`+Z` 一方向組立、`FACTORY_ASSEMBLY_SOP.md` まで含めて。」
4. **IMU 補正 & 足部接地 3 重フュージョン**
   > 「PCB 取付誤差 `R_sb` 自動アライメント、衝撃ゲーティング Madgwick、オンラインジャイロバイアス・ZUPT、体幹傾斜トルク補償、足関節／接地 3 重フュージョンをゼロヒープ C++20/C99 ヘッダとして出力して。」
5. **軽量素材疲労・GaN 素子・ケーブル発火安全検証**
   > 「CFRP T700 / Al 7075-T6 / Ti-6Al-4V の `10^7` サイクル Goodman 疲労・異種金属腐食を比較し、中空軸向け eGaN vs Si MOSFET 選定、ハーネスの Onderdonk `I²t` ヒューズ・プリチャージ・圧着発熱リスクを監査して。」
6. **医療機器認証ロードマップ & 16 ゲートギャップ監査**
   > 「MFDS / FDA 510(k)（`PHL`） / EU MDR および IEC 80601-2-78 の認証ロードマップを作成し、現在のロボット設計 config と BOM に対して 16 ゲートギャップ監査を実行して。」
7. **BLE 6.0/6.2 & Wi-Fi 6 無線回路（`nRF54L15`/`ESP32-C5`）& 安全なスマホ制御**
   > 「アルミ筐体 12-DOF 外骨格向けに無線 SoC（BLE 6.0/6.2 `nRF54L15 NORA-B206` vs Wi-Fi 6 `ESP32-C5-WROOM-1`；互換 `nRF5340/52840/ESP32-S3/C6`）を選定し、TX バースト電源/ブラウンアウトと外付け U.FL アンテナの `2.44 GHz` リンクマージンを検証して、KiCad 9 回路図・BOM・BLE GATT・ゼロヒープ C99 `CRC-16` 安全ブリッジまで出力して。」
8. **OSS CAD/CAE/Web3D モータアセンブリ & 軸径変更干渉テスト**
   > 「CadQuery/build123d/FreeCAD/OpenSCAD で部品名を分離・仮定を明示した中空軸モータアセンブリを作成し、軸径 `+4 mm` 変更時の干渉伝播テスト、Pyleecan/CalculiX 雛形、`gltf-transform`+`meshoptimizer` 最適化、視覚効果と解析結果を分離した Three.js + `<model-viewer>` の 9 ファイルバンドルを生成して。」
9. **関節ベアリング寿命（`ISO 281`）、モータ製作／組立図 & 市販モータ・ドライバ互換性**
   > 「転倒モーメント `120 Nm` で `THK RU66` と `6806-2RS` の寿命/安全率を比較し、中空軸市販モータ選定、`Elmo`・`EPOS4`・`ODrive Pro`・`Custom STM32G474+DRV8353` との 8 ゲート互換検証、分解 SVG 図面と組立 SOP を出力して。」
10. **韓国/グローバル部品検索 & PCB/機構 BOM 出力（`MISUMI KR` · `Mouser KR` · `DeviceMart` · `Eleparts`）**
    > 「`complete_sci_12dof` 用の機構・電子部品を MISUMI Korea・Mouser KR・DeviceMart・Eleparts の公式検索 URL で照会し、医療 CoC 必須部品を明示した Mouser / 韓国試作 / JLCPCB SMT / MISUMI 機構の 6 ファイル BOM パッケージを出力して。」

---

## 全テストスイートの実行

```bash
# 18 スキル全ユニットテストを実行（181 件）
for d in skills/*/scripts; do
  python3 -m unittest discover -s "$d" -p "test_*.py" -v
done

# TypeScript ブリッジテストを実行（6 件）
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

---

## リポジトリ構成

```text
gait-robotics-skills/
├── plugin.json                        # Antigravity ネイティブマニフェスト (v1.31.0)
├── .claude-plugin/
│   ├── plugin.json                    # Claude Code プラグインマニフェスト
│   └── marketplace.json               # Claude Code マーケットプレイスカタログ
├── .codex-plugin/plugin.json          # OpenAI Codex プラグインマニフェスト
├── .agents/plugins/marketplace.json   # OpenAI Codex マーケットプレイスカタログ
├── .github/workflows/ci.yml           # 自動 CI (Python 3.12 + Bun)
├── assets/logo.svg                    # ベクターロゴ
├── rules/AGENTS.md                    # 共通 SI・REP-103・ハード/制御安全ルール
├── docs/                              # ディープリサーチ論文整理 + SKILLS-SPECIFICATION.md
├── skills/                            # 独立した 18 種フルスタック・スキル
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE                            # MIT
├── README.md
├── README.ko.md
├── README.ja.md
└── README.zh.md
```

---

## コントリビューション

プルリクエストを歓迎します。提出前に [CONTRIBUTING.md](./CONTRIBUTING.md) をご確認ください。すべての Python スクリプトは標準ライブラリのみ、SI 単位・REP-103 座標準拠、検証済み文献のみを引用してください。

## 医療・規制に関する免責事項

本リポジトリのすべての理論、アルゴリズム、回路/PCB/電装仕様、3D モデル、URDF/MJCF、FMEA テンプレート、シミュレータは**教育・研究・シミュレーション・初期プロトタイピング目的**です。**認証された医療機器ではありません**。実際の人体装着および商用化の前には、専用 B-Rep CAD 公差/FEA、認定試験機関による **IEC 60601-1 / 60601-1-2 / 80601-2-78 / IEC 62133-2 / ISO 13482** 試験、IRB 臨床試験、および規制当局（PMDA / FDA / MFDS / CE MDR）の承認が必須です。

## ライセンス

[MIT](./LICENSE)
