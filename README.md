# 假如你今天在普通人救命值班（Python 桌面版）

一款深度复刻 B 站 UP 主 **Ryuvanha**《假如你今天在……上班》视觉排版、32 级表情光谱与多档变调 BGM 风格的**普通人日常急救海龟汤桌面互动游戏**。

无需任何医学背景，12 道高频真实生死急症（海姆立克窒息、中风 FAST、心梗、烧烫伤、一氧化碳中毒、癫痫抽搐、地铁心脏骤停 CPR+AED、过敏性休克、热射病、溺水不控水、动脉大出血、低血糖昏迷），通过“海龟汤线索追问 + 两阶段生死抉择 + 终极救命口诀复盘”，帮普通人记住关键时刻真正能救命的动作与致命误区红线。

---

## 快速启动

```powershell
# 1. 安装依赖（已预装可跳过）
pip install -r requirements.txt

# 2. 启动桌面游戏
python main.py
```

---

## 核心特色

- **100% 风格复刻**：冰青白 `#E0F6FA` 临床值班白板 + 左右分栏叙事/看板 + 亮青色 `#00D2D3` 选中高亮 + 底部全宽 **32 级（2排×16列）表情包分级光谱条**。
- **动态音画联动**：8 档危险度（`0` 到 `-100`）随线索追问与决策实时触发卡片变色、32 级表情高亮、**多档变调 BGM 平滑无缝切换**，以及原版医院座机急诊来电铃声与交互音效。
- **海龟汤式线索追问**：先看现场第一句话（汤面），点击排查关键体征逐步揭开危险真相，再做出黄金时间救命决策。
- **交班战报与笔记导出**：完成全部 12 场值班后自动切换通关舒缓 Lo-fi BGM，生成 S/A/B/C 评级，支持一键导出《普通人救命复盘笔记.md》。

---

## 如何扩展新题库（如“儿童意外篇”“野外求生篇”）

游戏启动时会自动扫描 `data/packs/*.json`，无需改任何 Python 代码即可在界面右上角下拉切换题库！

```powershell
# 1. 一键生成标准空白题库模板
python tools/validate_pack.py --template data/packs/outdoor_survival.json

# 2. 按字段填入你的新案例后，一键校验 schema 与分值合法性
python tools/validate_pack.py data/packs/outdoor_survival.json
```

---

## 目录结构

```text
lifesaver_shift_game/
├── main.py                     # 桌面游戏入口（支持 --smoke-test 自动化验收）
├── requirements.txt            # Python 依赖清单
├── VIDEO_ANALYSIS.md           # Phase 1 B 站 3 期参考视频音画分析报告
├── src/
│   ├── models.py               # 数据模型、题库自动发现与 8 档/32 级映射
│   ├── audio_engine.py         # pygame-ce 多档 BGM 平滑切换与 SFX 引擎
│   ├── widgets.py              # 值班看板卡片与 32 级表情光谱条组件
│   └── main_window.py          # 主窗口 UI 与海龟汤互动状态机
├── data/packs/
│   └── lifesaver_basics.json   # 普通人救命核心题库（12 道精选案例）
├── assets/
│   ├── tiers.json              # 8 档危险度配色、BGM 与 32 级表情映射配置
│   ├── expressions/            # 32 张 128×128 高清去背景表情包
│   └── audio/                  # 9 首无缝循环 BGM + 7 个交互 SFX
└── tools/
    ├── build_assets.py         # 从参考视频抽帧切表情包与截取 BGM/SFX 脚本
    └── validate_pack.py        # 题库 JSON 校验与扩题模板生成工具
```
