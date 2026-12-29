# 代码机制改动说明（场景合并、动态值班队列与兼容契约）

> 生成日期：2026-12-29  
> 适用范围：`lifesaver_shift_game` 项目当前工作区  
> 说明：截至本文档生成时，`data/packs/` 共有 15 个源题库包、279 道病例（含其他 agent 新增/合并的题目）。源题库仍会继续增加，以下机制对新增题库自动生效。

---

## 一、改动目标

1. **合并玩家可见的“场景”**：页面下拉框不再显示 15 个专题题库，而是统一为 4 个真实医疗场景。
2. **区域贴合真实地点**：每个场景内按真实科室/地点划分“区域”（如“心内科 / 高血压门诊”“急诊抢救室”“心内科病房”“居家 / 宿舍”），不再用“校园与宿舍现场”“临床迷雾值班”这类题材式分区。
3. **简单 / 中等 / 困难 / 混合难度**：场景下拉框旁保留独立难度下拉框，默认进入「🎲 混合难度」；每个场景按 `case.difficulty` 过滤后再进入候诊池，也可以主动筛选简单/中等/困难。
4. **看板自动定位**：每次激活新病例时，右侧看板自动滚动到当前病例所在的门诊/区域，不需要玩家手动翻找。
5. **一个场景可容纳全部病例，但 UI 不拥挤**：通过候诊池 + 8 个看板卡位的动态队列实现。
6. **终局卡片保留 / 下一床清卡 / 死亡名额机制**：
   - 患者脱险、预后不良或抢救无效后，最终卡片先保留在看板展示最终状态与表情；
   - 只有点击“接听下一床来电”时才清走当前已结算卡片并从候诊池补位；
   - 抢救无效累计达到上限（默认 3 例）→ 本轮失败 → 弹窗 → 重新开始本轮值班。
5. **契约向后兼容**：不修改其他 agent 正在编辑的 `data/packs/*.json`；新增可选字段，旧题库无需迁移。

---

## 二、新增文件

### 1. `assets/scene_taxonomy.json`

统一的场景/区域配置。包含 4 个场景：

| 场景 id | 场景名称（下拉框标题） | 区域示例 |
|---|---|---|
| `outpatient` | 门诊与社区医疗 · 问诊篇 | 全科/社区门诊、普通内科、心内科/高血压、内分泌/糖尿病、营养/减重、呼吸、消化/肝病、神经、睡眠/心理、肾内、血液、风湿免疫、外科/骨科、妇科/产科、乳腺外科、儿科、皮肤性病、眼科、耳鼻喉、口腔、感染/发热、体检与报告解读中心、检验/影像/内镜中心、预防接种/用药咨询门诊 |
| `emergency` | 急诊与抢救 · 急症篇 | 急诊分诊/预检、院前急救/120途中、中毒抢救室、急诊抢救室、胸痛中心/心内科急诊、卒中中心/神经急诊、急诊眼科/耳鼻喉、急诊妇产/儿科、急诊留观室、急诊外科/创伤诊室、急诊内科诊室 |
| `inpatient` | 住院病房与手术室 · 住院篇 | 心内科病房、内科综合病房、神经/外科病房、肿瘤/血液病房、产科/妇科病房、儿科病房、重症监护室（ICU）、手术室/麻醉恢复室、透析/日间病房 |
| `field` | 院外与特殊环境 · 现场篇 | 居家/宿舍、校园/职场/公共场所、户外/运动现场、交通/旅行途中、高原/严寒/水域等特殊环境 |

每个场景配置还包含 `subtitle`、`shift_label`、`order`。场景顺序为：门诊 → 急诊 → 住院 → 院外。

### 2. `src/scene_taxonomy.py`

负责“源题库病例 → 展示场景/区域”的只读归类，核心函数：

