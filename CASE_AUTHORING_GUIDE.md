# 题库扩充与系统接口对接指南（CASE_AUTHORING_GUIDE）

> **致协作者与其他 AI Agent**：
> 本游戏采用**完全解耦的配置驱动架构**。扩充新题目、新专题包（如“野外求生篇”“儿科急症篇”“毒理学迷雾篇”）**不需要修改任何 Python 代码**，只需在 `data/packs/` 目录下新增符合本文档协议的 `.json` 文件，并通过校验脚本验证即可热插拔接入游戏！
>
> **2026-12 结局口径**：全部阶段都选 `best` 才是“完美医疗/已化解”。任一阶段 `suboptimal` 存活会保留真实累计危险度并显示“次优脱险”；`grade="fatal"` 必须真正触发死亡（`target_severity_key="fatal"` 或选择后分数 ≤ -100）；第 2 阶段康复后宣教题不要用 `fatal`，普通错误用 `suboptimal` + `target_severity_key="critical"`。不可逆损害才用 `outcome="poor_prognosis"`，并必须配 `prognosis_summary`。新题请运行 `tools/audit_outcome_logic.py` 复核。

---

## 一、零代码热插拔接入流程

1. **生成标准模板**（可选）：
   ```powershell
   python tools/validate_pack.py --template data/packs/my_new_pack.json --difficulty medium
   ```
2. **编写题库 JSON**：严格遵循下文 Schema 与严重度接口规范，放入 `data/packs/*.json`。
3. **运行自动校验**：
   ```powershell
   python tools/validate_pack.py data/packs/my_new_pack.json
   # 或一次性校验全部题库：
   python tools/validate_pack.py --all
   ```
4. **启动游戏自动加载**：运行 `python main.py`，主程序会自动扫描 `data/packs/*.json`，按 `easy → medium → hard` 排序并出现在右上角题库下拉框中。

---

## 二、严重度引擎解耦接口（`SeverityEngine` 协议）

游戏核心通过 `src/severity_engine.py` + `assets/tiers.json` + `assets/severity_rules.json` 实现**病例逻辑与 UI 颜色、32 级表情、10 档 BGM 的彻底解耦**。

作为题库作者，你**不需要**手写颜色代码或音频文件路径，只需通过以下 **3 种解耦接口**（可单独使用，也可组合使用）描述病例状态，引擎会自动完成全套音画联动：

### 接口 1：语义严重度标签（`initial_severity_key` / `target_severity_key`，强烈推荐）

下表已根据原作者 **Ryuvanha** 多期视频的真实“分值 → 表情 → BGM”精准标定：

| 档位 | `severity_key`（接口键名） | 预设分值 | 分值区间 | 界面等级文案 | 对应 32 级表情 | BGM 氛围 |
|---|---|---|---|---|---|---|
| 1 | `benign` | `-5` | `0` ~ `-10` | 平稳可控 | `#01`–`#08`（蓝/绿笑脸） | 轻快木琴 |
| 2 | `low_risk` | `-15` | `-11` ~ `-20` | 较低难度 | `#09`–`#10`（黄/橙严肃） | 明朗钢琴律动 |
| 3 | `moderate` | `-26` | `-21` ~ `-32` | 中等难度 | `#11`–`#14`（粉怒/蓝恶魔） | 悬疑钢琴与弦乐 |
| 4 | `misleading_red_flag` | `-38` | `-33` ~ `-45` | 中高难度 | `#15`–`#17`（紫/红恶魔） | 诡异变调钢琴 |
| 5 | `high_risk` | `-52` | `-46` ~ `-58` | 高难度 | `#18`–`#21`（烈焰红恶魔） | 紧张 Phonk 重低音 |
| 6 | `very_high` | `-66` | `-59` ~ `-74` | 很高难度 | `#22`–`#24`（蓝焰极魔/诡笑） | 急促小提琴与钢琴 |
| 7 | `critical` | `-80` | `-75` ~ `-85` | 极高难度 | `#25`–`#27`（黑底血眼/呲牙） | 诡异八音盒 / 警报 |
| 8 | `near_death` | `-90` | `-86` ~ `-95` | 濒危急症 | `#28`–`#29`（深渊圆眼/白眼） | 高频压迫警报 |
| 9 | `moribund` | `-97` | `-96` ~ `-99` | 最高难度 · 鬼门关 | `#30`–`#31`（虚空/Trollge） | 深渊低频轰鸣 |
| 10 | `fatal` | `-100` | `-100` | 最高难度 · 致命结局 | `#32`（纯白遗照卡+黑白脸） | 沉重悲怆缓慢钢琴 |

