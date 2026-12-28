# 假如你今天在普通人救命值班（Python 桌面版）

一款复刻 B 站 UP 主 **Ryuvanha**《假如你今天在……上班》视觉排版、32 级表情光谱与多档变调 BGM 风格的**普通人日常急救海龟汤桌面互动游戏**。

无需医学背景：通过“海龟汤式线索追问 + 两阶段决策 + 临床复盘”，在门诊、急诊、病房与院外现场中练习识别高危信号，避开致命误区。

## 快速启动

```powershell
# 1. 安装依赖（已预装可跳过）
pip install -r requirements.txt

# 2. 启动桌面游戏
python main.py

# 3. 自动化冒烟测试（无交互弹窗）
python main.py --smoke-test
```

## 核心玩法

- **4 个统一场景 + 难度分离**：场景下拉框为门诊与社区医疗、急诊与抢救、住院病房与手术室、院外与特殊环境；旁边保留“简单 / 中等 / 困难”难度下拉框，两个维度独立选择、分开抽题。默认进入简单难度，避免普通玩家一上来遇到困难题的大量医学数据。源题库继续放在 `data/packs/*.json`，启动时自动归并展示。
- **按真实科室/地点划分区域**：门诊细分为心内/高血压、内分泌/糖尿病、呼吸、消化/肝病、神经、妇科/产科、乳腺外科、儿科、皮肤性病、眼科、耳鼻喉、口腔、感染/发热、体检与报告解读、检验/影像/内镜、预防接种/用药咨询等；急诊、住院和院外现场也各有对应真实区域。配置见 `assets/scene_taxonomy.json`。
- **动态值班队列**：每个场景的全部病例进入候诊池，看板保持 8 个患者卡位（同时最多展示 4 个区域，随机抽取）。
  - 患者**脱险出院**后卡位空出，下一位候诊患者自动补位；全部选择正确时显示“完美医疗”出院提示。
  - 患者**抢救无效**后死亡卡会留在看板上占用卡位；累计达到 `death_limit`（默认 3 例）时，本轮值班失败并弹窗提示，确认后重新开始本轮。
  - 进度条显示“已处理 / 本场景总题数（在院 · 候诊）”，死亡上限显示在右上角与底部统计中。
- **看板自动定位**：每次激活新病例时，右侧看板自动滚动到该病例所在的门诊/区域；如果当前病例卡在滚动区下方，不需要手动翻找。
- **动态音画联动**：10 档危险度、32 级表情、多档 BGM 与临床红旗提示随追问和决策变化。
- **交班战报**：完成本轮后生成 S/A/B/C 评级，可导出 Markdown 复盘笔记。

## 扩展题库（给补题 Agent）

1. 按原协议把新病例写入 `data/packs/<唯一文件名>.json`（不要覆盖其他 agent 正在编辑的文件）。
2. 运行 `python tools/validate_pack.py data/packs/<文件名>.json`，确保 0 报错、尽量 0 质量提示。
3. `case.scene` 写真实地点，例如 `综合医院 · 内分泌科门诊`、`急诊抢救室 · 胸痛大汗`、`心内科病房 · 夜间胸闷`、`家里餐桌 · 午饭时间`。系统会按地点自动归类。
4. 需要精确指定时，可加可选字段 `scene_key`、`zone_key`（取值见 `assets/scene_taxonomy.json`，二者必须匹配）。不填也能通过原有校验。
5. 用 `python tools/scene_report.py` 检查归并结果；详细契约与可转发提示词见 `SCENE_TAXONOMY_NOTICE.md`。

```powershell
# 全部题库联合校验
python tools/validate_pack.py --all

# 查看 4 个场景和区域统计
python tools/scene_report.py
python tools/scene_report.py --cases
```

> 源题库文件保持向后兼容；场景归并只发生在内存和展示层，不修改任何 `data/packs/*.json`。

## 目录结构

```text
lifesaver_shift_game/
├── main.py                     # 桌面游戏入口（支持 --smoke-test）
├── SCENE_TAXONOMY_NOTICE.md    # 场景/区域契约与给其他 agent 的同步提示词
├── src/
│   ├── models.py               # 数据模型、题库发现、场景归并入口
│   ├── scene_taxonomy.py       # 场景/区域自动归类（只读，不改源题库）
│   ├── main_window.py          # 主窗口、动态值班队列、死亡名额与补位逻辑
│   ├── widgets.py              # 看板卡片与 32 级表情光谱条
│   ├── severity_engine.py      # 严重度/表情/BGM 引擎
│   └── audio_engine.py         # BGM 与音效
├── assets/
│   ├── scene_taxonomy.json     # 4 个场景 + 真实科室/地点区域配置
│   ├── tiers.json              # 危险度配色、BGM、表情映射
│   ├── severity_rules.json     # 严重度预设与红旗规则
│   ├── expressions/            # 32 张表情
│   └── audio/                  # BGM 与 SFX
├── data/packs/                 # 源题库（按原协议持续追加，启动时自动归并）
├── tools/
│   ├── validate_pack.py        # 题库 JSON 校验
│   └── scene_report.py         # 场景/区域归并报告
└── requirements.txt
```