- `load_taxonomy()`：读取并缓存 `assets/scene_taxonomy.json`。
- `classify_case(case)`：返回 `(scene_id, zone_id)`。
  - 优先使用可选字段 `case.scene_key` + `case.zone_key`；
  - 否则从 `case.scene` 中提取**真实地点部分**：
    - `综合医院 · 妇科内分泌门诊` → 取 `妇科内分泌门诊`
    - `家里餐桌 · 午饭时间` → 取 `家里餐桌`
    - `综合医院 · 急诊内科 · 留观区` → 取 `急诊内科 · 留观区`
  - 判断场景优先级：强住院地点词（病房/住院/ICU/手术室/麻醉/恢复室/产房/观察室/透析室/病区/住院部/术后）→ 急诊词（急诊/抢救/留观/分诊/胸痛中心/卒中中心/院前/救护车/120）→ 会诊 → 门诊词/科室词/医院词 → 院外现场。
  - 再按科室词和年龄/儿科词细分区域；急诊的中毒抢救室优先识别毒物/药物过量诊断（如有机磷、乌头、附子、草鱼胆、水杨酸、高铁血红蛋白等），但显式写明“急诊神经科/急诊心内科/急诊外科”等具体科室时不会被“中毒”二字泛化误分。
- `merge_packs_into_scenes(packs)`：在内存中把所有源题库病例归并成 4 个 `PackData`：
  - 保留原始病例内容，只替换 `zone` 为统一区域 id；
  - 场景内出现过的区域才加入 `zones`，按配置顺序展示；
  - 场景内同时出现多个难度时，展示用 `difficulty` 设为 `"mixed"`；
  - 若不同源题库出现相同 `slot_label`，自动追加 `-2`、`-3` 消除重复；
  - **不写回、不合并任何 `data/packs/*.json` 文件**。

### 3. `tools/scene_report.py`

查看归并结果：

```powershell
python tools/scene_report.py
python tools/scene_report.py --cases
```

输出场景数、病例总数、每个场景的区域数、各区域病例数；加 `--cases` 会列出每个病例被分到哪个场景/区域，方便补题后核对。

### 4. `SCENE_TAXONOMY_NOTICE.md`

给其他补题 agent 的同步说明与可直接转发的提示词，核心是：继续按原格式往 `data/packs/` 加题，不要新建/重命名场景包，不要改 taxonomy 配置；`case.scene` 写成真实地点；需要精确归属时用可选 `scene_key` / `zone_key`。

---

## 三、修改的现有文件

### 1. `src/models.py`

- `DIFFICULTY_META` 新增 `"mixed": ("🏥 综合场景", ...)`，用于合并后包含多难度的展示场景；病例自身仍保留 easy/medium/hard 徽章。
- `CaseData` 新增可选字段：
  ```python
  scene_key: Optional[str] = None
  zone_key: Optional[str] = None
  ```
  在 `load_pack()` 中从 JSON 的可选 `scene_key` / `zone_key` 读取。
- `discover_packs(packs_dir, aggregate_scenes: bool = True)`：
  - 原逻辑：扫描 `data/packs/*.json`，按难度排序返回原始专题包；
  - 新逻辑：默认调用 `scene_taxonomy.merge_packs_into_scenes(packs)`，返回 4 个统一场景包；
  - 归并异常时打印警告并回退到原始包列表；`aggregate_scenes=False` 可用于调试旧行为。
  - 原源题库文件格式、12+ 项必填字段完全兼容。

### 2. `src/main_window.py`

#### 2.1 下拉框与场景展示

- 场景下拉框只显示 4 个合并场景；旁边新增 `cmb_difficulty` 难度下拉框（简单 / 中等 / 困难 / 混合难度），并显示当前场景各难度题数。
- 「🎲 混合难度」（data 值 `all`）取当前场景 `easy + medium + hard` 全量病例混抽，题数等于该场景病例总数；原有三档仍按 `case.difficulty` 单档过滤，互不影响。
- `_difficulty_counts()`、`_sync_difficulty_combo()`、`_filtered_scene_pack()`、`_load_filtered_scene()`、`_on_difficulty_changed()`：按病例自身 `difficulty` 过滤出当前难度池，再送入动态队列。
- 默认难度为 `easy`（若场景无简单题才回退到 medium/hard）；切换场景时保留当前难度，若该场景没有这一难度则自动选择可用难度。
- 难度回退顺序为 `easy → medium → hard → all`；`DIFFICULTY_META` 同时新增 `"all": ("🎲 混合难度", ...)` 供班次栏与下拉框展示。
- 右上角班次栏显示：`难度 · 班次时间 · 当前难度共 N 道题 · 抢救无效上限 3 例`。
- 右侧看板容器改为 `QScrollArea`，可容纳动态变化的多区域卡片，不会因区域数增加而撑出窗口。
- 看板每次最多随机展示 `max_active_zones = 4` 个区域（`_sample_shift_cases` 先随机选区域，再在这些区域内均衡抽满初始 8 张卡），避免 129 道病例全部平铺。
- `_rebuild_board()` 现在维护 `zone_frames` 映射；`_activate_case()` 在渲染后通过 `QTimer.singleShot` 调用 `_scroll_board_to_case()`，使用 `QScrollArea.ensureWidgetVisible()` 自动滚到当前病例的区域和卡片。