> **使用方式**：
> - 病例开局可写 `"initial_severity_key": "misleading_red_flag"`（可替代 `initial_score`）。
> - 当玩家选了绝对致命误区导致当场抢救无效时，在该选项上写 `"target_severity_key": "fatal"`，即可瞬间触发 `-100` 纯白遗照卡 + `#32` 恐怖遗照表情 + 悲怆钢琴！

### 接口 2：临床红旗体征触发器（`red_flags`）

当某条海龟汤线索或错误决策触发了致命临床体征时，只需声明 `red_flags: [...]`，引擎会自动在左侧界面亮出 **🚩 红色预警胶囊**，并强制将危险度压至对应的安全地板之下（配置位于 `assets/severity_rules.json`，可自由扩充）：

| `red_flags` 键名 | 界面显示文案 | 自动触发的严重度上限（不会比这更轻） |
|---|---|---|
| `airway_compromise` | 气道濒临梗阻/会厌水肿 | `<= -78`（直接进入极高难度黑底） |
| `shock` | 循环休克/低灌注 | `<= -82` |
| `altered_consciousness` | 急性意识障碍/脑疝预警 | `<= -80` |
| `aortic_catastrophe` | 主动脉夹层/大血管破裂预警 | `<= -85` |
| `malignant_arrhythmia` | 恶性心律失常/暴发性心肌炎 | `<= -84` |
| `toxic_organ_failure` | 急性毒物脏器衰竭（肝/肾/神经） | `<= -76` |
| `cardiac_arrest` | 呼吸心跳骤停 | `<= -92`（直接进入濒危急症） |
| `irreversible_death` | 抢救无效/不可逆死亡 | `= -100`（纯白遗照卡） |

### 接口 3：数值微调、独立终局（`poor_prognosis`）与单点演出覆写（可选）

- **数值微调**：`score_delta`（整数，如线索揭晓 `-24`，正确救命决策 `+28`，致命错误 `-20`）。
- **独立终局「预后不良」（`outcome: "poor_prognosis"` + `prognosis_summary`）**：
  - 对齐原作者视频中“未当场死亡，但遗留不可逆器官衰竭/终身残疾”的转归演出（如肾功能不可逆衰竭需终身透析、视网膜脱离黄斑失明、睾丸扭转坏死切除、马尾综合征截瘫、早期肿瘤延误错失根治窗等）。
  - 在对应错误 `choice` 中增加 `"outcome": "poor_prognosis"` 和 `"prognosis_summary": "<15–38字冷静客观的不可逆临床转归说明>"`；配置定义在 `assets/tiers.json` 的 `outcomes.poor_prognosis` 中，与 1–32 线性光谱完全解耦。
  - 触发后会即刻终止本病例，右侧卡片切换为深灰紫底 + 专属紫色忧伤表情 + 分值 `?` + `预后不良` 徽章并保留在看板警示，播放专属大提琴 BGM（`bgm_poor_prognosis.ogg`），左侧展示独立「预后不良」终局复盘卡，**不计入临床死亡上限**。
  - **互斥与医学红线**：严禁用于 `grade: "best"` 或 `target_severity_key: "fatal"`（校验器会直接报错）；普通轻症、自限性疾病或短期可逆的次优失误严禁硬加（宁缺毋滥）。
- **单点覆写**（可选，一般无需填写）：`expression_override`（`1`–`32`）与 `bgm_override`（如 `"audio/bgm/bgm_tier9_abyss.ogg"`），用于特殊戏剧张力演出。

---

## 三、三档难度分级与“海龟汤误导病例”设计规范

| 难度 (`difficulty`) | 目标受众 | 设计核心标准 |
|---|---|---|
| `easy`（简单） | 零医学基础大众 | 高频日常救命场景，直接破除民间致命偏方（如海姆立克、烫伤冲水、溺水不控水）。 |
| `medium`（中等） | 大学生及以上 | **必须带有“锚定偏见”伪装**！汤面看似小毛病（普通感冒、上火咽痛、撞头没事、吃感冒药微恶心、久坐腿酸、宿醉），需通过 1–2 条关键线索的反差识破真凶（如暴发性心肌炎、急性会厌炎、硬膜外血肿中间清醒期、对乙酰氨基酚肝衰竭、DVT+肺栓塞、甲醇中毒）。 |
| `hard`（困难） | 强逻辑玩家 / 医学生 / 硬核科普受众 | **高阶临床重叠与反向治疗陷阱**！例如“看起来像甲病，按甲病标准治疗反而会瞬间杀掉乙病”（如 A 型主动脉夹层伪装成下壁 STEMI、DKA 低钾盲推胰岛素致室颤、肉毒中毒误用氨基糖苷加重麻痹、颈部推拿椎动脉夹层误当耳石症），必须引用真实医学论文或权威指南！ |

