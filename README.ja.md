<p align="center">
  <img src="assets/logo.svg" alt="Gait Robotics Full-Stack Suite" width="96" />
</p>

<h1 align="center">Gait Robotics Full-Stack Suite</h1>

<p align="center">
  <strong>臨床用歩行リハビリテーションロボット・軽量（&lt; 3 kg）日常歩行アシスト機器のための 28 種フルスタック・エージェントスキルスイート</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1.50.0-06B6D4?style=flat-square" alt="Version v1.50.0" />
  <img src="https://img.shields.io/badge/skills-29%20Full--Stack-0EA5E9?style=flat-square" alt="29 Full-Stack Skills" />
  <img src="https://img.shields.io/badge/tests-723%20Py%20%2B%206%20TS-10B981?style=flat-square" alt="723 Python + 6 TS Tests" />
  <img src="https://img.shields.io/badge/PCBs-7%20Boards%20%C2%B7%201%2C034%20FPs%20%C2%B7%200%20DRC-8B5CF6?style=flat-square" alt="7 PCBs 1,034 FPs 0 DRC" />
  <img src="https://img.shields.io/badge/connectors-47%2F47%20Outward-14B8A6?style=flat-square" alt="47/47 Outward Connectors" />
  <img src="https://img.shields.io/badge/3D%20Print-201%20Unique%20STLs%20%C2%B7%2029%203MF-F97316?style=flat-square" alt="201 Unique STLs and 29 3MF Plates" />
  <img src="https://img.shields.io/badge/docs-26%20Guides%20%2B%20arXiv%20PDF-EC4899?style=flat-square" alt="26 Docs + arXiv PDF" />
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="https://jaichangpark.github.io/gait-robotics-skills/">ショーケース</a> ·
  <a href="./README.md">English</a> ·
  <a href="./README.ko.md">한국어</a> ·
  <a href="./README.zh.md">简体中文</a> ·
  <a href="./docs/SKILLS-SPECIFICATION.md">スキル仕様書</a> ·
  <a href="./docs/README.md">ディープリサーチ文書</a> ·
  <a href="./samples/README.md">サンプルロボット (3種: HEAVY / NORMAL / LIGHT)</a> ·
  <a href="./CHANGELOG.md">変更履歴</a> ·
  <a href="./CONTRIBUTING.md">コントリビューション</a>
</p>

---

> **Google Antigravity**、**Claude Code**、**OpenAI Codex** でそのまま利用できる独立型クロスエージェント・プラグインスイートです。**知覚・能動制御アルゴリズム、ゼロヒープ C++20/C99 コード生成、ROS 2 `ros2_control`** から、**機構・Blender CAD・URDF/MJCF**、**FOC ファームウェア・モジュール型 PCB/モータドライバ（IPC-2221/KiCad/Ngspice）・システム電装部（バッテリー/ハーネス/コネクタ/E-Stop）**、**軽量日常装着 UX**、**オフライン HTML5 / MuJoCo 3D シミュレーション**、**HIL・規制・臨床 MCID 検証**までを一貫してカバーします。

---

## 収録成果物の全体像 — 3段階リファレンスロボット (`HEAVY` · `NORMAL` · `LIGHT`) & 検証済みパッケージ

> **3-Tier ラインナップ** — **`HEAVY` (`TitanStride-H48`)** [`heavy-48v-gait-assist/`](./samples/heavy-48v-gait-assist/) (`150 kg` 高荷重, Rev 2.8 3軸伸縮) · **`NORMAL` (`EXO-12DOF`)** [`exo-12dof-sci-rehab/`](./samples/exo-12dof-sci-rehab/) (`100 kg` 完全麻痺) · **`LIGHT` (`GaitLite-W1`)** [`gaitlite-w1-daily-wearable/`](./samples/gaitlite-w1-daily-wearable/) (`2.44 kg` 日常股関節アシスト) · [**3機同時組立動画 (`45 s`)**](./samples/blender-step-assembly/gait_robot_trilogy_simultaneous_assembly.mp4)

