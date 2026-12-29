# 假如你今天在普通人救命值班

> 面向零医学基础大众的 **临床推理 / 海龟汤式桌面游戏**  
> Python + PySide6 · 4 大真实医疗场景 · 44 个科室/地点区域 · 453 道病例（持续扩充中）

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/GUI-PySide6-41CD52.svg)](https://doc.qt.io/qtforpython/)
[![Cases](https://img.shields.io/badge/Cases-453-0F766E.svg)](data/packs/)

**仓库地址：** <https://github.com/3Asterism/lifesaver_shift_game>

---

## 这是什么

你是一名“普通人救命值班”接线员。患者会带着各自的现场叙述来到你面前——从社区门诊里的长期干咳、反复腹痛，到急诊抢救室里的胸痛大汗，再到居家的烫伤、误服与高热惊厥。你需要在有限时间里：

1. **点击线索追问**，拼出真实病史、查体和化验单；
2. **做出两阶段临床抉择**，识别红旗、避开危险操作；
3. **查看医学复盘**，理解真实诊断、机制和指南依据。

游戏中的病例参考真实门诊/急诊临床场景、权威指南和经典医学病例改编，**仅用于医学科普与逻辑推理训练，不构成医疗建议**。出现紧急情况请立即拨打 **120**，并遵从现场专业急救人员指导。

![门诊问诊界面](docs/screenshots/01_initial.png)

---

## 核心特色

- **4 个统一场景、44 个真实区域**
  - 门诊与社区医疗 · 问诊篇：全科/社区、心内/高血压、内分泌/糖尿病、呼吸、消化/肝病、神经、肾内、皮肤性病、眼科、耳鼻喉、口腔、妇科/产科、乳腺外科、儿科、体检报告、检验/影像/内镜等真实门诊区域。
  - 急诊与抢救 · 急症篇：分诊/预检、院前急救、中毒抢救室、急诊抢救室、胸痛中心、卒中中心、急诊外科、急诊留观等。
  - 住院病房与手术室 · 住院篇：心内科病房、内科综合病房、神经/外科病房、ICU、手术室/麻醉恢复、产科病房等。
  - 院外与特殊环境 · 现场篇：居家/宿舍、校园/职场/公共场所、户外/运动现场、交通/旅行途中，以及高原、严寒、水域等特殊环境。
- **简单 / 中等 / 困难分开抽题，另有混合难度**：默认进入「🎲 混合难度」，把当前场景的简单、中等、困难全部题目混在一起随机抽，开局就能遇到不同难度；也可以在下拉框主动筛选为简单、中等或困难。
- **453 道病例、28 个源题库包**：涵盖成人门诊问诊、慢病共病（糖尿病、高血压、高脂血症、慢性肾病等）、急诊与抢救、住院与手术、院外与特殊环境、国际经典名例、中药与偏方安全等。源题库文件保留独立专题结构，启动时自动归并到 4 个场景。
- **动态值班队列**：每个场景的全部病例进入候诊池，看板保持 8 个患者卡位。
  - 患者脱险、预后不良或抢救无效后，最终卡片先保留在看板展示最终表情与状态；点击“接听下一床来电”后才清走当前卡片并从候诊池补位；全部步骤选对时显示“完美医疗”提示。
  - 抢救无效患者的死亡卡同样保留至点击下一床；累计达到 **3 例**时本轮值班失败，弹窗确认后重新开始本轮。
- **看板自动定位**：每次激活新病例，右侧看板自动滚动到该病例所在的门诊/区域，不需要手动翻找。
- **看单式推理**：两阶段线索追问 + 临床演进 + 阶段抉择，所有病名和机制只在选择后的复盘里揭示。
- **医学复盘**：每道病例提供真实诊断、保命口诀、避坑红线、120 沟通话术和指南/文献出处。
- **音画联动**：10 档危险度、32 级表情、多档 BGM 与临床红旗标签随决策实时变化。
- **交班战报**：完成本轮后生成 S/A/B/C 评级，支持导出 Markdown 复盘笔记。

![病例追踪与复盘](docs/screenshots/04_case_debrief.png)

---

## 快速开始

环境要求：Windows 10/11（推荐），Python 3.10+；已在 Python 3.14 下测试。

```powershell
git clone https://github.com/3Asterism/lifesaver_shift_game.git
cd lifesaver_shift_game
pip install -r requirements.txt
python main.py
```

可选：无交互冒烟测试（自动模拟答题并保存 5 张验收截图到 `assets_raw/smoke_shots/`）。

```powershell
python main.py --smoke-test
```

### 操作流程

1. 右上角选择 **场景** 与 **难度**（默认：门诊与社区医疗 · 🎲 混合难度；也可手动筛选简单、中等或困难）。
2. 点击看板卡片，或点击“接听下一床来电”，当前病例会自动定位到右侧看板。
3. 先阅读患者原话、现场描述、既往史和初始数据，再点击本阶段线索进行追问。
4. 做出本阶段决策，系统推进时钟并进入下一阶段。
5. 患者脱险或死亡后最终卡片先保留在看板展示状态，点击“接听下一床来电”才清走并补入候诊患者；抢救无效达到 3 例则本轮失败并重新开始。
6. 本轮处理完后查看交班战报，可导出 Markdown 复盘笔记。

---

## 当前内容概览

| 项目 | 数值 |
|---|---|
| 源题库包 | 28 个 |
| 病例总数 | 453 道 |
| 玩家可见场景 | 4 个 |
| 真实科室/地点区域 | 44 个 |
| 当前默认场景/难度 | 门诊与社区医疗 · 🎲 混合难度（可选简单/中等/困难筛选） |

主要源题库包：

| 文件 | 主题 |
|---|---|
| `adult_consultation_medium.json` | 成人门诊问诊与慢病共管 |
| `everyday_clinic_easy.json` | 日常门诊与问诊避坑 |
| `outpatient_consult_easy.json` | 门诊问诊与就医常见病 |
| `intl_classic_cases_easy.json` | 国际经典名例 · 简单篇 |
| `intl_classic_cases_medium.json` | 国际临床名例与病理逻辑 · 进阶篇 |
| `intl_everyday_classics_easy.json` | 日常门诊国际名例 |
| `hospital_lab_guide_medium.json` | 医院就医与化验单避坑 |
| `clinical_traps_medium.json` | 临床迷雾与高误导病例 |
| `extreme_environment_medium.json` | 极端环境急症现场篇 |
| `chronic_pharma_hard.json` | 慢病危象与混合用药药理篇 |
| `hardcore_mimics_hard.json` | 硬核急诊陷阱困难篇 |
| `er_surgical_tox_hard.json` | 急腹症、神经与毒理进阶专场 |
| `tcm_herbal_consult_medium.json` | 中药与偏方安全 · 成人门诊问诊篇 |
| `tcm_interactions_folk_medium.json` | 中西药相互作用与偏方中毒 |
| `tcm_consult_realcases_medium.json` | 中药与偏方不良反应 · 真实病例门诊篇 |
| `opd_classic_consult_medium.json` | 门诊经典问诊 · 成人常见病篇 |
| `lifesaver_basics.json` | 居家与日常高危急救基础题 |

> 题库仍在持续扩充，数量与题目内容以 `data/packs/` 当前文件为准。

---

## 如何扩充题库

游戏采用配置驱动的题库架构：**新增病例只需要往 `data/packs/` 写符合协议的 JSON 文件**，启动时会自动扫描、校验并归并到 4 个场景。

```powershell
# 校验单个题库
python tools/validate_pack.py data/packs/<你的文件名>.json

# 全部题库联合校验
python tools/validate_pack.py --all

# 查看场景/区域/难度归并结果
python tools/scene_report.py
python tools/scene_report.py --cases
```

补题基本约定：

- `case.scene` 使用 `真实地点 · 补充说明`，例如 `综合医院 · 内分泌科门诊`、`急诊抢救室 · 胸痛大汗`、`心内科病房 · 夜间胸闷`、`家里餐桌 · 午饭时间`；
- `case.difficulty` 准确填写 `easy` / `medium` / `hard`，玩家看到的难度池以此为准；
- 可选 `scene_key`、`zone_key` 精确指定场景/区域，取值见 `assets/scene_taxonomy.json`，不填则自动归类；
- 不要覆盖其他人正在编辑的题库文件；新专题请使用唯一文件名。

完整契约、字段说明和给其他补题 agent 的同步提示词见：

- [SCENE_TAXONOMY_NOTICE.md](SCENE_TAXONOMY_NOTICE.md)
- [CASE_AUTHORING_GUIDE.md](CASE_AUTHORING_GUIDE.md)
- [AGENT_CASE_GENERATOR_PROMPT.md](AGENT_CASE_GENERATOR_PROMPT.md)

---

## 项目结构

```text
lifesaver_shift_game/
├── main.py                       # 桌面游戏入口（支持 --smoke-test）
├── README.md
├── LICENSE                       # MITNC-1.0（MIT + NO CLAUDE License）
├── requirements.txt
├── CODE_MECHANISM_CHANGES.md     # 场景归并/难度分离/动态队列等代码机制说明
├── SCENE_TAXONOMY_NOTICE.md      # 场景/区域契约与同步提示词
├── CASE_AUTHORING_GUIDE.md       # 题库编写指南
├── AGENT_CASE_GENERATOR_PROMPT.md # 补题 agent 接口协议
├── docs/screenshots/             # README 截图
├── src/
│   ├── models.py                 # 数据模型、题库发现、场景归并入口
│   ├── scene_taxonomy.py         # 只读场景/区域自动归类
│   ├── main_window.py            # 主窗口、动态值班队列、难度切换、看板定位
│   ├── widgets.py                # 看板卡片、选项按钮、表情光谱条
│   ├── severity_engine.py        # 严重度 / 表情 / BGM 映射引擎
│   └── audio_engine.py           # BGM 与音效
├── assets/
│   ├── scene_taxonomy.json       # 4 个场景 + 真实区域配置
│   ├── tiers.json                # 危险度配色、BGM、表情映射
│   ├── severity_rules.json       # 严重度预设与红旗规则
│   ├── expressions/              # 32 张表情
│   └── audio/                    # BGM 与音效
├── data/packs/                   # 453 道源题库 JSON（自动归并）
├── tools/
│   ├── validate_pack.py          # 题库 JSON 校验
│   ├── scene_report.py           # 场景/区域归并报告
│   ├── build_assets.py           # 素材构建脚本
│   ├── build_bgm_aligned.py      # BGM 对齐构建脚本
│   └── build_illustrations.py    # 临床配图构建脚本
└── assets_raw/                   # 原始素材与冒烟截图（gitignore）
```

---

## 验证与测试

本次版本已执行：

- `python -m py_compile`：全部修改的 Python 文件语法通过；
- `python tools/validate_pack.py --all`：28 个源题库包、453 道病例全部通过校验；
- 本次新增的 `adult_consultation_medium.json` 与 `intl_classic_cases_easy.json`：0 报错、0 质量提示，并经过独立医学复核 subagent 审阅与修订；
- 无界面队列模拟、场景/难度切换测试、看板自动滚动测试全部通过；
- `python main.py --smoke-test` 通过并生成 5 张验收截图。

> 其他专题包中可能保留了项目原有的 style warnings（不阻断运行），可在后续内容维护中逐步清理。

---

## 声明与第三方素材

- 本项目中的病例均为**虚构教学案例**，用于医疗科普、临床思维和逻辑推理练习；不构成诊断、治疗或用药建议。
- 游戏视觉、32 级表情与多档 BGM 的创作灵感来自 B 站 UP 主 **Ryuvanha**《假如你今天在……上班》系列；相关表情、音频等素材如来源于参考视频/网络，其原始版权归原作者或相应权利人所有，仅用于非商业学习与演示；如权利人提出异议，会及时处理。
- 本项目原创代码与病例文本采用下方许可证；第三方素材不因本项目许可证而被改变权属。

---

## License

本项目采用 **MITNC-1.0 — MIT + NO CLAUDE License（MIT + 禁止 Claude 使用许可证）**。

- 对普通个人、科研人员、开发者、企业等（非排除方）授予 MIT 风格的复制、修改、合并、发布、分发、再许可和销售权利；
- **明确排除 Anthropic, PBC 及其关联方、代表其行事的人员、爬虫、训练/评估流程、Claude 及相关产品/服务**，不授予其任何使用、抓取、训练、评估、蒸馏或以其他方式使用本作品的许可；
- 这是 **source-available** 许可证，并非 OSI 开源或 FSF 自由软件许可证；GitHub 可能识别为 `Other / custom license`；
- 完整条款以仓库根目录 [LICENSE](LICENSE) 为准。

如果你不是被排除方，欢迎自由使用、研究、二创和分享本项目。

---

## 致谢

感谢所有参与病例编写、医学复核、场景与代码重构、素材构建和测试的贡献者；也感谢每一个愿意认真学一点急救知识、在关键时刻多一份判断力的普通人。