### 海龟汤出题四步法（防“一眼看穿” + 逐阶段演进）
1. **伪装汤面（`opening_quote` + `soup_surface`）**：严禁在标题或汤面直接写出真实病名！用患者自己的错误归因带偏玩家（如“吃坏肚子胃疼”“熬夜颈椎病”“大姨妈刚来一点”）。
2. **逐阶段反差红旗线索（`clues` / `stages[].clues`）**：游戏采用**“单步追问 → 立刻抉择 → 病情演进（时钟推进 + 看板变色）→ 解锁下一阶段深层排查”**机制，杜绝开局一口气点光所有底牌！
   - 你既可以在 `stages[i].clues` 中直接绑定该阶段专属线索，也可以统一写在 `case.clues` 中（引擎会自动把 `case.clues` 按阶段切分，例如 2 条线索 2 个阶段 → 第 1 阶段只能查第 1 条，做完抉择后才解锁第 2 条！）。
   - 每个阶段可选配置 `time_advance_min`（默认 8 分钟），抉择后顶部模拟时钟自动推进。
3. **高诱惑力陷阱选项（`stages[].choices`）**：每个阶段 2–3 个选项，必须包含 1 个 `best`（唯一正确）和至少 1 个看起来很顺理成章、甚至平时有效但在此场景下致命的 `fatal` 选项。
4. **权威文献复盘（`debrief`）**：写明真实诊断、一句话保命口诀、避坑红线、120 黄金沟通话术，以及**真实医学论文或权威临床指南出处**（`guideline_ref`）。

> **随机抽题轮换说明**：当一个题库包包含超过 8 道题（建议每个专题包写 **12 道以上不同场景**）时，游戏每次开始或点击 `🎲 随机换班` 会自动按分区均衡随机抽取 8 场并打乱来电顺序，大幅提升重玩新鲜感。

---

## 四、完整 JSON Schema 字段速查

```jsonc
{
  "pack_id": "unique_pack_id",           // 必填，英文唯一 ID
  "title": "题库显示标题",                // 必填
  "subtitle": "一句话副标题",             // 必填
  "difficulty": "medium",                // 必填："easy" | "medium" | "hard"
  "shift_label": "17:00 — 次日 08:00",   // 必填，右上角值班时间段
  "zones": [                             // 必填，右侧看板分区（建议 2 个分区）
    { "id": "zone_1", "name": "分区名称 1" },
    { "id": "zone_2", "name": "分区名称 2" }
  ],
  "cases": [
    {
      "id": "unique_case_id",            // 必填，全包唯一
      "slot_label": "M01",               // 必填，卡片左上角编号
      "zone": "zone_1",                  // 必填，必须匹配 zones[].id
      "difficulty": "medium",            // 可选，默认继承 pack.difficulty
      "time_str": "22:40",               // 必填，触发时的模拟时钟
      "scene": "大学宿舍 · 感冒第3天",     // 必填
      "person": "21岁 · 大三男生",         // 必填
      "opening_quote": "“患者原话”",       // 必填，汤面第一句
      "soup_surface": "现场表象描写",      // 必填，不含剧透病名
      "initial_severity_key": "moderate",// initial_severity_key 或 initial_score 二选一
      "initial_score": -25,              // 可选：与 initial_severity_key 二选一
      "illustration": "illustrations/xxx.jpg", // 可选：仅开局题面展示；图片需来源/许可见 docs/CLINICAL_ILLUSTRATIONS.md
      "initial_title": "表面症状标题",     // 必填，初始看板标题（勿剧透）
      "initial_summary": "简短副标",       // 必填，初始看板副标（8-12字）
      "clues": [                         // 必填，至少 2 条
        {
          "label": "追问/检查按钮文案",
          "detail": "揭晓的红旗体征细节",
          "score_delta": -24,
          "red_flags": ["shock"]         // 可选，触发红旗预警与严重度地板
        }
      ],
      "stages": [                        // 必填，建议 2 个递进决策阶段
        {
          "illustration": "illustrations/xxx_stage2.jpg", // 可选：第 2 阶段病情演进卡展示（仅在 stages[1]）
          "prompt": "本阶段生死抉择问题",
          "choices": [
            {
              "text": "选项完整文案",
              "grade": "best",           // "best" | "suboptimal" | "fatal"
              "score_delta": 28,
              "target_severity_key": null,// 可选，如致命错误直接写 "fatal"
              "outcome": null,           // 可选，非即刻致死但导致不可逆器官损害/残疾时写 "poor_prognosis"（与 best / fatal 互斥）
              "prognosis_summary": "",   // 可选，配合 outcome="poor_prognosis" 填写 15–38 字客观不可逆转归说明
              "feedback": "即时医学点评",
              "new_status": "看板角标",
              "new_summary": "看板新副标"
            }
          ]
        }
      ],
      "debrief": {
        "diagnosis": "真实急症名称",
        "tagline": "一句话保命口诀",
        "myth_buster": "最易害命的认知误区",
        "call_120_script": "120 黄金沟通话术",
        "guideline_ref": "真实医学论文或权威指南出处"
      }
    }
  ]
}
```