#### 2.2 动态值班队列（核心机制）

新增状态/常量：

```python
self.board_capacity = 8      # 看板上在院/待诊卡位数量（死亡卡占位）
self.max_active_zones = 4    # 同时展示的最大区域数
self.death_limit = 3         # 抢救无效上限，达到后本轮失败并重开
self.pending_pool = []       # 尚未入院的候诊病例池（整个场景的其余病例）
self.completed_cases = []    # 已出院或已死亡病例（用于战报/统计）
self._completed_ids = set()
self._shift_failed = False
self.zone_frames = {}        # 区域 id -> 看板区域框，用于自动滚动定位
```

`_load_filtered_scene()` 先按当前场景 + 当前难度过滤出 `PackData`，再调用 `_load_pack()`。`_load_pack()` 的新流程：

1. 用 `_sample_shift_cases(pack, randomize)` 从当前场景随机抽 8 道作为初始在院病例；
2. 其余所有病例进入 `pending_pool`（每次值班会把整个场景的全部病例纳入候诊池，而不只抽 8 道）；
3. 清空 `completed_cases`、`case_states`、`case_cards`；
4. 为初始 8 例建立 `CaseRuntimeState`；
5. `_rebuild_board()` 按区域渲染卡片；
6. 激活第一位患者。

抽取/展示辅助函数：

- `_sample_shift_cases()`：仍保持“按区域均衡 + 随机顺序”，但使用 `board_capacity` 作为轮数上限；随机选最多 4 个区域，先每个选中区域至少 1 张，再轮流补满 8 张；选中区域不足 8 张时从其他区域补齐。
- `_make_case_state(case, randomize)`：统一创建病例运行状态（初始分、选项顺序打乱）。
- `_rebuild_board()`：根据 `self.active_cases` 动态重建区域框、卡片与 `case_cards` 映射，支持出院/补位后区域出现或消失。
- `_admit_next_case(preferred_zone)`：从候诊池补入下一位患者；优先补到刚刚空出卡位的同一区域，其次补到当前已有区域，最后才引入新区域；补入后创建运行状态并加入 `active_cases`。
- `_scroll_board_to_case(case_id)`：滚动到该病例所在区域框及卡片；`_activate_case()` 每次激活/切换病例时调用（延迟到布局完成后执行）。
- `_render_left_panel()` 的病情演进卡顶部新增统一说明：“以下病程按规范处置后的标准路径展示；若上一阶段选择不同，实际病情可能更重或出现其他转归。”用于避免把固定 `evolution_text` 误读为玩家上一步选择的必然结果。

#### 2.3 病例完成结算

`_on_choose()` 末尾新增统一结算逻辑：

- 病例第一次进入 `completed` 时：
  - 记入 `_completed_ids` 与 `completed_cases`。
  - **抢救无效（`st.deceased == True`）**：
    - 死亡卡保留在 `active_cases` / 看板上，占住一个卡位（不补位）；
    - 统计 `completed_cases` 中的死亡人数；达到 `death_limit` 时调用 `_trigger_shift_failure()`。
  - **脱险或未当场死亡完成**：
    - 患者最终卡片保留在看板，暂不移除、不补位；
    - 点击“接听下一床来电”后由 `_on_next_case_clicked()` 清走当前卡片并补入候诊患者；
    - 只有全阶段 `best` 才计为完美/安全化解；含 `suboptimal` 的存活病例计为“次优脱险”，保留真实累计危险度，不显示“已化解/救治成功”。
