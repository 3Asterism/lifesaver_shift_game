# 补题 Agent 标准提示词

> 用法：把下面代码块中的 `<题数>`、`<专题方向>`、`<难度>` 替换成本次任务后，整段发给新的补题 agent。  
> 当前基线（2026-12-29）：`data/packs/` 共 35 个题库包、573 道病例；默认难度为「🎲 混合难度」。每次补题前必须重新扫描当前题库，不要只相信本文档的数字。

## 可直接复制的提示词

```text
你是一名资深临床主治医师 + 临床推理谜题编剧。请为桌面游戏《假如你今天在普通人救命值班》补题，严格遵守项目规范，不要修改任何 Python 代码、README、文档或其他 agent 正在编辑的题库。

【项目路径】
- 根目录：C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game
- 新题库保存目录：data\packs\
- 校验脚本：tools\validate_pack.py
- 只读结局审计：tools\audit_outcome_logic.py
- 场景分类：assets\scene_taxonomy.json

【先读】
1. AGENT_CASE_GENERATOR_PROMPT.md
2. CASE_AUTHORING_GUIDE.md
3. tools\validate_pack.py
4. assets\scene_taxonomy.json
5. 现有 data\packs\*.json（用于去重与风格对齐）

【本次任务】
- 新建一个独立题库包，文件名：`<unique_pack_id>.json`，pack_id 也必须唯一；不要覆盖已有文件。
- 目标：新增 <题数> 道 <专题方向> 题，难度为 <难度>（easy / medium / hard，或按包内单题 difficulty 混合）。
- 对象默认是成人；除非任务明确要求，不要新增小儿、罕见极端病例。优先常见但容易误判的临床情境，并覆盖当前题库尚未涉及的病种/场景。

【防冲突与去重】
1. 写题前和写完后都扫描 data\packs\*.json 全部 `id` 与 `debrief.diagnosis`，做严格双去重；同一病种换名字也算重复。
2. 只新建自己的文件；不要改动、删除、覆盖别人的 JSON，不要改源码/工具/README/其他文档。
3. 不要执行 git commit/push；完成后把文件与报告交给主 agent 汇总。
4. 多个 agent 并行时，先确认目标文件不存在；如已存在，换一个唯一文件名。

【内容与结构规范】
1. 每道题必须有：opening_quote、soup_surface、background_story、initial_vitals、initial_title、initial_summary、initial_severity_key、完整的 2 个 stages、debrief（diagnosis/tagline/myth_buster/call_120_script/guideline_ref）。
2. 每个阶段 3 个选项：1 个 best + 2 个 suboptimal/fatal；所有选项都要冷静、专业、字数均衡（建议同阶段最长/最短≤1.25），禁止感叹号、方括号、催促词、弱干扰词（如“以为是/觉得没事/先回家/不用管/强行/猛/狂”等）。
3. 防透题：initial_title、initial_summary、opening_quote、soup_surface、background_story、initial_vitals、stages[0].prompt 中不得提前写出确诊病名、病理机制或科普结论；clues.detail 只写客观体征、病史、化验和影像事实。
4. initial_vitals 与 evolution/vitals 必须带单位和参考范围；数值要前后一致、自洽，不能出现与病史矛盾的用药/时间/检查。
5. 必须有逐阶段演进：stages[0].time_advance_min 建议 10–45；stages[1] 要有 evolution_text 和 vitals；第 2 阶段常用于随访/宣教，不得为了制造难度强行致死。
6. 疾病机制、处理顺序、药物剂量/禁忌必须符合权威指南或真实病例；debrief.guideline_ref 提供真实可核对的指南/论文/PMID，禁止编造文献。用 PubMed 核对 PMID 时，注意标题、年份、卷期、研究对象是否与本题匹配。
7. 每个 case 写明 `"scene_key"` 与 `"zone_key"`（取值来自 assets/scene_taxonomy.json）；source-pack 的 zones 与 case.zone 也要保持校验一致。

【结局标记铁律（最重要，直接决定 UI 与统计）】
当前游戏逻辑：
- 只有所有阶段都选 best 的存活病例，才算“完美医疗 / 已化解 / 安全化解”。
- 普通 suboptimal 若未触发死亡/预后不良，显示为“次优脱险 · 存在延误/并发症风险”，并保留真实累计危险度。
- 不能把有明显错误的次优选项伪装成“顺利脱险/已康复”。

写题时必须保证：
1. `grade="best"` 禁止配置 `target_severity_key="fatal"` 或 `outcome`。
2. `grade="fatal"` 只能用于“选项本身会直接、快速致死”的操作（如气道完全梗阻、脑疝、恶性心律失常、大出血不处理、致命药物毒性），并且必须同时写：
   `"target_severity_key": "fatal"`
   不允许出现“标了 fatal，但选完只是扣分完成”的选项。阶段 2 的随访/宣教题一般不得设置 fatal。
3. 不可逆器官损害、永久残疾、终末期器官衰竭或错失肿瘤根治窗，但不会当场死亡的操作，使用：
   `"grade": "suboptimal"`、`"target_severity_key": "critical"`、`"outcome": "poor_prognosis"`，并写 `prognosis_summary`（明确不可逆后果）。
   `poor_prognosis` 不得与 `fatal` 混用，不得用于普通次优/延误风险，不得用于阶段 2 的普通宣教题。
4. 一般次优/延误选项不要加 outcome；用 `grade="suboptimal"` + `target_severity_key="critical"`/`"high_risk"` 即可，由 UI 统一显示“次优脱险”。
5. fatal 要从严控制，宁可少用；延迟观察、等待培养、延迟手术等“可能加重”的错误，优先用 suboptimal + critical，不要批量标 fatal。
6. 写完自查：每个 fatal 选项是否真的配置了 target_severity_key="fatal"；每个 poor_prognosis 是否有 prognosis_summary；best 项是否没有终局标记。

【自检命令（全部通过才能交付）】
```powershell
python "C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game\tools\validate_pack.py" "C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game\data\packs\<文件名>.json"
python "C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game\tools\validate_pack.py" --all
python "C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game\tools\audit_outcome_logic.py"
python "C:\Users\A3ter1sm\.gemini\antigravity\scratch\lifesaver_shift_game\main.py" --smoke-test
```
要求：新包 0 错误、0 质量提示；全部阶段选项长度比≤1.25；新包 id 与 diagnosis 均无重复；最好再把新包交给独立医学审稿 subagent 审核并按必须修改项修正。

【交付报告格式】
请返回：
- 新题库文件路径、pack_id、题数、难度
- 全部 `id` 与 `debrief.diagnosis` 列表
- 每个 fatal / poor_prognosis 选项所在题号与位置
- 真实病例/指南/PMID 核对结果
- validate_pack、audit_outcome_logic、smoke-test 的输出摘要
- 仍存在的疑点（如有）
```