> **配图渲染位**：界面只读取 `case["illustration"]` 与 `case["stages"][1]["illustration"]`，并按宽 480px 等比缩放；`clue.illustration` 不会渲染。带诊断文字、箭头或圈注的图，或只在追问/第 2 阶段才出现的影像或体征，必须放在 `stages[1]`，以免开局泄题。详见 `docs/CLINICAL_ILLUSTRATIONS.md`。

---

## 四之补充、医学 Wiki 词典接入规范（`assets/medical_glossary.json`）

- 游戏已接入全局数据驱动的医学词典悬浮卡（`src/glossary.py` + `assets/medical_glossary.json` + `WikiTextLabel`/`WikiPopover`）：题面、线索、**决策选项内**、反馈及复盘中命中的药物、检查指标、疗法操作与医学名词会自动加下划线并着色；点击弹出可关闭释义卡，且**在选项内点击词条不会误触发选答**。
- **扩题同步义务**：新增病例中凡出现**玩家（非医学生）可能看不懂且尚未收录在 `assets/medical_glossary.json` 的药物、疗法/手术、化验/影像缩写或专有名词**，作者/Agent 必须将其按标准结构（`id`/`term`/`aliases`/`category`/`summary`/`mechanism`/`caution`）追加到 `assets/medical_glossary.json` 末尾（`category` 仅限 `"药物"`、`"检查/指标"`、`"处置/手术"`、`"医学名词"`），只写通用科普释义、严禁剧透单题答案，亦不得删除已有词条。

---

## 五、可直接复制给其他 AI Agent 的扩题 Prompt 模板

```text
请先阅读项目根目录下的 AGENT_CASE_GENERATOR_PROMPT.md、CASE_AUTHORING_GUIDE.md、assets/severity_rules.json 与 assets/medical_glossary.json，
然后为本游戏创作一个新的【easy / medium / hard】难度医疗急救海龟汤题库 JSON，保存到 data/packs/<你的文件名>.json。

要求：
1. 包含 15–20 道面向大学生及以上受众的成人典型病例（严禁在汤面、初始标题、背景和第 1 阶段提问提前剧透真实诊断）。
2. 每道题必须基于真实急诊/临床医学论文或权威指南（如 NEJM、Lancet、AHA、ESC、BMJ），所有 PMID 须经 PubMed E-utilities 实查核验 0 错配。
3. 严格通过 initial_severity_key、score_delta、red_flags、target_severity_key、outcome 接口对接 SeverityEngine，不要修改 Python 源码或其他已有题库 JSON。
4. 同步核查新题中涉及的所有药物、疗法/手术、检查缩写与专业医学名词（尤其出现在选项中的词）：凡 assets/medical_glossary.json 尚未收录的，必须按规范追加对应词条（只追加不删旧词，释义保持通用防透题）。
5. 写完后运行 `python tools/validate_pack.py data/packs/<你的文件名>.json`、`python tools/validate_pack.py --all`、`python tools/audit_outcome_logic.py` 及 Wiki 覆盖检查，确保 0 错误、0 质量提示通过。
```