- 全部病例处理完（候诊池为空且 `active_cases` 中没有未完成病例）时设置 `_shift_finished = True`。

左侧复盘卡新增提示：

- 全阶段都选到 `best`：`🎉 完美医疗 · 患者已顺利出院；最终状态保留在看板，点击下方按钮接听下一床后清走床位`
- 完成但含次优选择：`⚠ 次优脱险 · 存在延误/并发症风险，需随访……`
- 说明：当前实现中，**终局卡片一律保留到玩家点击“接听下一床来电”再清走并补位**；“完美医疗/已化解/安全化解”只属于全阶段 best 的病例，次优存活病例不会计入完美或安全化解。

#### 2.4 失败与重新开始

- `_trigger_shift_failure()`：设置 `_shift_failed = True`，用 `QTimer.singleShot(0, ...)` 调度失败处理。
- `_show_failure_and_restart()`：弹出 `QMessageBox.warning`：
  - 标题：“本轮值班失败”
  - 内容：“抢救无效患者已达 3 例，死亡名额已满，本轮值班失败。点击‘确定’后重新开始本轮值班。”
  - 确认后调用 `_restart_shift()` → `_load_pack()` 以相同场景重新随机开始。
- `_load_pack()` 会重置 `_shift_failed`、候诊池和完成列表。

#### 2.5 看板统计与战报

- `_refresh_board()` 改为基于 `completed_cases` 统计：
  - 进度：`本班进度：已处理 X / 本场景共 Y（在院 A · 候诊 B）`
  - 汇总：`安全化解：P | 次优脱险：S | 预后不良：R | 抢救无效：D / 3 | 致命踩坑：F`
- `_build_report_markdown()` 改为遍历 `completed_cases`（无完成病例时回退 `active_cases`），因此战报包含本轮已出院和已死亡的所有病例，而不是只看当前 8 张卡。
- 交班总结按钮在 `_find_next_uncompleted_case()` 为空且 `pending_pool` 为空时出现（即本轮所有病例处理完）。

### 3. `src/widgets.py`

- 新增 `_scene_subtitle(scene)`：看板卡片副标题不再千篇一律显示“综合医院”，而是根据 `scene` 提取更具体的科室/地点：
  - `综合医院 · 妇科内分泌门诊` → `妇科内分泌门诊`
  - `家里餐桌 · 午饭时间` → `家里餐桌`
  - 其他格式取 `scene` 第一段。
- 卡片标题/副标题/徽章/状态更新逻辑不变。

### 4. `main.py`

- 冒烟测试不再依赖硬编码的 `pack_id == "hardcore_mimics_hard"`（场景归并后该 id 不再存在）。
- 改为：在所有合并场景的 `cases` 中查找含 `target_severity_key == "fatal"` 的病例，构造单病例 `PackData`（临时 zone 名“测试区域”）加载后触发致命选项，验证死亡终止与遗照卡。
- 原有 5 张截图流程保留。

### 5. `tools/validate_pack.py`

- 新增 `load_scene_taxonomy()`：读取 `assets/scene_taxonomy.json` 的合法场景/区域 id。
- 校验病例可选字段：
  - 填写了 `scene_key` 但不在合法场景列表 → 报错；
  - 填写了 `zone_key` 但不在区域列表 → 报错；
  - 同时填写但 `zone_key` 不属于 `scene_key` → 报错；
  - 不填这两个字段时，完全保持原校验行为。
- 原校验维度（字段完整性、字数比、禁词/透题词、资源存在性、severity key 等）保持不变。

### 6. `README.md`

- 重写为当前机制说明：4 个场景、真实区域、动态队列/死亡名额/出院补位、源题库归并与补题流程。

---

## 四、数据流与状态关系

```text
data/packs/*.json（源题库，不变）
        │  discover_packs() —— 逐个 load_pack()
        ▼
scene_taxonomy.merge_packs_into_scenes()
        │  classify_case(case) -> (scene_id, zone_id)
        ▼
4 个展示 PackData（pack_id = scene_outpatient / scene_emergency / scene_inpatient / scene_field）
        │  _load_pack()
        ├── active_cases  = 初始 8 例（最多 4 个区域）
        ├── pending_pool  = 场景中其余全部病例
        └── case_states   = {case_id: CaseRuntimeState}（含已出院病例，供左侧复盘）
                │
        _on_choose() 完成一个病例
        ├── 脱险 → completed_cases 追加；active_cases 移除；pending_pool 补位；_rebuild_board()
        ├── 死亡 → completed_cases 追加；保留在 active_cases 占位；死亡数达到 death_limit → 失败弹窗 → _load_pack() 重开
        └── 全部处理完（pending 空 + active 无未完成）→ _shift_finished=True → 交班战报
```