> **CAD・PCB・3D プリント・図面・配線・臨床シミュレーション・論文 PDF まですべて収録** — [サンプル一覧](./samples/README.md) · [arXiv プレプリント PDF](./docs/paper/main.pdf) · [ディープリサーチ 26 編](./docs/README.md) · [コネクタ・ケーブル BOM (`docs/26`)](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md) · [28 スキル一覧](#28-種スキル一覧5-つのエンジニアリング領域グループ) · [インストール](#インストール方法claude-code--openai-codex--google-antigravity).

| レイヤー | **`NORMAL` (`EXO-12DOF`)** ([`samples/exo-12dof-sci-rehab/`](./samples/exo-12dof-sci-rehab/))<br/>臨床完全麻痺リハビリ (`100 kg` + `35.30 kg`) | **`LIGHT` (`GaitLite-W1`)** ([`samples/gaitlite-w1-daily-wearable/`](./samples/gaitlite-w1-daily-wearable/))<br/>日常軽量股関節アシスト (`2.44 kg`) |
| :--- | :--- | :--- |
| **機構 CAD & IP54 ケース** | `ASM-100..500` 実 B-Rep `.step`/`.stl`・冷却ルーバー・IP54 `USB-C/microSD` ドア・`58.4 V` ドック・`TMP117` | 一体出力 `234×92×36 mm` `LW_104`・`LW_110B` IP54 フラップ・マイクロルーバー・`TMP117` |
| **3D プリントパック (`.stl`/`.3mf`)** | **固有 `120` 種 / `125` STL · `.3MF` `22` 枚** ([ガイド](./samples/exo-12dof-sci-rehab/hardware/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md)) | **固有 `81` 種 / `81` STL · `.3MF` `7` 枚** ([ガイド](./samples/gaitlite-w1-daily-wearable/cad/print_3dp_all_parts/3DP_PRINT_GUIDE.ko.md)) |
| **KiCad 10 + Kelvin PCB (`883 FPs`)** | **5 種 (`566 FPs`)** · **`0 ERR / 0 UNC · 23/23 外向き`** | **2 種 (`317 FPs`)** · **`0 ERR / 0 UNC · 16/16 外向き`** |
| **配線 · コネクタ · 電圧フロー** | `48 V 15S4P LiFePO4`・8 レール Power Tree・3D B-Rep 配線図 ([`docs/26`](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)) | `21.6 V 6S1P 21700`・6 レール Power Tree・3D B-Rep 配線図 ([`docs/26`](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)) |
| **JIS/ISO 図面 & 組立ガイド** | 8 枚 PDF + 個別製作図 18 種 + **`160 PNs / 1,993 pcs`** ([手順書](./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md)) | 7 枚 PDF + 個別製作図 12 種 + **`51 PNs / 146 pcs`** ([手順書](./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md)) |
| **臨床シミュレーション & 論文** | `1.00×` 実時間 MuJoCo + **`MyoSuite` 80 筋 (`0.258 m/s`)** ([`docs/25`](./docs/25-clinical-gait-speed-credibility-and-realtime-validation.md)) | HTML5 シミュレータ・Zero-Heap C++20/C99・[カットアウェイ](./samples/gaitlite-w1-daily-wearable/illustrate/gaitlite_w1_cutaway.html) |
| **V&V 40 ゲート** | **`21/21` · `10/10` · `16/16` PASS** ([Dossier](./samples/exo-12dof-sci-rehab/release_dossier/ORCHESTRATION_SUMMARY.md)) | **`23/23` · `10/10` · `16/16` PASS** ([Dossier](./samples/gaitlite-w1-daily-wearable/release_dossier/ORCHESTRATION_SUMMARY.md)) |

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
  <sub><strong>本スキルスイートでここまで本格的な 3D 臨床シミュレーションを構築できます</strong>：<strong>実 Rev 6.1 OpenCASCADE B-Rep CAD を MuJoCo へ 1:1 搭載（<code>ASM-100..500</code>・OBJ 73種）</strong> + <strong>両手 <code>CrutchUI-2L</code> 前腕松葉杖・臨床平行棒ハンドレール</strong> + <strong><code>PEL-125</code> 療法士ハンドル・<code>PEL-126</code> 天井 BWS D リング</strong> + <strong>左右の理学療法士による介助同行</strong> + 全臨床フロー（<strong>着座装着 → 起立 → スクワット筋力訓練 → 着座 → 臨床 ZMP 4-ロッカー歩行訓練</strong>：<code>48–51 spm</code>・歩幅 <code>41.1–41.3 cm</code>・両脚支持 <code>45–47%</code>・膝屈曲 <code>58.4°</code>・股関節伸展 <code>−13.8°</code>・体幹傾斜 <code>≤ 7.2°</code>）+ リアルタイム 3D 軌跡・GRF グラフ（<a href="assets/demo_mujoco_3d_sim.gif"><strong>側面 3/4 平行棒・松葉杖歩行 GIF</strong></a>）。</sub>
</p>

<details>
<summary><strong>展開: トレッドミル BWS・側方動揺ストレス・135.3 kg FOC テレメトリ GIF（3 種）</strong></summary>

<p align="center">
  <img src="assets/demo_treadmill_bws_rehab.gif" alt="医療用トレッドミル + 天井吊り BWS 免荷ハーネスガントリー（20% 免荷）・PEL-125 ハンドル & PEL-126 ISO 10535 D リング" width="860" />
</p>
<p align="center">
  <sub><strong>医療用リハビリトレッドミル + 天井吊り BWS 免荷ハーネスガントリー（<code>ZeroG / LiteGait</code> 級）</strong>：ガリレイ無滑走ベルト、両側ハンドレール・非常停止、<strong><code>PEL-126</code> 鍛造 D リング（<code>ISO 10535 ≥ 2,500 N</code>）</strong>直結ハーネスおよび <strong><code>PEL-101</code> 内部アルミ背骨直結 <code>PEL-125</code> 療法士ハンドル</strong>。<code>0% / 20% / 30%</code> 免荷・振り子安定化検証済（<code>20% BWS: 201 N · GRF 802 N · 46–50 spm · 40.3–40.5 cm · 47–48% DS · 転倒 0</code>）。軽量 <code>GaitLite-W1</code>（<code>2.44 kg</code>）には意図的に非搭載。</sub>
</p>

<p align="center">
  <img src="assets/demo_coronal_sway_stress_test.gif" alt="左右ふらつき（Coronal Sway）および極限側面外力フィールドストレステスト MuJoCo 3D シミュレーション" width="860" />
</p>
<p align="center">
  <sub><strong>左右ふらつき（Coronal Sway）&amp; 3 段階極限フィールドストレステスト（500 Hz MuJoCo）</strong>：3 幕連続歩行（<code>+95 N</code> 偏側傾斜 → <code>±105–230 N</code> 左右揺れ → <code>+180 N</code> 衝撃 + <code>+75 Nm</code> 膝痙縮；<code>最大ロール 12.0°・11 歩・転倒 0</code>）。実測限界：<strong>外骨格単体</strong> <code>+60–70 N PASS / ≥90 N 転倒</code>・<strong>+<code>CrutchUI-2L</code></strong> <code>+60..260 N PASS (≤4.8°)</code>・<strong><code>PEL-126</code> 20% BWS</strong> <code>+160 N PASS / +220 N BWS キャッチ (23.4°)</code>（<a href="assets/coronal_sway_field_stress_matrix.png"><strong>8 シナリオ・3 段階ストレスマトリクス PNG</strong></a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_full_load_135kg_motor_telemetry.gif" alt="135.30 kg フルロード（100 kg 患者 + 35.3 kg 外骨格）リアルタイム PMSM FOC 電流・電圧・トルク・追従オシロスコープ GIF" width="860" />
</p>
<p align="center">
  <sub><strong><code>135.30 kg</code> フルロード動力学 &amp; リアルタイム FOC モーター電流・電圧・トルク検証（500 Hz MuJoCo）</strong>：4 チャンネル波形（<code>q_ref vs q_act</code> <strong><code>2.87°</code> RMS</strong>・トルク <code>≤260 Nm</code>・FOC <code>Iq_pk 47.4 A</code>・<code>48 V 15S4P</code> <strong><code>44.5–48.01 V</code></strong> / <code>I_bus_pk 63.0 A</code> / <code>SVPWM 64.0%</code> / <strong><code>521 W・1.88 h</code></strong>）。<code>qdd_9p75</code> 過負荷ボトルネック（<code>3,738 W・151.5% SVPWM</code>）を検出し <code>clinical_24_1</code>（<code>24:1/20:1</code>）へ改善（<a href="assets/motor_voltage_current_torque_135kg.png"><strong>12 関節 電圧・電流・トルク図 PNG</strong></a>）。</sub>
</p>

</details>

<p align="center">
  <img src="assets/demo_disorder_before_after_exo.gif" alt="4大歩行障害 Before（非装着）vs After（Rev 6.1 12-DOF 外骨格装着）MuJoCo 500 Hz 比較 GIF" width="860" />
</p>
<p align="center">
  <sub><strong>4大歩行障害 Before/After 外骨格補正 &amp; 3段階体格適応（<code>500 Hz</code> MuJoCo・<code>175 cm / 75 kg / EU 41</code>）</strong>：左 = 非装着、右 = <strong>Rev 6.1 12-DOF 外骨格装着</strong>。<strong>完全麻痺 SCI</strong> <code>0 Nm 崩壊 (0.29 s)</code> → <strong><code>39.1 cm・6.1°</code></strong>・<strong>脳卒中</strong> <code>17.0 cm / R-Clr 2.1 cm</code> → <strong><code>37.8 cm / 5.8 cm</code></strong>・<strong>パーキンソン FOG</strong> <code>1.5 s すくみ / 3.3 cm</code> → <strong><code>40.4 cm / 0 ms</code></strong>・<strong>サルコペニア</strong> <code>9.0 cm / 9.4°</code> → <strong><code>36.6 cm / 6.2°</code></strong>。<code>155/175/195 cm</code> 全 <strong>3/3 PASS</strong>（<a href="assets/disorder_and_anthropometry_verification.png"><strong>検証ダッシュボード PNG</strong></a>）。</sub>
</p>

<details>
<summary><strong>展開: 臨床フィールド代償・18 筋解剖 pHRI GIF（2 種）</strong></summary>

<p align="center">
  <img src="assets/demo_clinical_field_compensations.gif" alt="実臨床フィールド3大シナリオ：完全麻痺PT+天井BWS・足引きずり/分回し歩行・腰/骨盤代償歩行 GIF" width="860" />
</p>
<p align="center">
  <sub><strong>実臨床フィールド 3 シナリオ（<code>500 Hz</code> MuJoCo）</strong>：(1) <strong>完全麻痺 SCI</strong> <code>0 Nm 崩壊</code> → <strong>PT <code>PEL-125</code> 把持補助（<code>3.9 N</code>）+ 天井 <code>PEL-126</code> 20% BWS（<code>216 N</code>）+ 松葉杖</strong>（<code>39.7 cm</code>）; (2) <strong>足引きずり・分回し歩行</strong> <code>引ずり 76% / 外側 10.8 cm</code> → <strong><code>12% / 8.0 cm / R-Clr 5.8 cm</code></strong>; (3) <strong>腰・骨盤代償（Trendelenburg）</strong> <code>Roll 11.7° / Yaw 10.3°</code> → <strong><code>6.6° / 5.1° / 37.0 cm</code></strong>（<a href="assets/clinical_field_compensations_verification.png"><strong>ダッシュボード PNG</strong></a>・<a href="docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md"><strong><code>docs/15</code></strong></a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_anatomical_musculoskeletal_phri.gif" alt="解剖学的18筋 Rajagopal 筋骨格・2分節MTP・Voigt軟組織pHRI・多中心膝ICRスライダ・痙性脳卒中 MAS 3 シミュレーション GIF" width="860" />
</p>
<p align="center">
  <sub><strong>解剖学的筋骨格 &amp; 軟組織 pHRI（<code>500 Hz</code> MuJoCo <code>4.2</code>・<code>nbody=27, ntendon=18, nu=32</code>）</strong>：両側 18 筋 <strong>Rajagopal (2016)</strong> Hill 型筋 + <strong>Riener &amp; Edrich (1999)</strong> 受動弾性モーメント + 2分節 MTP つま先ロッカー（<code>0.78×foot_toe, 115 Nm/rad</code>）+ Voigt カフ pHRI。<strong>SCI + 剛体1軸膝（NO ICR）</strong>の <strong><code>38.3 kPa / 140.3 N / 15.0 mm</code></strong>（<strong>ULCER WARN &gt;35 kPa</strong>, <code>91.8% Eff</code>）→ <strong>Rev 6.1 <code>±15 mm</code> ICR スライダ</strong>で <strong><code>24.5 kPa (-36%) / 97.5 N (-31%) / 10.4 mm</code></strong>（<code>95.7% Eff, +3.9%</code>, <strong>PASS</strong>）へ低減。<strong>痙性脳卒中（<code>MAS 3</code>）</strong>の <code>49.4 Nm / 1,294.2 N</code> 痙縮も <code>24.1 kPa</code> で制御（<strong>PASS</strong>）（<a href="assets/anatomical_musculoskeletal_phri_verification.png"><strong>4パネル検証 PNG</strong></a>・<a href="docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md"><strong><code>docs/17</code></strong></a>）。</sub>
</p>

</details>

<p align="center">
  <img src="assets/demo_myosuite_80muscle_cosim.gif" alt="着衣患者 + 80筋 X-Ray カットアウェイ MyoSuite / MyoLegs + Rev 6.1 航空宇宙級デジタルツイン GIF" width="860" />
</p>
<p align="center">
  <sub><strong>着衣人体 + 80 筋カットアウェイ × 当社 Rev 6.1（<code>uv</code>・MuJoCo <code>3.17</code>・<code>1.00× 実時間・9.0 s・Fy=0 N</code>）</strong>：左は着衣状態、中央は半透明衣服内の<strong>80 筋</strong>（<code>74.98 kg</code> 保存・計 <code>93.36 kg</code>・<code>GRF+BWS = 99.9% mg</code>・EVA ピーク <code>1.10 BW</code>）。<strong>臨床速度校正：<code>0.258 m/s (+2.32 m・40.8 spm)</code>（Louie et al. 2015 SCI 平均 <code>0.26 m/s</code>）</strong>・膝 <code>70.0°</code>・挙上 <code>10.9 / 26.0 cm</code>・皮膚圧 <code>10.3 / 16.8 kPa</code>・FOC（<code>267.9 Nm・55.2 A・SVPWM 65.6%・45.77 V・2.36 h</code>）<em>(低速滞留: ズレ <code>13.9 mm</code>・AFO <code>28.8 mm</code>)</em>（<a href="assets/myosuite_80muscle_cosim_verification.png"><strong>4パネル監査 PNG</strong></a>・<a href="docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md"><strong><code>docs/17</code></strong></a>・<a href="docs/25-clinical-gait-speed-credibility-and-realtime-validation.md"><strong><code>docs/25</code> 臨床速度検証</strong></a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_motor_actuator_driver.gif" alt="OpenCASCADE B-Rep ASM-200A 中空軸 QDD アクチュエータ（108 ソリッド）・クロスローラ軸受・遊星ギア・FOC ドライバ" width="840" />
</p>
<p align="center">
  <sub><strong>実 B-Rep 中空軸 QDD アクチュエータ（<code>asm200_qdd_joint_actuator.step</code>・Build123d / OpenCASCADE + Blender 5.3 PBR）</strong>：<strong>有効ソリッド <code>108</code> 個</strong>（冷却フィン <code>24</code>・<code>OD94 / THK RB6013</code> STEP=<code>ASM-200B</code>, Rev 6.0 eBOM <code>ASM-200A</code> は <code>THK RB8016</code>・<code>2段 9.75:1</code> 遊星・<code>PCD52</code> <code>M5</code>+<code>Ø4</code> ピン・<code>2× Ti-6Al-4V</code> 終端ストッパ・<code>24 V</code> ブレーキ・<code>JointRing-6L</code>）＋ <strong>40 kHz SVPWM</strong>。</sub>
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
  <sub><strong>[KiCad 10.0.9 + Kelvin v0.2.6 Rev 3.3 Apple Matte Black + ENIG 実検証済 — 全 7 種 / <code>883</code> FPs · <code>39/39</code> 外向きコネクタ]</strong> <code>GaitLite-4L</code> (262 FPs, 2,930 trk)・<code>GaitLite-BMS-6S</code> (55 FPs, 443 trk)・<code>PelvicHub-8L</code> (187 FPs, 1,655 trk)・<code>Exo-BMS-Charger-4L</code> (137 FPs, 1,335 trk)・<code>JointRing-6L</code> (116 FPs, 893 trk)・<code>FootGRF-4L</code> (72 FPs, 634 trk)・<code>CrutchUI-2L</code> (54 FPs, 302 trk) — <strong>全 7 種公式 KiCad 10 DRC: <code>0 Errors · 0 Unconnected · 39/39 外向き · 7/7 Turnkey ZIPs</code></strong> （<a href="./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md">総合監査</a>・<a href="./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md">ケーブル BOM</a>）。</sub>
</p>

<p align="center">
  <img src="assets/demo_per_board_circuits.gif" alt="個別回路基板クローズアップ：PelvicHub-8L・JointRing-6L・FootGRF-4L・CrutchUI-2L" width="840" />
</p>
<p align="center">
  <sub><strong>基板別クローズアップ（KiCad 9 風銅箔ゾーン・パッド + 単独 Blender 3D）</strong>：<code>PelvicHub-8L</code>（<code>799</code> 配線, <code>72</code> caps）・<code>JointRing-6L</code>（<code>942</code> 配線, <code>56</code> caps, <code>Ø26 mm</code>）・<code>FootGRF-4L</code>（<code>208</code> 配線, <code>20</code> caps）・<code>CrutchUI-2L</code>（<code>63</code> 配線, <code>5</code> caps）。</sub>
</p>

### 全7種ボード公式 KiCad 10 回路図（Rev 3.3 · Apple Matte Black + ENIG · `883 FPs` · `ERC 0`）

> 監査: [PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md](./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) · バッテリー/BMS/充電: [BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md](./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · 電装: [ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md](./docs/ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) · 通信SI: [COMM_BUS_AND_HARNESS_SPEC.ko.md](./docs/COMM_BUS_AND_HARNESS_SPEC.ko.md) · **コネクタ向き・適合ケーブルBOM (`39/39` 外向き):** [26-pcb-connector-orientation-and-mating-cable-bom.ko.md](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md)

<p align="center">
  <img src="assets/exo_joint_ring_6l_kelvin_studio.png" alt="JointRing-6L 中空関節モータドライバ 6L 2oz/1oz 3D PCB (116 FPs, OD94/ID26, RT_FET, J_STATOR_NTC, TMP1075, 0 DRC / 0 Unc)" width="880" />
</p>
<p align="center">
  <sub><strong><code>JointRing-6L</code> 関節駆動部モータドライバ PCB（12関節共通・<code>OD 94 / ID 26 mm</code>・6L 2oz/1oz ハイブリッド・<code>116 FPs / 86 nets / 893 tracks / 162 vias</code>・0 DRC / 0 Unc・<code>3/3</code> 外向き）</strong>：<code>DRV8353RS</code> + <code>6× IPT015N10N5</code> + <strong><code>AS5047P</code></strong> + <strong><code>ICM-42688-P</code></strong> + <strong><code>RT_FET</code> + <code>J_STATOR_NTC (103AT)</code> + <code>U_TEMP_BRD (TMP1075)</code></strong> + <code>3× RC スナバ</code> + <code>5 V Pi フィルタ</code>。</sub>
</p>

<p align="center">
  <img src="assets/exo_pelvic_hub_8l_kelvin_studio.png" alt="PelvicHub-8L 中央ハブ 8L 3D PCB (187 FPs · USB-C · microSD 主 · DNP FRAM · TMP1075 · TMP117 皮膚温度)" width="880" />
</p>

<p align="center">
  <img src="assets/exo_all_boards_3d_gallery.png" alt="BMS / 充電器 / FootGRF / CrutchUI 4基板 3D ギャラリー" width="880" />
</p>

<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L Matte Black + ENIG 3D Studio (134×66mm · 262 FPs · microSD 主 · DNP NAND/FRAM · RT_FET_L/R · J_STATOR_NTC · TMP117)" width="880" />
</p>

<p align="center">
  <img src="assets/EXO_GW1_Backpack_Case_Thermal_IO_Redesign.png" alt="EXO-12DOF / GaitLite-W1 バックパック・腰部ケース再設計 (実 3D B-Rep · IP54 USB-C/microSD フラップ · 冷却ルーバー · TMP117)" width="880" />
</p>
<p align="center">
  <sub><strong>バックパック・腰部ケース再設計（実 OpenCASCADE B-Rep）</strong>：<strong>EXO-12DOF（<code>ASM-100 + EXO_ID_01/01B</code>）</strong> IP54 <code>USB-C+microSD</code> TPU ドア（<code>PEL_119 / EXO_ID_01B</code>）・<code>58.4 V</code> 充電ドック（<code>PEL_120</code>）・2 系統冷却ルーバー・<code>TMP117</code> 皮膚温度プローブ（<code>PEL_121 L/R</code>） · <strong>GaitLite-W1（<code>LW_104</code>, <code>234×92×36 mm</code> 一体出力）</strong> <code>USB-C PD 65W+microSD</code> TPU フラップ（<code>LW_110B</code>）・マイクロルーバー・<code>TMP117</code>（<code>LW_101B</code>）。</sub>
</p>
<details>
<summary><strong>展開: PCB 銅箔レイヤ分解・全 7 回路図・熱 CFD・EMC/KC・KiCad vs Kelvin 比較</strong></summary>

<p align="center">
  <img src="assets/gaitlite_4l_schematic.png" alt="GaitLite-4L 回路図 Rev 3.3 (262 FPs · ERC 0)" width="880" />
</p>
<p align="center">
  <img src="assets/bms_charger_schematics.png" alt="Smart BMS & 充電器 回路図 Rev 3.3 (ERC 0)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_4board_schematics.png" alt="12-DOF Exo 4基板 回路図 Rev 3.3 (ERC 0)" width="880" />
</p>
<p align="center">
  <img src="assets/thermal_and_extreme_stress_simulation.png" alt="Skill #24 極限ストレス & 6ノード Cauer RC 放熱・熱検証" width="880" />
</p>
<p align="center">
  <img src="assets/demo_airflow_thermal_cfd.gif" alt="強制空冷ヒートシンク/ファンダクト vs 自然対流滞留 2D CHT 気流シミュレーション GIF" width="860" />
</p>
<p align="center">
  <img src="assets/airflow_cfd_heatsink_simulation.png" alt="Skill #24 強制空冷ダクト 2D CHT CFD & ファン P-Q マッチング (OpenFOAM chtMultiRegionFoam 出力)" width="880" />
</p>
<p align="center">
  <sub><strong>強制空冷ヒートシンク/ファンダクト &amp; 2D CHT 気流 CFD（<code>airflow_cfd_heatsink_simulator.py</code>）</strong>：<code>40×40×10 mm</code> ブロワファン <code>P–Q</code> × Al6061 16フィン + IP54 メッシュ（<strong><code>3.58 CFM @ 10.6 Pa · 1.42 m/s</code></strong>）・<code>MOSFET 127.3 → 38.6°C (−88.7°C)</code>・<code>皮膚接触 48.3 [FAIL] → 29.6°C [IEC 60601-1 PASS]</code>・<strong><code>pelvic_cooling_duct_heatsink.step</code></strong> + <strong>OpenFOAM <code>chtMultiRegionFoam</code></strong> 出力。</sub>
</p>
<p align="center">
  <img src="assets/emc_kc_global_certification_guide.png" alt="Skill #25 グローバル EMC/電波認証 (KC, FCC, CE RED, TELEC, SRRC) & 接地設計" width="880" />
</p>

<p align="center">
  <img src="assets/regen_emi_and_swing_sts_analysis.png" alt="Rev 3.3 逆起電力回生チョッパ・EMI Piフィルタ・つまずき防止 & 100kg 起立(STS)トルク検証" width="880" />
</p>
<p align="center">
  <sub><strong>Rev 3.3 電磁気保護 &amp; 臨床制御検証</strong>：自律<strong>アクティブ回生ブレーキチョッパ</strong>（<code>Exo 365.4 → 56.48 V</code>, <code>130.5 J</code>・<code>GaitLite 307.5 → 26.53 V</code>, <code>22.6 J</code>）・<strong><code>4.7 Ω + 1 nF</code> RC スナバ</strong>・<strong><code>600 Ω</code> 5 V Pi フィルタ</strong>（<code>−62.0 dB</code>, <code>0.38 mVpp</code>）・<strong>足引きずり防止</strong>（<code>−33.5 → +54.4 mm</code>, <code>MAS 4</code> 保護）・<strong><code>100 kg</code> 起立(STS)マージン</strong>（<code>1.39–1.42×</code>）。</sub>
</p>

<p align="center">
  <img src="assets/battery_bms_charger_architecture.png" alt="バッテリー容量計算・BMS PCB (Rev 3.3)" width="880" />
</p>
<p align="center">
  <img src="assets/swd_firmware_flashing_map.png" alt="SWD / BOOT0 / NRST 書込マップ" width="880" />
</p>
<p align="center">
  <img src="assets/electrical_harness_and_comm_architecture.png" alt="電装・通信構成図" width="880" />
</p>
<p align="center">
  <img src="assets/comm_bus_oscilloscope_si_guide.png" alt="通信 SI オシロガイド (Skill #23)" width="880" />
</p>

### KiCad 10.0.9 vs Kelvin v0.2.6 (Rust) 比較 & ハイブリッド運用

| 項目 | KiCad 10.0.9 | Kelvin v0.2.6 (Rust) | 推奨用途 |
| :--- | :---: | :---: | :--- |
| 公式フットプリント・`.kicad_sch`/`.kicad_pcb` | **正本 (100%)** | 互換 | **KiCad 10** 設計管理 |
| 自動配線 (`262 FPs / 380 nets`) | 手動/外部 | **`27.7 s` (`0 open`)** | **Kelvin v0.2.6** 高速配線 |
| 最終 DRC/ERC・Gerber/Excellon/POS | **出荷ゲート** | 補助 | **KiCad 10 CLI** 最終検証 |
| GPU Studio 3D 描画 (`64 samples`) | 基本 | **`15.3 s` (`188/195` 3D)** | **Kelvin v0.2.6** 視覚確認 |

</details>

<details>
<summary><strong>展開: 12-DOF ISO 128 / 5457 / 7200 図面パック（8 枚 + 構造疲労監査）</strong></summary>

<p align="center">
  <img src="assets/hardware_frame_drawings_and_bom.png" alt="ハードウェアフレーム & 4部位調節機構 CAD 図面プレート（5種無干渉 B-Rep STEP）" width="880" />
</p>
<p align="center">
  <sub><strong>ハードウェアフレーム &amp; 4部位調節機構 CAD 図面プレート（<code>docs/CAD_DESIGN_SPECIFICATION.ko.md</code>）</strong>：OpenCASCADE <code>.STEP</code> 5種（<code>ASM-100/200A/300/400/500</code>・<strong><code>365</code> ソリッド・<code>3,691</code> 面・干渉 <code>0</code></strong>）— 骨盤 <code>310–430</code> (+ <code>PEL-125/122</code>)・大腿 <code>360–480</code>・下腿 <code>340–460</code>・靴 <code>220–300</code> / 足関節高 <code>65–95</code> / 幅 <code>85–112 mm</code>・<a href="assets/structural_fracture_fatigue_audit.png"><strong>Rev 5.0 破壊・疲労監査</strong></a>・<a href="assets/multidisciplinary_ergo_coronal_audit.png"><strong>Rev 6.0 前額面・人間工学監査</strong></a>。</sub>
</p>

#### 12-DOF 臨床外骨格 ISO 128 / 5457 / 7200 図面パック（`Exo12DOF_ISO_Drawing_Pack.pdf`・全8枚）

<p align="center">
  <img src="assets/exo12dof_iso_sheet1_pelvis.png" alt="12-DOF ISO 128 Sheet 1 骨盤シャーシ (EXO-ASM100-101)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_qdd_drawing.png" alt="12-DOF ISO 128 Sheet 2 ASM-200A QDD アクチュエータ (EXO-QDD-201)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet3_legs.png" alt="12-DOF ISO 128 Sheet 3 大腿・下腿伸縮モジュール (EXO-ASM340-301)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet4_afo.png" alt="12-DOF ISO 128 Sheet 4 AFO 靴クレイドル Rev 4.0 (EXO-ASM500-401)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet5_motor_gears.png" alt="12-DOF ISO 128 Sheet 5 モータ内部・24Vブレーキ・中空インボリュート歯車 Z=30/12/54 (EXO-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_iso_sheet6_bearings_fasteners.png" alt="12-DOF ISO 128 Sheet 6 レガシーベアリング図面 (Rev 6.0 は THK RB8016/RB6013 適用)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cover_exploded_drawing.png" alt="12-DOF ISO 128 Sheet 7 外装カバー分解図 (EXO-COV-701)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_length_adjuster_detail_drawing.png" alt="12-DOF ISO 128 Sheet 8 長さ・幅・高さ調節機構詳細図 (EXO-ADJ-801)" width="880" />
</p>
<p align="center">
  <sub><strong>12-DOF 臨床外骨格 8 枚 ISO 128 HLR 図面パック</strong>：<code>EXO-ASM100-101</code>〜<code>EXO-ADJ-801</code>（長さ調節二重ロック・<code>0.5 mm G10</code>・<code>140 mm</code> ケーブルループ・8ページ統合 PDF）。</sub>
</p>

### 3D ケーブルハーネス · Nailboard 図面 · 工場標準モジュール組立図（ISO 128 / 13485）

</details>

<details>
<summary><strong>展開: ケーブル Nailboard・電圧フロー図・モータ/脚部結合・個別製作図・カバー・カットアウェイ (1/2)</strong></summary>

<p align="center">
  <img src="assets/gaitlite_length_adjuster_detail_drawing.png" alt="GaitLite-W1 ISO 128 Sheet 7 調節機構詳細図 (GW1-ADJ-701)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_cable_harness_assembly.png" alt="GaitLite-W1 ケーブルハーネス & Nailboard (GW1-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_cable_harness_assembly.png" alt="12-DOF Exo ケーブルハーネス & Nailboard (EXO-HAR-001)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_system_power_tree_voltage_flow.png" alt="12-DOF Exo システム全体電圧・電源ツリー図 (EXO-PWR-TREE-001)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_system_power_tree_voltage_flow.png" alt="GaitLite-W1 システム全体電圧・電源ツリー図 (GW1-PWR-TREE-001)" width="880" />
</p>

</details>

<p align="center">
  <img src="assets/EXO_Robot_3D_Voltage_Current_Cable_Map.png" alt="12-DOF Exo 実 3D B-Rep 電圧・電流・ケーブル配線オーバーレイ図 (EXO-PWR-ROUTE-002)" width="880" />
</p>
<p align="center">
  <img src="assets/GW1_Robot_3D_Voltage_Current_Cable_Map.png" alt="GaitLite-W1 実 3D B-Rep 電圧・電流・ケーブル配線オーバーレイ図 (GW1-PWR-ROUTE-002)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_modular_assembly_diagrams.png" alt="GaitLite-W1 工場標準モジュール組立図 (GW1-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/pcb_in_enclosure_assembly_drawings.png" alt="ISO 128 実 B-Rep HLR 筐体内 PCB・バッテリー統合組立図 (ALL-PCBA-BAT-ASM-001 Rev 4.0)" width="880" />
</p>
<p align="center">
  <sub><strong>筐体内 PCB・バッテリー統合組立図（実 OpenCASCADE B-Rep HLR · <code>ALL-PCBA-BAT-ASM-001 Rev 4.0</code>）</strong>：<strong><code>PelvicHub-8L + 48V 15S4P LiFePO4 + BMS-4L + 16フィン/40mmファンダクト</code></strong>（<code>STN-A</code>）・<strong><code>JointRing-6L</code> OD94/ID26</strong> <code>AS5047P 1.0±0.15 mm</code>（<code>STN-B</code>）・<strong><code>GaitLite-4L + 21.6V 6S1P (6× 21700) + BMS-6S</code></strong> ポゴドック &amp; <code>BLE 6.0</code> RF 窓（<code>STN-C</code>）。</sub>
</p>
<p align="center">
  <img src="assets/exo12dof_modular_assembly_diagrams.png" alt="12-DOF Exo 工場標準モジュール組立図 (EXO-ASM-STD-001)" width="880" />
</p>
<p align="center">
  <img src="assets/EXO_AllParts_3DP_BuildPlates.png" alt="EXO-12DOF 全部品 3D プリントビルドプレート (120種 / 125 STLs, 22 .3MF)" width="880" />
</p>
<p align="center">
  <img src="assets/GW1_AllParts_3DP_BuildPlates.png" alt="GaitLite-W1 全部品 3D プリントビルドプレート (81種 / 81 STLs, 7 .3MF)" width="880" />
</p>
<details>
<summary><strong>展開: ケーブル Nailboard・電圧フロー図・モータ/脚部結合・個別製作図・カバー・カットアウェイ (2/2)</strong></summary>

<p align="center">
  <img src="assets/exo12dof_motor_frame_coupling_assembly.png" alt="12-DOF Exo モーター・フレーム結合断面図およびロックタイト基準 (EXO-CPL-202)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_motor_frame_coupling_assembly.png" alt="GaitLite-W1 モーター・フレーム結合断面図およびロックタイト基準 (GW1-CPL-202)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_leg_frame_assembly_drawing.png" alt="GaitLite-W1 大腿フレーム・Ø6 受動外転ヒンジ・カフ実 B-Rep 分解組立図 (GW1-LEG-301 Rev 5.0)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab01_pelvis_qdd_parts.png" alt="12-DOF Exo 個別部品製作図 1 — 骨盤・QDD (EXO-FAB-01)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab02_leg_frame_parts.png" alt="12-DOF Exo 個別部品製作図 2 — 脚フレーム伸縮部 (EXO-FAB-02)" width="880" />
</p>
<p align="center">
  <img src="assets/exo12dof_fab03_foot_cuff_mold_parts.png" alt="12-DOF Exo 個別部品製作図 3 — 足首・足板・カフ・成形シェル・G10 (EXO-FAB-03)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_fab01_spine_wings_qdd_parts.png" alt="GaitLite-W1 個別部品製作図 1 — 脊椎・ウエスト・QDD (GW1-FAB-01)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_fab02_leg_arm_mold_parts.png" alt="GaitLite-W1 個別部品製作図 2 — 大腿アーム・スライダー・成形シェル (GW1-FAB-02)" width="880" />
</p>
<p align="center">
  <img src="assets/product_industrial_design_covers.png" alt="製品外装カバー (PC-ABS · 1,549.4 g)" width="880" />
</p>
<p align="center">
  <img src="assets/illustrate_gaitlite_w1_cutaway.png" alt="GaitLite-W1 boraiks/illustrate 3D 断面" width="435" />
  <img src="assets/illustrate_exo12dof_qdd_cutaway.png" alt="12-DOF QDD boraiks/illustrate 3D 断面" width="435" />
</p>

<p align="center">
  <img src="assets/demo_leg_joint_adjuster_detail.gif" alt="4幕マクロ調節機構ディテール GIF（無干渉 B-Rep STL）" width="840" />
</p>

<p align="center">
  <img src="assets/demo_wearable_sizing_enclosure_cad.gif" alt="OpenCASCADE B-Rep 1,993 部品 装着型外骨格サイズ調整・ASM-100 IP54 骨盤分解図" width="840" />
</p>
<p align="center">
  <sub><strong>実 B-Rep 装着型外骨格 &amp; 1,993 部品マスター eBOM（<code>mechanical_assembly_bom_cad.py</code> + Build123d <code>.STEP</code>）</strong>：<strong><code>7</code> モジュール・<code>160</code> 品番・総 <code>1,993</code> 部品（ISO 締結部品 <code>1,012</code> 個）・<code>35.30 kg</code></strong>・<strong><code>155–195 cm</code> 3 軸伸縮</strong>＋<code>ASM-100</code> <code>PC/ABS</code> IP54 骨盤分解図（<code>HGR15R</code> / <code>PEL-125/122</code> / <code>RB8016/RB6013</code> / Y 軸穴 / <code>±15 mm</code> ICR）。</sub>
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

### 超軽量日常歩行アシストロボット（`GaitLite-W1` Rev 6.0 · `2.44 kg` 実測質量 · `ANSUR II` `330–420 mm` · 非荷重補助専用）

> 詳細設計書（韓国語）：**[docs/GAITLITE_W1_DESIGN_SPEC.ko.md](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md)**

</details>

<p align="center">
  <img src="assets/demo_lightweight_daily_hip_robot.gif" alt="GaitLite-W1 実測 2.44 kg 日常歩行アシスト股関節ウェアラブル" width="840" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_manufacturing_drawings.png" alt="GaitLite-W1 Rev 2.0 断面製造図・BOM" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_cad_blueprint.png" alt="GaitLite-W1 Rev 2.0 正投影 CAD 図面" width="880" />
</p>
<details>
<summary><strong>展開: GaitLite-W1 ISO 図面パック（6 枚）・PCB マクロ・金型/3DP DFM</strong></summary>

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
  <img src="assets/gaitlite_iso_sheet5_motor_gears.png" alt="GaitLite-W1 ISO 128 Sheet 5 モータ内部・14極ロータ・インボリュート歯車 Z=18/12/42 (GW1-MOT-501)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_iso_sheet6_bearings_fasteners.png" alt="GaitLite-W1 ISO 128 Sheet 6 6802ZZ・RU42 軸受・ISO 4762 M2.5–M4 (GW1-BRG-601)" width="880" />
</p>
<p align="center">
  <img src="assets/lightweight_hip_pcb_artwork.png" alt="GaitLite-4L 118x64 mm 4層 2 oz メインボード KiCad 10.0.9 + Kelvin v0.2.6 Rust (Rev 3.3 Apple Matte Black + ENIG)" width="880" />
</p>
<p align="center">
  <img src="assets/gaitlite_pcb_kelvin_studio.png" alt="GaitLite-4L Kelvin v0.2.6 スタジオ 3D PCB レンダー (Apple Matte Black + ENIG)" width="435" />
  <img src="assets/gaitlite_pcb_imu_macro.png" alt="GaitLite-4L ICM-42688-P LGA-14 + MLCC デカップリング マクロ 3D レンダー" width="435" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-4L</code> 単一 4層 2 oz 統合メインボード（<code>134×66 mm</code>・Rev 3.3 Apple Matte Black + ENIG・KiCad 10.0.9 + Kelvin v0.2.6）</strong>：公式フットプリント <code>208</code> 個・<code>STM32G474RET6</code> + <code>2× DRV8316CR</code> + <code>STUSB4500</code> PD 3.0 + <strong><code>TI BQ25756RRVR</code></strong> + <code>nRF54L15</code> BLE 6.0 + <strong><code>ICM-42688-P</code> + <code>BMM350</code>（モータから <code>54.45 mm</code>）</strong> + <code>J_ESTOP</code> + 4ボタン + <code>3×FID / 5×ICT</code> · <strong><code>2,759</code> トラック・<code>359</code> ビア・<code>DRC/ERC: 0 Errors · 0 Unconnected</code>（64-sample Studio）</strong>。</sub>
</p>
<p align="center">
  <img src="assets/gaitlite_mold_and_3dp_dfm.png" alt="GaitLite-W1 金型製作（.STEP）および 3D プリント（.3MF/.STL）DFM パック" width="880" />
</p>
<p align="center">
  <sub><strong><code>GaitLite-W1</code> 射出成形金型（<code>.STEP</code>）＆ 3D プリント（<code>.3MF</code>/<code>.STL</code>）DFM パック</strong>：金型 <code>3/3 PASS</code>・3DP <code>4/4 PASS</code>（<code>250×250 mm</code> 統合プレート <code>123.9 KB</code>）。</sub>
</p>

#### 部品別組立ガイド（作業指示書 — `gait-robot-assembly-guide`, ISO 13485）

</details>

<p align="center">
  <img src="assets/parts_assembly_guide_overview.png" alt="GaitLite-W1・12-DOF 臨床外骨格 ISO 13485 部品別組立ガイド概要ポスター" width="880" />
</p>
<p align="center">
  <sub><strong><code>gait-robot-assembly-guide</code> 検証済（<code>7/7 Unit Tests OK</code>・Pure Python 3 Stdlib）</strong>：<strong>GaitLite-W1</strong>（<code>51</code> PNs / <code>146</code> pcs・9 工程・156 分・<a href="./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md">組立ガイド KO</a>）・<strong>12-DOF 臨床外骨格</strong>（<code>160</code> PNs / <code>1,993</code> pcs・7 モジュール 15 工程・454 分・<a href="./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md">組立ガイド KO</a>）・スキル：<a href="./skills/gait-robot-assembly-guide/SKILL.md">SKILL.md</a>。</sub>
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

## 28 種スキル一覧（5 つのエンジニアリング領域グループ）

> プラグインローダー互換性のため物理パスは `skills/<skill-id>/` を維持しつつ、本表および **[docs/SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md)** では **5 領域（A〜E）** に論理分類しています。

### Group A — ソフトウェア・制御・ROS 2・ビジョン・AI/RL・個別最適化 HiLO（7）
| # | スキル | 領域層 | エントリー |
| :-: | :--- | :--- | :--- |
| 1 | **`gait-robotics-algorithms`** | 知覚(`R_sb` IMU/ZUPT)・オドメトリ(`docs/13`)・足部3重融合・足引きずり防止・**臨床FSM/旋回/後退/転倒回復/クローヌス(`docs/14`)** | [SKILL.md](./skills/gait-robotics-algorithms/SKILL.md) |
| 2 | **`gait-robot-active-control-software`** | 2自由度CTC(`from_anthropometry`)・透明モード・DOB/ADRC/ESO・HZDベジェ・ゼロヒープ **C++20/C99** | [SKILL.md](./skills/gait-robot-active-control-software/SKILL.md) |
| 3 | **`gait-robot-ros2-integration`** | **ROS 2 Jazzy/Humble `ros2_control`**・`crc16_ccitt`・`anthropometry:` YAML・Xacro・TF2 | [SKILL.md](./skills/gait-robot-ros2-integration/SKILL.md) |
| 4 | **`gait-robot-vision-perception`** | 車載 **RGB-D/ステレオ/ToF**・階段/坂道/障害物認識・プライバシー・IMU/FSR フォールバック | [SKILL.md](./skills/gait-robot-vision-perception/SKILL.md) |
| 5 | **`gait-robot-rl-sim2real`** | **Sim-to-Real RL**・Domain Randomization・Layer-0 **HOCBF/NaN/WD**・ゼロヒープ **MLP** | [SKILL.md](./skills/gait-robot-rl-sim2real/SKILL.md) |
| 6 | **`gait-robot-ai-llm-integration`** | 3層 **Edge AI/LLM** 予算・音声 JSON ガードレール・根拠ベース SOAP 臨床レポート | [SKILL.md](./skills/gait-robot-ai-llm-integration/SKILL.md) |
| 7 | **`gait-robot-user-personalization-hilo`** | **3分校正・Safe HiLO (`GP-BO`/`CMA-ES`)**・**Locked-Weight RMA**・漸減支援・C99/C++20 プロファイル（`docs/22`） | [SKILL.md](./skills/gait-robot-user-personalization-hilo/SKILL.md) |

### Group B — 機構ハードウェア・CAD/CAE・材料・製図・組立（7）
| # | スキル | 領域層 | エントリー |
| :-: | :--- | :--- | :--- |
| 8 | **`gait-robot-design-blender`** | BLDC/QDD/波動歯車・**PCB 整合筐体 DFM/DFA**・Blender CAD・URDF/MJCF | [SKILL.md](./skills/gait-robot-design-blender/SKILL.md) |
| 9 | **`gait-robot-lightweight-daily-wearable`** | `< 2.5–3.5 kg` 日常エクソスーツ・`< 50 dBA` UX・ボーデン Capstan・最小センサ分類 | [SKILL.md](./skills/gait-robot-lightweight-daily-wearable/SKILL.md) |
| 10 | **`gait-robot-materials-and-components`** | **CFRP/Ti/Al 7075** 疲労・ガルバニック・eGaN/Si・**MISUMI/Mouser/DeviceMart/Eleparts** BOM CSV | [SKILL.md](./skills/gait-robot-materials-and-components/SKILL.md) |
| 11 | **`gait-robot-bearings-motors-and-drivetrain`** | **THK `RB`/`RU` ベアリング**・モータ分解 SVG/SOP・市販モータ **8ゲート互換性** | [SKILL.md](./skills/gait-robot-bearings-motors-and-drivetrain/SKILL.md) |
| 12 | **`gait-robot-opensource-cad-cae-web3d`** | **12リポジトリ OSS CAD/CAE/Web3D**（`FreeCAD`/`CadQuery`/`build123d`/`Pyleecan`/`Elmer`/`CalculiX`/`Three.js`） | [SKILL.md](./skills/gait-robot-opensource-cad-cae-web3d/SKILL.md) |
| 13 | **`gait-robot-technical-drawings`** | **ISO 128 / 5457 / 7200** モノクロ図面エンジン（HLR・断面・BOM・`.SVG/.PDF/.PNG`） | [SKILL.md](./skills/gait-robot-technical-drawings/SKILL.md) |
| 14 | **`gait-robot-assembly-guide`** | **ISO 13485** 部品別組立作業標準書(WI)・Mermaid DAG・トルク・ポカヨケ・EOL QC | [SKILL.md](./skills/gait-robot-assembly-guide/SKILL.md) |

### Group C — 電子回路・PCB・ハーネス・通信 SI・熱ストレス（4）
| # | スキル | 領域層 | エントリー |
| :-: | :--- | :--- | :--- |
| 15 | **`gait-robot-pcb-hardware-design`** | **17-PCB(`8L/6L/4L/2L`)**・A\*ルータ・KiCad 9/10・Specctra `.dsn`・Cauer 熱・**PrimePCB 20ゲート + RF監査** | [SKILL.md](./skills/gait-robot-pcb-hardware-design/SKILL.md) |
| 16 | **`gait-robot-electrical-system-harness`** | `S×P` **Li-ion/LiFePO4**・100 kg+ 設計・`I²t` 発火/圧着・AWG(`≤ 2.5%`)・E-Stop/STO | [SKILL.md](./skills/gait-robot-electrical-system-harness/SKILL.md) |
| 17 | **`gait-robot-comm-bus-signal-integrity`** | **通信バス SI**（`I2C/UART` 2 m 限界・`CAN-FD 5 Mbps` split 終端・`RS-485`・`EtherCAT`） | [SKILL.md](./skills/gait-robot-comm-bus-signal-integrity/SKILL.md) |
| 18 | **`gait-robot-thermal-stress-testing`** | 6大極限熱/拘束/回生ストレス・ヒートシンク/CFD・**`IEC 60601-1` `41/43°C`**・C99/C++20 | [SKILL.md](./skills/gait-robot-thermal-stress-testing/SKILL.md) |

### Group D — ファームウェア・無線 BLE/Wi-Fi・電波/EMC 認証（4）
| # | スキル | 領域層 | エントリー |
| :-: | :--- | :--- | :--- |
| 19 | **`gait-robot-electronics-firmware`** | 20–40 kHz FOC・C99 SVPWM/STO・2階層バス(`docs/10`)・**12種エンコーダ(`docs/12`)**・書込み | [SKILL.md](./skills/gait-robot-electronics-firmware/SKILL.md) |
| 20 | **`gait-robot-esp32-nrf-firmware`** | **Nordic nRF(Zephyr/MCUboot)**・**ESP32(ESP-IDF/NimBLE)**・`56` UUID(`docs/09`)・Flutter SDK | [SKILL.md](./skills/gait-robot-esp32-nrf-firmware/SKILL.md) |
| 21 | **`gait-robot-wireless-ble-mobile-control`** | BLE 6.0/6.2 & Wi-Fi 6・**`B7_RF_CERT_TEST`(LPF/`SWF`/`DTM`/`RP-SMA`)**・**OSS EM 6ファイル(`openEMS`/`gerber2ems`/`Palace`/`scikit-rf`, `docs/16`)** | [SKILL.md](./skills/gait-robot-wireless-ble-mobile-control/SKILL.md) |
| 22 | **`gait-robot-emc-kc-certification`** | 5地域 **KC/FCC/CE RED/TELEC/SRRC**・**モジュール再利用・`SAR`/`MPE`・2.4/5 GHz `.kicad_pcb` RF監査(`docs/16`)** | [SKILL.md](./skills/gait-robot-emc-kc-certification/SKILL.md) |

### Group E — シミュレーション・デジタルツイン・V&V・医療認証・SW 構成管理（6）
| # | スキル | 領域層 | エントリー |
| :-: | :--- | :--- | :--- |
| 23 | **`gait-robot-interactive-simulator`** | オフライン **HTML5 Canvas** + **MuJoCo 3D** 検証・`135.3 kg` フルロード/寸法(`docs/15`) | [SKILL.md](./skills/gait-robot-interactive-simulator/SKILL.md) |
| 24 | **`gait-robot-3d-engineering-builds`** | **`@meta_pavy` 13パネル 3D ツイン** + **6種断面解説・引用検証・4状態視覚 QA(`docs/11`)** | [SKILL.md](./skills/gait-robot-3d-engineering-builds/SKILL.md) |
| 25 | **`gait-robot-validation-regulatory`** | HIL ダイナモ・故障注入・ISO 14971 FMEA・IEC 60601/80601/62304・MCID | [SKILL.md](./skills/gait-robot-validation-regulatory/SKILL.md) |
| 26 | **`gait-robot-medical-certification`** | **MFDS / FDA 510(k) `PHL` / EU MDR** 経路＋ **16ゲート設計ギャップ監査** | [SKILL.md](./skills/gait-robot-medical-certification/SKILL.md) |
| 27 | **`gait-robot-iec62304-sw-lifecycle-cm`** | **IEC 62304 §5–9・IEEE 828 SCMP** 10ファイル生成・**SOUP**・**CycloneDX 1.5 SBOM**・**12ゲート監査**（`docs/19`） | [SKILL.md](./skills/gait-robot-iec62304-sw-lifecycle-cm/SKILL.md) |
| 28 | **`gait-robot-master-orchestrator`** | **単一コマンド SSOT オーケストレータ**（**29/29**）・**ASME V&V 40 16コーナー**・**HIL 残差検証**・**SL-1..SL-15**・**29スキル CI 認証**（`docs/20`） | [SKILL.md](./skills/gait-robot-master-orchestrator/SKILL.md) |
| 29 | **`gait-robot-adversarial-design-critic`** | **敵対的レッドチーム設計批評**（`CRIT-01..CRIT-12`）：3軸長さ調整・足首直線整列・コイル/ブレーキ・ファン固定・グロメット・ECAD/MCAD整合・DRC/ERC・成果物欠落チェック（`--strict`） | [SKILL.md](./skills/gait-robot-adversarial-design-critic/SKILL.md) |

---

## クイックスタートレシピ

### 1. 患者個別 12-DOF 完全麻痺（SCI）正常歩行ソフトウェアバンドル生成
```bash
uv run python skills/gait-robotics-algorithms/scripts/generate_gait_software.py \
  --disorder complete_sci --height 1.72 --mass 70 \
  --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --ankle-height 0.07 --foot-len 0.27 --foot-width 0.10 \
  --include-ros2 --out-dir ./my_sci_robot
```

### 2. 同一寸法 12-DOF URDF（`<ros2_control>`）& MuJoCo MJCF 出力
```bash
uv run python skills/gait-robot-design-blender/scripts/urdf_mjcf_exporter.py \
  --mode complete_sci --dof-mode 12dof --ros2-control \
  --height 1.72 --mass 70 --pelvis-width 0.35 --thigh-len 0.43 --shank-len 0.42 \
  --foot-len 0.27 --foot-width 0.10 --out-dir ./my_sci_robot/models
```

### 3. モジュール型 PCB・モータドライバ BOM・KiCad DRC・Ngspice `.cir` 生成
```bash
uv run python skills/gait-robot-pcb-hardware-design/scripts/pcb_and_driver_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/pcb
```

### 4. 電装システム：バッテリーパック・ハーネス切断表・ピン配列・Mermaid 単線結線図
```bash
uv run python skills/gait-robot-electrical-system-harness/scripts/electrical_system_harness_designer.py \
  --profile complete_sci_12dof --out-dir ./my_sci_robot/electrical
```

### 5. オフライン対話型 HTML5 Web シミュレータ & MuJoCo 3D 検証
```bash
# 追加インストール・ネット接続不要でブラウザからそのまま実行
uv run python skills/gait-robot-interactive-simulator/scripts/generate_web_gait_simulator.py \
  --disorder complete_sci --out ./my_sci_robot/gait_simulator.html

# 4 シナリオ (flat_walk, push_perturbation, estop_fault, sensor_dropout) を自動検証
uv run python skills/gait-robot-interactive-simulator/scripts/mujoco_gait_sim.py \
  --mode complete_sci --dof-mode 12dof --mjcf ./my_sci_robot/models/gait_exo_complete_sci.xml --scenario all
```

---

## ディープリサーチ知識ベース & 仕様書（`docs/`）

| 文書 | 内容 |
| :--- | :--- |
| [SKILLS-SPECIFICATION.md](./docs/SKILLS-SPECIFICATION.md) | **全 29 スキル公式仕様書（`v1.50.0`・5 領域グループ・`uv` Python 3.12）** — 共通不変条件、入出力契約、CLI、検証ゲート |
| [01-gait-disorders-clinical-research.md](./docs/01-gait-disorders-clinical-research.md) | SCI（Miller 2016）、脳卒中（Mehrholz 2020）、パーキンソン病 FOG（Kim 2024 *Nature Medicine*）、CP 尖足/クラウチ歩行（Lerner 2017）、Perera（2006）MCID |
| [02-biomechanics-energetics-and-power-output.md](./docs/02-biomechanics-energetics-and-power-output.md) | Collins（2015）、Browning（2007）、**Mooney（2014）AF**、**Yandell（2017）**インターフェース損失、Luo（2024）までの代謝効率系譜 |
| [03-actuator-physics-mechatronics-and-kinematics.md](./docs/03-actuator-physics-mechatronics-and-kinematics.md) | ギャップ半径スケーリング、QDD/SEA 物理、**Näf（2019）**アライメント誤差分類、Atalante・WalkON Suit |
| [04-advanced-control-neurointerfaces-and-ai.md](./docs/04-advanced-control-neurointerfaces-and-ai.md) | **HZD**、**Ames（2019）CBF**、**EES/BSI**（Wagner 2018; Lorach 2023）、Sim-to-Real RL & AMP |
| [05-open-source-mechanical-cae-and-eda-stack.md](./docs/05-open-source-mechanical-cae-and-eda-stack.md) | **14 種 OSS スタック**: SolidCraft/FreeCAD/CadQuery/build123d/OpenSCAD、Pyleecan/Elmer/CalculiX、Three.js/glTF/meshopt/Model Viewer、**OpenPE & Backplane Works** |
| [06-electric-motor-and-driver-physics-research.md](./docs/06-electric-motor-and-driver-physics-research.md) | **モータ & ドライバ深層物理**: Seok(2015)、Yu(2020 `36s42p`)、Maxwell せん断、**Bertotti(1988)**、NdFeB 減磁、**Kolar & Round(2006)**、**Harnefors & Nee(1998)**、Si vs eGaN・Miller `dV/dt` |
| [07-humanoid-rl-sim2real-open-source-ecosystem.md](./docs/07-humanoid-rl-sim2real-open-source-ecosystem.md) | **16 種オープンソース人型 RL / Sim2Real / VLA リポジトリ**: `IsaacLab`、`mujoco_playground`、`mujoco_menagerie`、`HumanoidBench`、`loco-mujoco`、`GMR`、`PHC`、`ASAP`、`HOVER`、`holosoma`、`Isaac-GR00T`、`unitree_sdk2`（旧 Isaac Gym 警告 + 外骨格 HOCBF 適用） |
| [08-ai-gemini-pcb-design-tips-and-ecosystem.md](./docs/08-ai-gemini-pcb-design-tips-and-ecosystem.md) | **X.com PCB 設計 Tips 15選 · Gemini 回路/PCB · PrimePCB(`17.2%`/`44.1%`/`74.7%`) · 2026 GitHub AI-PCB スキル/MCP** |
| [09-wearable-gait-robot-ble-gatt-specification.md](./docs/09-wearable-gait-robot-ble-gatt-specification.md) | **ウェアラブル歩行ロボット BLE GATT 仕様書 & `56` UUID レジストリ**（`7a40xxxx-...`・C99/Dart/Swift/Kotlin 生成） |
| [10-joint-to-central-sensor-bus-architecture.md](./docs/10-joint-to-central-sensor-bus-architecture.md) | **関節↔中央ボード 2 階層センサバス & 距離・`I2C ≤ 400 pF` リンタ仕様**（`CAN-FD`/`EtherCAT`/`RS-422`/`SPI`/`UART`・`CRC-16` `16B/24B/20B` & ROS 2 コーデック） |
| [11-interactive-cutaway-explainers-and-visual-qa.md](./docs/11-interactive-cutaway-explainers-and-visual-qa.md) | **サブシステム断面解説・4 状態視覚 QA・引用検証**（`boraiks/illustrate` MIT パターン・6 種サブシステム・連携ガイド） |
| [12-motor-angle-encoders-magnetic-offaxis-inductive.md](./docs/12-motor-angle-encoders-magnetic-offaxis-inductive.md) | **モータ角度エンコーダ設計・リンタ**（`AS5600`/`AS5047P`/`MT6835`/`TLE5012B`/`RM44` vs `RJ45`、`AksIM-2`/`iC-MU`/`IncOder`、8 規則・C99） |
| [13-gait-odometry-distance-speed-and-cadence.md](./docs/13-gait-odometry-distance-speed-and-cadence.md) | **リアルタイム歩行オドメトリ**（FK + ZUPT 融合、距離・速度・歩幅・ケイデンス・`10MWT`/`6MWT`・C++20/C99） |
| [14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md](./docs/14-clinical-fsm-turning-recovery-clonus-and-anthropometry.md) | **臨床マスター FSM・旋回/後退・つまずき/滑り/転倒回復・クローヌス抑制・人体寸法伝播**（足引きずり統合・`6.5 Hz` ノッチ・筋疲労 AAN・ICP・トレッドミル/BWS） |
| [16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md](./docs/16-ble-wifi-rf-certification-sar-and-opensource-em-sim.md) | **BLE/Wi-Fi 電波認証ハードウェア・`SAR`/`MPE`・OSS EM シミュレーション**（モジュール再利用・`FL_RF`/`SWF`/`DTM`・`openEMS`/`gerber2ems`/`Palace`/`scikit-rf`） |
| [18-scientific-foundations-theories-papers-and-standards.md](./docs/18-scientific-foundations-theories-papers-and-standards.md) | **基礎理論・検証済み `51` DOI 査読論文・`40+` 国際規格・`45+` OSS エコシステム総覧**（全 28 スキル対応表） |
| [19-iec62304-software-configuration-management-and-lifecycle.md](./docs/19-iec62304-software-configuration-management-and-lifecycle.md) | **医療機器ソフトウェア構成管理 (SCM)・ライフサイクル規格ガイド（`v1.44.0`）** — `IEC 62304` §5–9・`IEEE 828`・**MFDS / FDA 2023 / EU MDR**・`CycloneDX 1.5` SBOM |
| [20-master-orchestration-asme-vv40-hil-and-reliability.md](./docs/20-master-orchestration-asme-vv40-hil-and-reliability.md) | **統合マスターオーケストレータ・ASME V&V 40 16コーナー検証・HIL 残差監査・28スキル CI 認証（`v1.49.0`）** |
| [21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md](./docs/21-rigid-body-dynamics-jacobians-ekf-and-textbook-foundations.md) | **剛体動力学・`SE(3)` PoE・3-DOF ハイブリッド GRF/衝撃・VHIP・Joseph EKF・DARE LQR** |
| [22-user-personalization-hilo-bo-cmaes-and-rma.md](./docs/22-user-personalization-hilo-bo-cmaes-and-rma.md) | **個人最適化・Safe HiLO (`GP-BO`/`CMA-ES`)・Locked-Weight RMA・段階的支援低減（`v1.49.0`）** |
| [paper/main.pdf](./docs/paper/main.pdf) | **arXiv プレプリント論文（`v1.49.0`, LaTeX/PDF）** — 28 スキル構成・4 層制御・ASME V&V 40・92 件検証済参考文献 |
| [15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md](./docs/15-sci-patient-anthropometry-full-load-physics-and-lessons-learned.md) | **SCI 体重/BMI 文献・`135.30 kg` 全負荷物理・12 の設計教訓 (`Rev 1.0 → 6.4`)** |
| [17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md](./docs/17-anatomical-musculoskeletal-phri-and-myosuite-cosim.md) | **18 筋 Rajagopal + Voigt pHRI + `±15 mm` ICR + `MyoSuite` 80 筋ツイン** |
| [23-per-board-temperature-sensing-and-thermal-telemetry.md](./docs/23-per-board-temperature-sensing-and-thermal-telemetry.md) | **基板別温度センサ（`TMP117`/`TMP1075`/`103AT` NTC）・`ALERT→STO`・8B CAN-FD** |
| [24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md](./docs/24-pelvic-driven-gait-and-multi-imu-sensor-fusion.md) | **骨盤駆動歩行意図・Hip-Hiking 補正・15-IMU 分散融合** |
| [25-clinical-gait-speed-credibility-and-realtime-validation.md](./docs/25-clinical-gait-speed-credibility-and-realtime-validation.md) | **臨床歩行速度信頼性基準（`0.258 m/s`, Louie 2015）・`1.00×` 実時間 GIF** |
| [26-pcb-connector-orientation-and-mating-cable-bom.ko.md](./docs/26-pcb-connector-orientation-and-mating-cable-bom.ko.md) | **PCB コネクタ向き（`47/47`）・Rev 4.5 Web検索データシート/SWD監査（`993 FPs`, `7/7 ERC 0`, 15区画回路図）・ケーブル BOM** |
| [27-unified-realtime-telemetry-and-control-room.ko.md](./docs/27-unified-realtime-telemetry-and-control-room.ko.md) | **BLE 非依存・ゼロ負荷監視（`CAN-FD` 0% スニファ / `LAN9252` DMA / `RTT` / `microSD`）・熱検証** |

### 新規 — LEGO式 0→完成 組立マニュアル & 統合監視 / モーター熱検証

<p align="center">
  <img src="assets/GaitLite_W1_LEGO_Manual_Preview.png" alt="GaitLite-W1 LEGO式組立マニュアル" width="49%" />
  <img src="assets/EXO12DOF_LEGO_Manual_Preview.png" alt="EXO-12DOF LEGO式組立マニュアル" width="49%" />
</p>
<p align="center">
  <img src="assets/unified_control_room_and_motor_thermal.png" alt="モーター熱シミュレーション & 4階層統合監視アーキテクチャ" width="92%" />
</p>
| **8 大設計・組立・監査仕様書 (`.ko.md`)** | [EXO CAD](./docs/CAD_DESIGN_SPECIFICATION.ko.md) · [GW1 CAD](./docs/GAITLITE_W1_DESIGN_SPEC.ko.md) · [Battery/BMS](./docs/BATTERY_BMS_CHARGER_DESIGN_SPEC.ko.md) · [Harness](./docs/ELECTRICAL_SYSTEM_AND_HARNESS_SPEC.ko.md) · [Comm SI](./docs/COMM_BUS_AND_HARNESS_SPEC.ko.md) · [EXO WI](./docs/EXO12DOF_ASSEMBLY_GUIDE.ko.md) · [GW1 WI](./docs/GAITLITE_W1_ASSEMBLY_GUIDE.ko.md) · [Audit](./docs/PRODUCTION_ORDERING_RELEASE_AUDIT.ko.md) |
| [PLUGIN-ECOSYSTEM-CODESIGN.md](./docs/PLUGIN-ECOSYSTEM-CODESIGN.md) | 28 スキル + Antigravity 公式 Robotics / CAD / Blender プラグイン 7 段階 Co-Design ガイド |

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

> **Python ランタイム (`uv`):** コアスクリプトは [`pyproject.toml`](./pyproject.toml) / [`.python-version`](./.python-version)（`3.12`, `[tool.uv] package = false`）管理の**外部依存ゼロ**です。基本実行は `uv run python ...`、任意パッケージは `uv run --extra sim|cad|rf python ...` を使用してください。

```bash
# uv で 29 スキル全ユニットテストを実行（723 件）
for d in skills/*/scripts; do
  uv run python -m unittest discover -s "$d" -p "test_*.py" -v
done

# TypeScript ブリッジテストを実行（6 件）
bun run skills/gait-robotics-algorithms/scripts/gait_control_bridge.ts --test
```

---

## リポジトリ構成

```text
gait-robotics-skills/
├── .python-version                    # uv 固定 Python 3.12
├── pyproject.toml                     # uv 設定（コア依存なし + sim/cad/rf extra）
├── plugin.json                        # Antigravity ネイティブマニフェスト (v1.49.0)
├── .claude-plugin/
│   ├── plugin.json                    # Claude Code プラグインマニフェスト
│   └── marketplace.json               # Claude Code マーケットプレイスカタログ
├── .codex-plugin/plugin.json          # OpenAI Codex プラグインマニフェスト
├── .agents/plugins/marketplace.json   # OpenAI Codex マーケットプレイスカタログ
├── .github/workflows/ci.yml           # 自動 CI (uv / Python 3.12 + Bun)
├── assets/logo.svg                    # ベクターロゴ
├── rules/AGENTS.md                    # 共通 SI・REP-103・uv・ハード/制御安全ルール
├── docs/                              # ディープリサーチ論文整理 + SKILLS-SPECIFICATION.md
├── samples/                           # リファレンスロボット 2 種 (EXO-12DOF / GaitLite-W1)
├── skills/                            # 独立した 28 種フルスタック・スキル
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