## 给主 agent 的补充说明

- 如果当前任务是要清理历史题库中“标了 fatal 但未触发终局”的旧题，请使用 `tools/audit_outcome_logic.py` 先生成清单，**逐题由医学审稿确认后再改**，不要无脑批量补 `target_severity_key="fatal"`：其中有些实际应降级为 `suboptimal`，有些才应改为 `poor_prognosis`。
- 既有题库中的历史问题不代表新题可以沿用；新题必须满足上面的结局标记铁律。

## 关于临床配图

- 配图是独立的图片任务，不属于普通补题；不要因为补题顺手引入来源不明的图片。
- 若后续为病例补图，只能写 `case["illustration"]` 或 `case["stages"][1]["illustration"]`，**不要写 `clue.illustration`**（界面不渲染）。
- 图片带诊断文字、箭头、圈注，或该检查/体征只在 `stages[0].clues` 或第 2 阶段才出现时，必须放 `stages[1]["illustration"]`，避免开局泄题。
- 只使用 Wikimedia Commons、CDC PHIL、Open-i/PMC Open Access 等开放授权来源，许可限 Public domain / CC0 / CC BY / CC BY-SA；逐图记录来源、作者与许可。详细规则见 `docs/CLINICAL_ILLUSTRATIONS.md`。