---

## 五、兼容性与补题契约

- **旧题库不需要迁移**：现有 `data/packs/*.json` 的字段、`zones`、`zone` 全部保持有效；玩家看到的分区由 `scene` 自动归类或可选字段覆盖。
- **新增题库自动归并**：其他 agent 继续往 `data/packs/` 写新 `.json` 即可，`discover_packs()` 启动时自动纳入 4 个场景；不需要新建“场景包”。
- **可选精确字段**：
  ```json
  {
    "scene_key": "outpatient",
    "zone_key": "opd_endocrine"
  }
  ```
  必须来自 `assets/scene_taxonomy.json` 且互相匹配；不填则由 `scene` 地点文本归类。
- **推荐 `scene` 写法**：`真实地点 · 补充说明`，例如 `综合医院 · 内分泌科门诊`、`急诊抢救室 · 胸痛大汗`、`心内科病房 · 夜间胸闷`、`家里餐桌 · 午饭时间`。地点词放在分隔符前（或 `综合医院 · 具体科室` 的具体科室部分）。
- **不能覆盖别人文件**：新专题用唯一文件名；不要修改 `assets/scene_taxonomy.json` / `src/scene_taxonomy.py` / 其他 agent 的 pack 文件。
- **可转发提示词**：见 `SCENE_TAXONOMY_NOTICE.md` 末尾的代码块。

---

## 六、验证方式与结果

### 1. 语法/导入

```powershell
python -m py_compile src/models.py src/scene_taxonomy.py src/main_window.py src/widgets.py main.py tools/validate_pack.py tools/scene_report.py
```

### 2. 全部源题库校验

```powershell
python tools/validate_pack.py --all
```

本文档生成时结果：15 个源题库包、279 道题，全部 `[OK]`（各包原有 style warnings 保持原样；本次新增的 `adult_consultation_medium.json` 与 `intl_classic_cases_easy.json` 经医学复核修订后均为 0 报错、0 质量提示）。新增的两包共 26 道题均经过专业医学复核子代理逐题审阅，并完成了必须修正项、内容准确性和选项长度/防透题修订。

### 3. 场景归并报告

```powershell
python tools/scene_report.py
```

本文档生成时结果：`场景数：4   病例总数：279`，分别分布为门诊 129 题 / 24 区域、急诊 75 题 / 10 区域、住院 19 题 / 5 区域、院外 56 题 / 5 区域；难度分布：门诊（简单 63 / 中等 60 / 困难 6）。所有病例均落在合法区域，场景内 id/slot_label 无重复。

另外复核确认：15 个源题库包中包含 12 道《中药与偏方安全 · 成人门诊问诊篇 · 中等》病例，归并后 9 道进入门诊与社区医疗场景（按消化/肝病、肾内、全科/社区、风湿免疫、皮肤性病、内分泌/糖尿病等真实区域），3 道进入急诊与抢救场景（乌头药酒与马钱子中毒进入中毒抢救室；针灸相关气胸进入急诊胸痛诊室对应区域）。注意：该 12 题中有 2 题病例自身 `difficulty` 为 `easy`，因此在难度下拉框中会出现在简单池而非中等池；如需要 12 题全部在中等池，需由原作者把这两题的 `case.difficulty` 改为 `medium`。

### 4. 无界面队列模拟

`_scene_queue_sim.py` 验证通过：

- 场景数 = 4；
- 初始在院 8 例、候诊 121 例；
- 完成 1 例全 best → 终局卡片保留；点击“接听下一床来电”后清走并候诊补入 1 例；
- 致命选项 → 死亡卡保留在看板占位；
- 死亡数达到 `death_limit` → 触发失败标记/处理函数。

`_difficulty_ui_test.py` 验证通过：

- 默认进入“门诊与社区医疗 · 简单”（63 题）；
- 切换中等（60 题）/困难（6 题）后，`current_pack.cases` 全部为对应难度；
- 切换急诊场景时，当前难度在无对应题目时会自动回退到可用难度（本次急诊场景选中困难池 45 题）；
- 激活不同区域病例后，`zone_frames` 与 `case_cards` 映射存在，`ensureWidgetVisible` 可自动滚动（可见窗口下滚动条由 0 到 200）。

### 5. GUI 冒烟测试

```powershell
python main.py --smoke-test
```

输出 `[SMOKE TEST OK] Saved 5 screenshots ...`；冒烟测试通过（无界面 offscreen 运行时仅缺中文字体目录提示，不影响逻辑）。

---

## 七、当前已知设计取舍 / 后续可调项

1. `death_limit = 3`、`board_capacity = 8`、`max_active_zones = 4` 是当前常量，位于 `MainWindow.__init__`，可按需要调整。
2. 当前“完美医疗/已化解/安全化解”均要求该病例所有阶段都选到 `best`；含次优但存活的病例显示为“次优脱险 · 存在延误/并发症风险，需随访”，并保留真实危险度，不再被抬分到 -12。终局卡片在点击“接听下一床来电”后才清走并补位。
3. 自动分类基于 `case.scene` 的地点词和科室词；对联合门诊、留观区、特殊检查窗口等歧义地点，建议用可选 `scene_key` + `zone_key` 精确覆盖。
4. 场景所有病例都会进入候诊池；若玩家一路无死亡处理完全部 129 道题，本轮会持续较长时间。若需要单轮固定题数上限（例如最多处理 20 例），可在 `_on_choose` 结束条件里增加计数上限。
5. 源题库中的 `zone` 仍用于源文件自身组织，但不再直接展示；展示区域的唯一权威是 `assets/scene_taxonomy.json`。
6. 归并是只读/内存操作；如需让外部工具读取 4 个场景的结构，可调用 `src.models.discover_packs(Path('data/packs'))` 或 `tools/scene_report.py`。
7. 难度分离已落实：场景只合并展示位置，不合并难度；默认「混合难度」。困难病例初始数据较多是难度设计的一部分，玩家也可以手动筛选简单/中等/困难。
8. 所有新建题目在选项长度上均避免“正确项恒为最长”（本次两包 52 个阶段检查均为最佳项不再最长），防止玩家靠字数猜答案。

---

## 八、关键代码位置速查

| 机制 | 文件与位置 |
|---|---|
| 场景/区域配置 | `assets/scene_taxonomy.json` |
| 自动归类与归并 | `src/scene_taxonomy.py`：`classify_case()`、`merge_packs_into_scenes()` |
| 源题库发现与归并入口 | `src/models.py`：`discover_packs()` |
| 可选字段读取 | `src/models.py`：`load_pack()` / `CaseData.scene_key`、`zone_key` |
| 场景与难度分离 | `src/main_window.py`：`_difficulty_counts()`、`_sync_difficulty_combo()`、`_filtered_scene_pack()`、`_load_filtered_scene()`、`_on_difficulty_changed()` |
| 看板自动滚动定位 | `src/main_window.py`：`zone_frames`、`_scroll_board_to_case()`、`_activate_case()` |
| 初始化队列/候诊池 | `src/main_window.py`：`_load_pack()` |
| 动态重建看板 | `src/main_window.py`：`_rebuild_board()` |
| 候诊补位 | `src/main_window.py`：`_admit_next_case()` |
| 抽取初始 8 例 | `src/main_window.py`：`_sample_shift_cases()` |
| 死亡名额/失败重开 | `src/main_window.py`：`_on_choose()`、`_trigger_shift_failure()`、`_show_failure_and_restart()`、`_restart_shift()` |
| 看板统计 | `src/main_window.py`：`_refresh_board()` |
| 交班战报 | `src/main_window.py`：`_build_report_markdown()` |
| 冒烟测试 | `main.py` |
| 源题库校验 | `tools/validate_pack.py` |
| 场景归并报告 | `tools/scene_report.py` |
| 给其他 agent 的同步提示 | `SCENE_TAXONOMY_NOTICE.md` |
