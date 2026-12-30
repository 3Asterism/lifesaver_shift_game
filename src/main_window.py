"""主窗口：复刻《假如你今天在……上班》医院值班白板风格 + 普通人救命海龟汤互动引擎。"""
from __future__ import annotations

from datetime import datetime
from dataclasses import replace
import html
from pathlib import Path
import random
import re
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .audio_engine import AudioEngine
from .glossary import MedicalGlossary
from .models import (
    DIFFICULTY_META,
    CaseData,
    CaseRuntimeState,
    Choice,
    PackData,
    SeverityEngine,
    discover_packs,
)
from .widgets import (
    CaseCardWidget,
    ChoiceButton,
    SpectrumBarWidget,
    StyledComboBox,
    WikiPopover,
    WikiTextLabel,
)


def _md_to_html(text: str) -> str:
    """将题库内联 Markdown（**加粗**、*斜体*、`行内代码`、换行）可靠转为 Qt RichText HTML。
    相比 Qt 内置 CommonMark 解析器，能正确处理中文标点紧贴星号（如 **“...”**、**现病史**：）并清除孤立星号。
    """
    if not text:
        return ""
    s = html.escape(text, quote=False)
    s = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^\n]+?)\*\*", r"<b>\1</b>", s)
    s = s.replace("**", "")
    s = re.sub(r"(?<!\*)\*(?!\s)([^*\n]+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", s)
    s = s.replace("\n", "<br>")
    return s


def _make_md_label(text: str) -> QLabel:
    lbl = QLabel(_md_to_html(text))
    lbl.setTextFormat(Qt.TextFormat.RichText)
    lbl.setWordWrap(True)
    return lbl


class MainWindow(QMainWindow):
    def __init__(self, project_root: Path):
        super().__init__()
        self.project_root = project_root
        self.assets_dir = project_root / "assets"
        self.packs_dir = project_root / "data" / "packs"

        self.severity = SeverityEngine(self.assets_dir)
        self.audio = AudioEngine(self.assets_dir)
        self.glossary = MedicalGlossary(self.assets_dir)
        self.packs: List[PackData] = discover_packs(self.packs_dir)
        if not self.packs:
            raise RuntimeError(f"未在 {self.packs_dir} 中找到任何可用题库 JSON！")

        self.current_pack: PackData = self.packs[0]
        self.current_scene_pack: PackData = self.packs[0]
        self.current_difficulty: str = "all"
        self.active_cases: List[CaseData] = []
        self.case_states: Dict[str, CaseRuntimeState] = {}
        self.case_cards: Dict[str, CaseCardWidget] = {}
        self.zone_frames: Dict[str, QFrame] = {}
        self.current_case_id: Optional[str] = None
        self._shift_finished = False
        self._shift_failed = False
        self.max_active_zones = 4  # 每次值班最多展示的真实区域数，保证看板紧凑可读
        self.board_capacity = 8  # 看板上的在院/待诊患者卡位数（死亡卡会占用名额）
        self.death_limit = 3  # 抢救无效达到该数量，本轮值班失败并重新开始
        self.pending_pool: List[CaseData] = []  # 尚未入院的候诊病例池
        self.completed_cases: List[CaseData] = []  # 已出院或已死亡的病例（用于战报）
        self._completed_ids: set = set()

        self.setWindowTitle("假如你今天在普通人救命值班 · 日常急救海龟汤")
        self.resize(1360, 880)
        self.setMinimumSize(1160, 760)

        self._build_ui()
        self.wiki_popover = WikiPopover(self)
        self._sync_difficulty_combo()
        self._load_filtered_scene(auto_start=True)

    def _make_wiki_label(self, text: str, dark_bg: bool = False) -> WikiTextLabel:
        link_color = "#38BDF8" if dark_bg else "#0369A1"
        lbl = WikiTextLabel(_md_to_html(text), glossary=self.glossary, link_color=link_color)
        lbl.termClicked.connect(self._on_wiki_term_clicked)
        return lbl

    def _on_wiki_term_clicked(self, term_id: str, global_pos: QPoint) -> None:
        entry = self.glossary.get(term_id)
        if entry is not None:
            self.wiki_popover.show_entry(entry, global_pos)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and hasattr(self, "wiki_popover") and self.wiki_popover.isVisible():
            self.wiki_popover.hide()
            event.accept()
            return
        super().keyPressEvent(event)

    def resizeEvent(self, event):
        if hasattr(self, "wiki_popover") and self.wiki_popover.isVisible():
            self.wiki_popover.hide()
        super().resizeEvent(event)

    # ------------------------------------------------------------------ UI 骨架
    def _build_ui(self):
        central = QWidget()
        central.setObjectName("RootBg")
        central.setStyleSheet(
            """
            QWidget#RootBg { background: #E0F6FA; }
            QLabel { color: #0F172A; }
            QPushButton {
                font-family: "Microsoft YaHei UI";
                border-radius: 8px;
                padding: 8px 14px;
            }
            QScrollArea { border: none; background: transparent; }
            QToolTip {
                background: #0F172A;
                color: #F8FAFC;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 6px 10px;
                font-family: "Microsoft YaHei UI";
                font-size: 9pt;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 2px 0px 2px 0px;
                border: none;
            }
            QScrollBar::handle:vertical {
                background: rgba(15, 23, 42, 0.20);
                min-height: 36px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(15, 23, 42, 0.38);
            }
            QScrollBar::handle:vertical:pressed {
                background: rgba(2, 132, 199, 0.65);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                background: none;
                border: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
            QScrollBar:horizontal {
                background: transparent;
                height: 8px;
                margin: 0px 2px 0px 2px;
                border: none;
            }
            QScrollBar::handle:horizontal {
                background: rgba(15, 23, 42, 0.20);
                min-width: 36px;
                border-radius: 4px;
            }
            QScrollBar::handle:horizontal:hover {
                background: rgba(15, 23, 42, 0.38);
            }
            QScrollBar::handle:horizontal:pressed {
                background: rgba(2, 132, 199, 0.65);
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
                background: none;
                border: none;
            }
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
                background: transparent;
            }
            """
        )
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(20, 14, 20, 12)
        root.setSpacing(10)

        # 1. 顶部抬头栏（左标题 + 中来电胶囊 + 右时钟与控制）
        header = QHBoxLayout()
        header.setSpacing(10)

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        self.lbl_pretitle = QLabel("假如你今天在")
        self.lbl_pretitle.setFont(QFont("Microsoft YaHei UI", 11, QFont.Weight.DemiBold))
        self.lbl_pretitle.setStyleSheet("color: #334155;")
        self.lbl_main_title = QLabel("普通人救命值班")
        self.lbl_main_title.setFont(QFont("Microsoft YaHei UI", 24, QFont.Weight.Black))
        self.lbl_main_title.setStyleSheet("color: #0F172A;")
        title_box.addWidget(self.lbl_pretitle)
        title_box.addWidget(self.lbl_main_title)
        header.addLayout(title_box)

        # 紧急来电胶囊
        self.call_pill = QFrame()
        self.call_pill.setObjectName("CallPill")
        self.call_pill.setMinimumWidth(150)
        self.call_pill.setMaximumWidth(310)
        self.call_pill.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.call_pill.setStyleSheet(
            "QFrame#CallPill { background: #FEF3C7; border: 2px solid #F59E0B; border-radius: 17px; }"
        )
        pill_lay = QHBoxLayout(self.call_pill)
        pill_lay.setContentsMargins(12, 6, 12, 6)
        self.lbl_call_pill = QLabel("☎ 值班就绪 · 等待来电")
        self.lbl_call_pill.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.lbl_call_pill.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Bold))
        self.lbl_call_pill.setStyleSheet("color: #92400E; background: transparent; border: none;")
        pill_lay.addWidget(self.lbl_call_pill)
        header.addSpacing(4)
        header.addWidget(self.call_pill, stretch=1, alignment=Qt.AlignmentFlag.AlignVCenter)

        header.addSpacing(6)

        # 题库切换 + 音频控制 + 重新值班
        ctrl_col = QVBoxLayout()
        ctrl_col.setSpacing(4)
        ctrl_top = QHBoxLayout()
        ctrl_top.setSpacing(6)

        self.cmb_pack = StyledComboBox(min_width=165, max_width=245)
        self.cmb_pack.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.DemiBold))
        self.cmb_pack.setFixedHeight(32)
        for p in self.packs:
            if p.difficulty == "mixed":
                label = f"{p.title}（{len(p.cases)}题）"
            else:
                d_label = DIFFICULTY_META.get(p.difficulty, ("⚪ 自定义",))[0]
                label = f"{d_label} | {p.title} ({len(p.cases)}题)"
            self.cmb_pack.addItem(label, p.pack_id)
        self.cmb_pack.currentIndexChanged.connect(self._on_pack_changed)

        self.cmb_difficulty = StyledComboBox(min_width=110, max_width=142)
        self.cmb_difficulty.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.DemiBold))
        self.cmb_difficulty.setFixedHeight(32)
        self.cmb_difficulty.addItem("🟢 简单", "easy")
        self.cmb_difficulty.addItem("🟡 中等", "medium")
        self.cmb_difficulty.addItem("🔴 困难", "hard")
        self.cmb_difficulty.addItem("🎲 混合难度（全量）", "all")
        self.cmb_difficulty.setToolTip(
            "简单：面向零基础；中等：进阶推理；困难：含较多医学数据与高阶重叠；混合难度：把当前场景简单/中等/困难全部题目混在一起抽"
        )
        self.cmb_difficulty.currentIndexChanged.connect(self._on_difficulty_changed)
        self._sync_difficulty_combo()

        self.btn_mute = QPushButton("🔊 声音开")
        self.btn_mute.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mute.setFixedHeight(32)
        self.btn_mute.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
        self.btn_mute.setStyleSheet(
            """
            QPushButton {
                background: #FFFFFF;
                border: 1.5px solid #94A3B8;
                border-radius: 8px;
                color: #0F172A;
                padding: 0px 10px;
            }
            QPushButton:hover {
                background: #F8FAFC;
                border-color: #0284C7;
                color: #0369A1;
            }
            QPushButton:pressed {
                background: #E0F2FE;
                border-color: #0369A1;
            }
            """
        )
        self.btn_mute.clicked.connect(self._toggle_mute)

        self.slider_vol = QSlider(Qt.Orientation.Horizontal)
        self.slider_vol.setCursor(Qt.CursorShape.PointingHandCursor)
        self.slider_vol.setRange(0, 100)
        self.slider_vol.setValue(65)
        self.slider_vol.setFixedSize(76, 32)
        self.slider_vol.setStyleSheet(
            """
            QSlider::groove:horizontal {
                height: 6px;
                background: #CBD5E1;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #0284C7;
                border-radius: 3px;
            }
            QSlider::add-page:horizontal {
                background: #CBD5E1;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #FFFFFF;
                border: 2px solid #0284C7;
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 8px;
            }
            QSlider::handle:horizontal:hover {
                background: #F0F9FF;
                border: 2px solid #0369A1;
            }
            QSlider::handle:horizontal:pressed {
                background: #0284C7;
                border: 2px solid #0369A1;
            }
            """
        )
        self.slider_vol.valueChanged.connect(self._on_volume_changed)

        self.btn_restart = QPushButton("🎲 随机换班")
        self.btn_restart.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_restart.setFixedHeight(32)
        self.btn_restart.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
        self.btn_restart.setStyleSheet(
            """
            QPushButton {
                background: #0F172A;
                border: 1.5px solid #0F172A;
                border-radius: 8px;
                color: #FFFFFF;
                padding: 0px 14px;
            }
            QPushButton:hover {
                background: #1E293B;
                border-color: #00D2D3;
            }
            QPushButton:pressed {
                background: #020617;
                border-color: #06B6D4;
            }
            """
        )
        self.btn_restart.clicked.connect(self._restart_shift)

        ctrl_top.addWidget(self.cmb_pack)
        ctrl_top.addWidget(self.cmb_difficulty)
        ctrl_top.addWidget(self.btn_mute)
        ctrl_top.addWidget(self.slider_vol)
        ctrl_top.addWidget(self.btn_restart)
        ctrl_col.addLayout(ctrl_top)

        # 模拟时钟栏
        clock_row = QHBoxLayout()
        clock_row.addStretch(1)
        self.lbl_shift_range = QLabel("08:00 — 次日 08:00")
        self.lbl_shift_range.setFont(QFont("Microsoft YaHei UI", 9))
        self.lbl_shift_range.setStyleSheet("color: #475569;")
        self.lbl_clock = QLabel("08:00")
        self.lbl_clock.setFont(QFont("Consolas", 22, QFont.Weight.Black))
        self.lbl_clock.setStyleSheet("color: #0F172A;")
        clock_row.addWidget(self.lbl_shift_range, alignment=Qt.AlignmentFlag.AlignBottom)
        clock_row.addSpacing(10)
        clock_row.addWidget(self.lbl_clock, alignment=Qt.AlignmentFlag.AlignBottom)
        ctrl_col.addLayout(clock_row)

        header.addLayout(ctrl_col)
        root.addLayout(header)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #94A3B8; background: #94A3B8; max-height: 1.5px;")
        root.addWidget(line)

        # 2. 中部主区（左 43% 叙事与海龟汤交互区，右 57% 值班总览看板）
        mid = QHBoxLayout()
        mid.setSpacing(16)

        # 左侧滚动容器
        self.left_scroll = QScrollArea()
        self.left_scroll.setWidgetResizable(True)
        self.left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.left_panel = QWidget()
        self.left_panel.setStyleSheet("background: transparent;")
        self.left_layout = QVBoxLayout(self.left_panel)
        self.left_layout.setContentsMargins(2, 2, 10, 8)
        self.left_layout.setSpacing(10)
        self.left_scroll.setWidget(self.left_panel)

        mid.addWidget(self.left_scroll, stretch=43)

        # 右侧值班总览看板（可滚动，兼容同一场景内多个真实科室/地点区域）
        self.board_scroll = QScrollArea()
        self.board_scroll.setWidgetResizable(True)
        self.board_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.board_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.board_container = QWidget()
        self.board_container.setStyleSheet("background: transparent;")
        self.board_layout = QVBoxLayout(self.board_container)
        self.board_layout.setContentsMargins(0, 0, 8, 0)
        self.board_layout.setSpacing(10)
        self.board_scroll.setWidget(self.board_container)

        mid.addWidget(self.board_scroll, stretch=57)
        root.addLayout(mid, stretch=1)

        # 3. 底部危险等级标题 + 32 级表情光谱条 + 免责声明
        bottom_meta = QHBoxLayout()
        self.lbl_progress = QLabel("值班进度：0 / 12")
        self.lbl_progress.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Bold))
        self.lbl_progress.setStyleSheet("color: #334155;")

        self.lbl_tier_banner = QLabel("平稳可控")
        self.lbl_tier_banner.setFont(QFont("Microsoft YaHei UI", 13, QFont.Weight.Black))
        self.lbl_tier_banner.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_score_summary = QLabel("安全化解：0  |  次优脱险：0  |  致命踩坑：0")
        self.lbl_score_summary.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Bold))
        self.lbl_score_summary.setStyleSheet("color: #334155;")

        bottom_meta.addWidget(self.lbl_progress)
        bottom_meta.addStretch(1)
        bottom_meta.addWidget(self.lbl_tier_banner)
        bottom_meta.addStretch(1)
        bottom_meta.addWidget(self.lbl_score_summary)
        root.addLayout(bottom_meta)

        self.spectrum_bar = SpectrumBarWidget(self.severity)
        root.addWidget(self.spectrum_bar)

        footer = QHBoxLayout()
        lbl_disc = QLabel("虚构教学案例 · 面向普通人的日常急救科普，紧急情况请第一时间拨打 120，不替代专业医疗诊断")
        lbl_disc.setFont(QFont("Microsoft YaHei UI", 8))
        lbl_disc.setStyleSheet("color: #64748B;")
        self.lbl_guideline = QLabel("依据 AHA 2025 / 红十字会 / 中国临床急救科普指南")
        self.lbl_guideline.setFont(QFont("Microsoft YaHei UI", 8))
        self.lbl_guideline.setStyleSheet("color: #64748B;")
        footer.addWidget(lbl_disc)
        footer.addStretch(1)
        footer.addWidget(self.lbl_guideline)
        root.addLayout(footer)

    # ------------------------------------------------------------------ 题库与状态管理
    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())

    def _sample_shift_cases(self, pack: PackData, randomize: bool = True) -> List[CaseData]:
        """从场景中随机抽取若干真实区域，再在各区域内均衡抽题。

        归并后的场景可能包含 10+ 个区域；每次值班只随机出现最多
        ``max_active_zones`` 个区域，避免看板被过多分区撑散，同时保证
        每次值班的科室组合和来电顺序都有变化。
        """
        all_cases = list(pack.cases)
        if not randomize:
            return all_cases[: self.board_capacity] if len(all_cases) > self.board_capacity else all_cases

        if len(all_cases) <= self.board_capacity:
            random.shuffle(all_cases)
            return all_cases

        by_zone: Dict[str, List[CaseData]] = {z.id: [] for z in pack.zones}
        for c in all_cases:
            by_zone.setdefault(c.zone, []).append(c)
        for lst in by_zone.values():
            random.shuffle(lst)

        eligible_zones = [zid for zid, lst in by_zone.items() if lst]
        random.shuffle(eligible_zones)
        chosen_zones = eligible_zones[: max(1, self.max_active_zones)]

        picked: List[CaseData] = []
        # 先确保每个选中的区域至少出现 1 张卡，再在这些区域间轮流补足
        while len(picked) < self.board_capacity:
            random.shuffle(chosen_zones)
            progressed = False
            for zid in chosen_zones:
                if by_zone.get(zid) and len(picked) < self.board_capacity:
                    picked.append(by_zone[zid].pop())
                    progressed = True
            if not progressed:
                break

        # 选中区域病例不足 8 个时，再从其余区域补齐
        if len(picked) < self.board_capacity:
            overflow = [
                c for zid, lst in by_zone.items() if zid not in chosen_zones for c in lst
            ]
            random.shuffle(overflow)
            picked.extend(overflow[: self.board_capacity - len(picked)])
        random.shuffle(picked)
        return picked

    def _get_stage_clues(self, case: CaseData, stage_idx: int) -> List[Tuple[str, object]]:
        """
        逐阶段海龟汤演进核心（修复 P0-1）：
        - 若 stage 自身定义了 clues，则只返回本阶段专属线索；
        - 否则仅在所有“未自定义 stage.clues”的阶段之间均分 case.clues，绝不吞没第 1 阶段线索。
        """
        if stage_idx < len(case.stages) and case.stages[stage_idx].clues:
            return [(f"s{stage_idx}_c{i}", cl) for i, cl in enumerate(case.stages[stage_idx].clues)]

        unassigned = [i for i, s in enumerate(case.stages) if not s.clues]
        if stage_idx not in unassigned or not case.clues:
            return []
        pos = unassigned.index(stage_idx)
        n = len(unassigned)
        total_clues = len(case.clues)
        start = (pos * total_clues) // n
        end = ((pos + 1) * total_clues) // n if pos < n - 1 else total_clues
        return [(f"c{i}", case.clues[i]) for i in range(start, end)]

    @staticmethod
    def _advance_clock_str(base_time: str, add_minutes: int) -> str:
        try:
            hh, mm = [int(x) for x in base_time.strip().split(":")]
            total = (hh * 60 + mm + add_minutes) % (24 * 60)
            return f"{total // 60:02d}:{total % 60:02d}"
        except Exception:
            return base_time

    def _make_case_state(self, case: CaseData, randomize: bool = True) -> CaseRuntimeState:
        init_score = self.severity.resolve_initial_score(
            initial_score=case.initial_score,
            severity_key=case.initial_severity_key,
            red_flags=case.initial_red_flags,
        )
        # “-100”是死亡终局专用档位；只要病例尚未完成，就不能一开局就落在
        # 致命表情/#32 死亡 BGM 上。真正的死亡只由选项的 fatal 触发或后续
        # 选择把分数压到 -100 时产生。
        init_score = max(init_score, -99)
        choice_orders = []
        for st_obj in case.stages:
            order = list(range(len(st_obj.choices)))
            if randomize:
                random.shuffle(order)
            choice_orders.append(order)
        return CaseRuntimeState(
            unlocked=False,
            completed=False,
            score=init_score,
            title=case.initial_title,
            summary=case.initial_summary,
            status_badge="待来电",
            active_red_flags=list(case.initial_red_flags),
            choice_orders=choice_orders,
        )

    def _rebuild_board(self) -> None:
        """根据当前在院病例重建右侧看板（支持出院、补位后的动态区域变化）。"""
        self._clear_layout(self.board_layout)
        self.case_cards.clear()
        self.zone_frames.clear()
        for zone in self.current_pack.zones:
            zone_cases = [c for c in self.active_cases if c.zone == zone.id]
            if not zone_cases:
                continue
            zone_frame = QFrame()
            zone_frame.setObjectName("ZoneFrame")
            zone_frame.setStyleSheet(
                "QFrame#ZoneFrame { background: #F0FAFC; border: 2px solid #0F172A; border-radius: 6px; }"
            )
            z_lay = QVBoxLayout(zone_frame)
            z_lay.setContentsMargins(0, 0, 0, 8)
            z_lay.setSpacing(6)

            header_lbl = QLabel(zone.name)
            header_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            header_lbl.setFont(QFont("Microsoft YaHei UI", 11, QFont.Weight.Bold))
            header_lbl.setStyleSheet(
                "background: #7FA5B5; color: #0F172A; padding: 5px; border: none; border-bottom: 2px solid #0F172A;"
            )
            z_lay.addWidget(header_lbl)

            grid = QGridLayout()
            grid.setContentsMargins(8, 2, 8, 2)
            grid.setSpacing(8)
            cols = 4 if len(zone_cases) >= 4 else max(1, len(zone_cases))
            for i, c in enumerate(zone_cases):
                card = CaseCardWidget(c, self.severity)
                card.clicked.connect(self._on_card_clicked)
                self.case_cards[c.id] = card
                grid.addWidget(card, i // cols, i % cols)
            z_lay.addLayout(grid)
            row_weight = max(1, (len(zone_cases) + cols - 1) // cols)
            self.board_layout.addWidget(zone_frame, stretch=row_weight)
            self.zone_frames[zone.id] = zone_frame

    def _scroll_board_to_case(self, case_id: str) -> None:
        """把右侧看板自动滚到当前病例所在的门诊/区域，避免玩家手动翻找。"""
        try:
            case = self._get_case(case_id)
        except KeyError:
            return
        frame = self.zone_frames.get(case.zone)
        if frame is not None:
            self.board_scroll.ensureWidgetVisible(frame, 0, 0)
        card = self.case_cards.get(case_id)
        if card is not None and card is not frame:
            self.board_scroll.ensureWidgetVisible(card, 0, 24)

    def _admit_next_case(self, preferred_zone: Optional[str] = None) -> Optional[CaseData]:
        """从候诊池补入一位患者：优先补到刚空出来的同一区域。"""
        if not self.pending_pool:
            return None
        active_zones = {c.zone for c in self.active_cases}
        pool: List[CaseData] = []
        if preferred_zone:
            pool = [c for c in self.pending_pool if c.zone == preferred_zone]
        if not pool and active_zones:
            pool = [c for c in self.pending_pool if c.zone in active_zones]
        if not pool:
            pool = self.pending_pool
        chosen = random.choice(pool)
        self.pending_pool.remove(chosen)
        self.active_cases.append(chosen)
        self.case_states[chosen.id] = self._make_case_state(chosen, randomize=True)
        return chosen

    @staticmethod
    def _difficulty_counts(pack: PackData) -> Dict[str, int]:
        counts = {"easy": 0, "medium": 0, "hard": 0, "all": len(pack.cases)}
        for c in pack.cases:
            if c.difficulty in counts:
                counts[c.difficulty] += 1
        return counts

    def _sync_difficulty_combo(self) -> None:
        """场景切换后刷新难度下拉框的各难度题数，并保持当前选择。"""
        counts = self._difficulty_counts(self.current_scene_pack)
        pref = {"easy": "🟢 简单", "medium": "🟡 中等", "hard": "🔴 困难", "all": "🎲 混合难度"}
        order = ("easy", "medium", "hard", "all")
        self.cmb_difficulty.blockSignals(True)
        for i, key in enumerate(order):
            self.cmb_difficulty.setItemText(i, f"{pref[key]}（{counts.get(key, 0)}）")
            model = self.cmb_difficulty.model()
            item = model.item(i) if model is not None else None
            if item is not None:
                item.setEnabled(counts.get(key, 0) > 0)
        if self.current_difficulty not in order:
            self.current_difficulty = "all"
        self.cmb_difficulty.setCurrentIndex(order.index(self.current_difficulty))
        self.cmb_difficulty.blockSignals(False)

    def _filtered_scene_pack(self, difficulty: str) -> Optional[PackData]:
        if difficulty == "all":
            cases = list(self.current_scene_pack.cases)
        else:
            cases = [c for c in self.current_scene_pack.cases if c.difficulty == difficulty]
        if not cases:
            return None
        present = {c.zone for c in cases}
        zones = [z for z in self.current_scene_pack.zones if z.id in present]
        return replace(
            self.current_scene_pack,
            cases=cases,
            zones=zones,
            difficulty=difficulty,
        )

    def _load_filtered_scene(self, auto_start: bool = True, randomize: bool = True) -> None:
        pack = self._filtered_scene_pack(self.current_difficulty)
        if pack is None:
            for d in ("easy", "medium", "hard", "all"):
                pack = self._filtered_scene_pack(d)
                if pack is not None:
                    self.current_difficulty = d
                    break
        if pack is None:
            return
        self._sync_difficulty_combo()
        self._load_pack(pack, auto_start=auto_start, randomize=randomize)

    def _load_pack(self, pack: PackData, auto_start: bool = True, randomize: bool = True):
        self.current_pack = pack
        self._shift_finished = False
        self._shift_failed = False
        self.lbl_main_title.setText(pack.title)
        diff_label = DIFFICULTY_META.get(pack.difficulty, ("",))[0]
        self.lbl_shift_range.setText(
            f"{diff_label} · {pack.shift_label} · 当前难度共 {len(pack.cases)} 道题 · 抢救无效上限 {self.death_limit} 例"
        )

        initial_cases = self._sample_shift_cases(pack, randomize=randomize)
        initial_ids = {c.id for c in initial_cases}
        self.active_cases = list(initial_cases)
        self.pending_pool = [c for c in pack.cases if c.id not in initial_ids]
        if randomize:
            random.shuffle(self.pending_pool)
        self.completed_cases = []
        self._completed_ids = set()
        self.case_states.clear()
        self.case_cards.clear()
        for c in self.active_cases:
            self.case_states[c.id] = self._make_case_state(c, randomize=randomize)
        self._rebuild_board()

        if auto_start and self.active_cases:
            self._activate_case(self.active_cases[0].id, play_ring=True)
        else:
            self._refresh_board()

    def _get_case(self, case_id: str) -> CaseData:
        for c in self.active_cases:
            if c.id == case_id:
                return c
        for c in self.current_pack.cases:
            if c.id == case_id:
                return c
        raise KeyError(case_id)

    def _activate_case(self, case_id: str, play_ring: bool = False):
        if hasattr(self, "wiki_popover"):
            self.wiki_popover.hide()
        case = self._get_case(case_id)
        st = self.case_states[case_id]
        was_locked = not st.unlocked
        st.unlocked = True
        if was_locked:
            st.status_badge = "突发病情"
        self.current_case_id = case_id

        if play_ring and was_locked:
            self.audio.play_sfx("phone_ring")
        else:
            self.audio.play_sfx("card_flip")

        elapsed = sum(s.time_advance_min for s in case.stages[: min(st.stage_index, max(0, len(case.stages) - 1))])
        self.lbl_clock.setText(self._advance_clock_str(case.time_str, elapsed))
        self.lbl_call_pill.setText(f"☎ {case.slot_label}来电 · {case.scene}")
        self.lbl_guideline.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_guideline.setText(_md_to_html(case.debrief.guideline_ref))

        self._sync_audio_and_spectrum()
        self._refresh_board()
        self._render_left_panel()
        self.left_scroll.verticalScrollBar().setValue(0)
        QTimer.singleShot(0, lambda cid=case_id: self._scroll_board_to_case(cid))

    def _sync_audio_and_spectrum(self):
        if not self.current_case_id:
            return
        case = self._get_case(self.current_case_id)
        st = self.case_states[self.current_case_id]
        display_score = st.display_score(len(case.stages))
        snap = self.severity.evaluate(
            score=display_score,
            active_red_flags=st.active_red_flags,
            expression_override=st.expression_override,
            bgm_override=st.bgm_override,
            outcome_key=st.outcome_key,
        )
        tier = snap.tier
        outcome_kind = self._completed_outcome_kind(case, st)

        if snap.outcome is not None:
            self.spectrum_bar.set_active_expression(None)
            self.lbl_tier_banner.setText(f"{snap.outcome.name}（危险度 {snap.score_display}）")
            self.lbl_tier_banner.setStyleSheet("color: #6D28D9; font-weight: 900;")
        elif outcome_kind == "suboptimal":
            self.spectrum_bar.set_active_expression(snap.expression_index)
            self.lbl_tier_banner.setText(
                f"⚠ 次优脱险 · 存在延误/并发症风险（危险度 {st.score}）"
            )
            self.lbl_tier_banner.setStyleSheet("color: #B45309; font-weight: 900;")
        elif outcome_kind == "fatal_mistake":
            self.spectrum_bar.set_active_expression(snap.expression_index)
            self.lbl_tier_banner.setText(
                f"⚠ 带险脱险 · 曾出现致命性误区（危险度 {st.score}）"
            )
            self.lbl_tier_banner.setStyleSheet("color: #B91C1C; font-weight: 900;")
        else:
            self.spectrum_bar.set_active_expression(snap.expression_index)
            self.lbl_tier_banner.setText(f"{tier.name}（危险度 {snap.score} · 表情 #{snap.expression_index:02d}）")
            self.lbl_tier_banner.setStyleSheet(
                f"color: {tier.badge_bg if tier.tier < 7 else '#DC2626'}; font-weight: 900;"
            )

        # 不再因为 _shift_finished 把最后一个死亡/预后不良病例的终局音乐
        # 覆盖成普通交班音乐；交班总结窗口打开时会自行播放 debrief BGM。
        self.audio.play_bgm(snap.bgm_rel_path)

    @staticmethod
    def _completed_outcome_kind(case: CaseData, st: CaseRuntimeState) -> str:
        """终局归类：pending / deceased / poor_prognosis / perfect / suboptimal / fatal_mistake。

        只有所有阶段都选 best 的存活病例才算 perfect；次优选择与“未触发死亡/预后不良的
        致命误区”都必须单独归为带风险脱险，不能计入完美或安全化解。
        """
        if not st.completed:
            return "pending"
        if st.deceased:
            return "deceased"
        if st.poor_prognosis:
            return "poor_prognosis"
        if st.is_perfect_resolution(len(case.stages)):
            return "perfect"
        if st.fatal_mistakes > 0:
            return "fatal_mistake"
        return "suboptimal"

    def _refresh_board(self):
        done = len(self.completed_cases)
        perfect = 0
        subopt = 0
        risky = 0
        poor_prog = 0
        fatals = 0
        deaths = 0
        in_hospital = 0
        for c in self.completed_cases:
            st = self.case_states[c.id]
            kind = self._completed_outcome_kind(c, st)
            if kind == "perfect":
                perfect += 1
            elif kind == "suboptimal":
                subopt += 1
            elif kind == "fatal_mistake":
                risky += 1
            elif kind == "poor_prognosis":
                poor_prog += 1
            elif kind == "deceased":
                deaths += 1
            fatals += st.fatal_mistakes
        for c in self.active_cases:
            st = self.case_states[c.id]
            if not st.completed:
                in_hospital += 1
            card = self.case_cards.get(c.id)
            if card is not None:
                card.update_state(st, selected=(c.id == self.current_case_id))

        total = len(self.current_pack.cases) if self.current_pack else done
        self.lbl_progress.setText(
            f"本班进度：已处理 {done} / {total}（在院 {in_hospital} · 候诊 {len(self.pending_pool)}）"
        )
        summary = f"安全化解：{perfect}  |  次优脱险：{subopt}  |  "
        if risky:
            summary += f"带险脱险：{risky}  |  "
        summary += f"预后不良：{poor_prog}  |  抢救无效：{deaths} / {self.death_limit}  |  致命踩坑：{fatals}"
        self.lbl_score_summary.setText(summary)

    # ------------------------------------------------------------------ 左侧叙事与交互渲染
    def _render_left_panel(self):
        self._clear_layout(self.left_layout)
        if not self.current_case_id:
            return

        case = self._get_case(self.current_case_id)
        st = self.case_states[self.current_case_id]
        display_score = st.display_score(len(case.stages))
        snap = self.severity.evaluate(
            score=display_score,
            active_red_flags=st.active_red_flags,
            expression_override=st.expression_override,
            bgm_override=st.bgm_override,
            outcome_key=st.outcome_key,
        )
        tier = snap.tier

        # 顶行：难度徽章 + 场景与危险度分值
        meta_row = QHBoxLayout()
        d_text, d_bd, d_bg, d_fg = DIFFICULTY_META.get(
            case.difficulty, ("⚪ 自定义", "#64748B", "#F1F5F9", "#334155")
        )
        lbl_diff = QLabel(d_text)
        lbl_diff.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
        lbl_diff.setStyleSheet(
            f"background: {d_bg}; color: {d_fg}; border: 1px solid {d_bd}; padding: 2px 8px; border-radius: 5px;"
        )
        lbl_loc = QLabel(f"{case.slot_label} · {case.scene} · {case.person}")
        lbl_loc.setWordWrap(True)
        lbl_loc.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
        lbl_loc.setStyleSheet("color: #334155;")

        score_disp = snap.score_display if snap.outcome is not None else str(st.score)
        pill_bg = snap.outcome.badge_bg if snap.outcome else tier.badge_bg
        pill_fg = snap.outcome.badge_fg if snap.outcome else tier.badge_fg
        lbl_score = QLabel(f"{st.title}：{score_disp}")
        lbl_score.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
        lbl_score.setStyleSheet(
            f"background: {pill_bg}; color: {pill_fg}; padding: 3px 8px; border-radius: 6px;"
        )
        meta_row.addWidget(lbl_diff)
        meta_row.addSpacing(4)
        meta_row.addWidget(lbl_loc, stretch=1)
        meta_row.addWidget(lbl_score)
        self.left_layout.addLayout(meta_row)

        # 若触发临床红旗体征，展示醒目红旗胶囊
        if st.active_red_flags:
            rf_row = QHBoxLayout()
            rf_row.setSpacing(6)
            for rf_key in dict.fromkeys(st.active_red_flags):
                rf_info = self.severity.red_flag_floors.get(rf_key, {})
                rf_lbl = QLabel(f"🚩 红旗预警：{rf_info.get('label', rf_key)}")
                rf_lbl.setFont(QFont("Microsoft YaHei UI", 8, QFont.Weight.Bold))
                rf_lbl.setStyleSheet(
                    "background: #7F1D1D; color: #FEE2E2; padding: 2px 8px; border-radius: 4px;"
                )
                rf_row.addWidget(rf_lbl)
            rf_row.addStretch(1)
            self.left_layout.addLayout(rf_row)

        # 超醒目引号原话
        quote_box = QFrame()
        quote_box.setObjectName("QuoteBox")
        quote_box.setStyleSheet(
            "QFrame#QuoteBox { background: #FFFFFF; border-left: 5px solid #0F172A; border-radius: 6px; }"
        )
        q_lay = QVBoxLayout(quote_box)
        q_lay.setContentsMargins(14, 12, 14, 12)
        q_lay.setSpacing(6)

        lbl_quote = QLabel(case.opening_quote)
        lbl_quote.setWordWrap(True)
        lbl_quote.setFont(QFont("Microsoft YaHei UI", 15, QFont.Weight.Black))
        lbl_quote.setStyleSheet("color: #0F172A; background: transparent;")

        lbl_surf = self._make_wiki_label(case.soup_surface)
        lbl_surf.setFont(QFont("Microsoft YaHei UI", 10))
        lbl_surf.setStyleSheet("color: #334155; background: transparent;")

        q_lay.addWidget(lbl_quote)
        q_lay.addWidget(lbl_surf)

        if case.background_story:
            lbl_bg = self._make_wiki_label(case.background_story)
            lbl_bg.setFont(QFont("Microsoft YaHei UI", 9))
            lbl_bg.setStyleSheet(
                "color: #1E293B; background: #F8FAFC; border-top: 1px dashed #CBD5E1; padding-top: 6px; margin-top: 2px;"
            )
            q_lay.addWidget(lbl_bg)

        if case.initial_vitals:
            lbl_v0 = self._make_wiki_label(f"📊 初始体征 / 现场数据：{case.initial_vitals}")
            lbl_v0.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
            lbl_v0.setStyleSheet(
                "color: #0F172A; background: #E0F2FE; border-radius: 4px; padding: 5px 8px; margin-top: 2px;"
            )
            q_lay.addWidget(lbl_v0)

        lbl_wiki_hint = QLabel("📖 提示：点击带下划线的药物与医学名词（含选项内）可随时弹出词条释义")
        lbl_wiki_hint.setWordWrap(True)
        lbl_wiki_hint.setFont(QFont("Microsoft YaHei UI", 8))
        lbl_wiki_hint.setStyleSheet("color: #0369A1; background: transparent; margin-top: 2px;")
        q_lay.addWidget(lbl_wiki_hint)

        if case.illustration:
            self._append_illustration(q_lay, case.illustration)

        self.left_layout.addWidget(quote_box)

        # 逐阶段演进展示：若患者已死亡，仅渲染至死亡发生的阶段，绝不继续渲染后续康复阶段
        if st.completed:
            max_visible_stage = max(0, len(st.stage_history) - 1)
        else:
            max_visible_stage = st.stage_index
        for s_idx in range(max_visible_stage + 1):
            stage_obj = case.stages[s_idx]
            stage_clues = self._get_stage_clues(case, s_idx)
            is_current_stage = (not st.completed) and (s_idx == st.stage_index)

            # 第 2 阶段及以后，若有完整病情演进叙事、最新体征或配图，先渲染醒目的临床演进卡
            if s_idx > 0 and (stage_obj.evolution_text or stage_obj.vitals or stage_obj.illustration):
                elapsed = sum(s.time_advance_min for s in case.stages[:s_idx])
                evo_time = self._advance_clock_str(case.time_str, elapsed)
                evo_box = QFrame()
                evo_box.setObjectName("EvoBox")
                evo_box.setStyleSheet(
                    "QFrame#EvoBox { background: #F1F5F9; border-left: 4px solid #0284C7; border-radius: 6px; }"
                )
                el = QVBoxLayout(evo_box)
                el.setContentsMargins(12, 9, 12, 9)
                el.setSpacing(4)
                eh = QLabel(f"⏱ {evo_time} · 病情演进与最新回报（第 {s_idx + 1} 阶段）")
                eh.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Black))
                eh.setStyleSheet("color: #0369A1; background: transparent;")
                el.addWidget(eh)
                previous_nonbest = (
                    s_idx > 0
                    and s_idx - 1 < len(st.stage_history)
                    and st.stage_history[s_idx - 1].get("grade") != "best"
                )
                if previous_nonbest:
                    evo_note_text = (
                        "⚠ 上一阶段选择了非最佳处置：以下为标准路径对照，不代表当前真实病情；"
                        "实际转归可能更差，请结合后续线索与最终结局判断。"
                    )
                    evo_note_color = "#B45309"
                else:
                    evo_note_text = (
                        "说明：以下病程按规范处置后的标准路径展示；若上一阶段选择不同，"
                        "实际病情可能更重或出现其他转归。"
                    )
                    evo_note_color = "#64748B"
                evo_note = QLabel(evo_note_text)
                evo_note.setWordWrap(True)
                evo_note.setFont(QFont("Microsoft YaHei UI", 8))
                evo_note.setStyleSheet(f"color: {evo_note_color}; background: transparent;")
                el.addWidget(evo_note)
                if stage_obj.evolution_text:
                    et = self._make_wiki_label(stage_obj.evolution_text)
                    et.setFont(QFont("Microsoft YaHei UI", 9))
                    et.setStyleSheet("color: #0F172A; background: transparent;")
                    el.addWidget(et)
                if stage_obj.vitals:
                    ev = self._make_wiki_label(f"📈 最新体征 / 化验：{stage_obj.vitals}")
                    ev.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
                    ev.setStyleSheet(
                        "color: #991B1B; background: #FEE2E2; border-radius: 4px; padding: 4px 8px;"
                    )
                    el.addWidget(ev)
                if stage_obj.illustration:
                    self._append_illustration(el, stage_obj.illustration)
                self.left_layout.addWidget(evo_box)

            if stage_clues:
                if is_current_stage:
                    clue_title = QLabel(
                        f"🔍 第 {s_idx + 1}/{len(case.stages)} 阶段现场追问（做出抉择后病情将演进，再解锁后续排查）"
                    )
                else:
                    clue_title = QLabel(f"📋 第 {s_idx + 1} 阶段已查体征")
                clue_title.setWordWrap(True)
                clue_title.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                clue_title.setStyleSheet("color: #0369A1; margin-top: 4px;")
                self.left_layout.addWidget(clue_title)

                for clue_key, clue in stage_clues:
                    if clue_key in st.revealed_clues:
                        c_box = QFrame()
                        c_box.setObjectName("ClueBox")
                        c_box.setStyleSheet(
                            "QFrame#ClueBox { background: #FFF7ED; border: 1.5px solid #FB923C; border-radius: 6px; }"
                        )
                        cl = QVBoxLayout(c_box)
                        cl.setContentsMargins(10, 8, 10, 8)
                        cl.setSpacing(3)
                        t_lbl = QLabel(f"✓ {clue.label}  (危险度 {clue.score_delta:+d})")
                        t_lbl.setWordWrap(True)
                        t_lbl.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                        t_lbl.setStyleSheet("color: #9A3412; background: transparent;")
                        d_lbl = self._make_wiki_label(clue.detail)
                        d_lbl.setFont(QFont("Microsoft YaHei UI", 9))
                        d_lbl.setStyleSheet("color: #1E293B; background: transparent;")
                        cl.addWidget(t_lbl)
                        cl.addWidget(d_lbl)
                        self.left_layout.addWidget(c_box)
                    elif is_current_stage:
                        btn = QPushButton(f"🔍 {clue.label}")
                        btn.setCursor(Qt.CursorShape.PointingHandCursor)
                        btn.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                        btn.setStyleSheet(
                            """
                            QPushButton {
                                text-align: left;
                                background: #F0F9FF;
                                border: 1.5px dashed #0284C7;
                                border-radius: 9px;
                                color: #0369A1;
                                padding: 9px 14px;
                            }
                            QPushButton:hover {
                                background: #E0F2FE;
                                border: 1.5px solid #0284C7;
                                color: #0C4A6E;
                            }
                            QPushButton:pressed {
                                background: #BAE6FD;
                                border: 1.5px solid #0369A1;
                            }
                            """
                        )
                        btn.clicked.connect(
                            lambda checked=False, ck=clue_key, cl_obj=clue: self._on_reveal_clue(ck, cl_obj)
                        )
                        self.left_layout.addWidget(btn)

            # 若本阶段已完成，紧接着渲染本阶段的抉择反馈卡片（真实时间线演进！）
            if s_idx < len(st.stage_history):
                h = st.stage_history[s_idx]
                grade = h["grade"]
                if grade == "best":
                    bg, bd, fg, tag = "#ECFDF5", "#10B981", "#065F46", f"✅ 第 {s_idx + 1} 步 · 黄金救命决策"
                elif grade == "suboptimal":
                    bg, bd, fg, tag = "#FFFBEB", "#F59E0B", "#92400E", f"⚠ 第 {s_idx + 1} 步 · 次优 / 延误风险"
                else:
                    bg, bd, fg, tag = "#FEF2F2", "#EF4444", "#991B1B", f"☠ 第 {s_idx + 1} 步 · 致命误区警报"

                f_box = QFrame()
                f_box.setObjectName("FeedbackBox")
                f_box.setStyleSheet(f"QFrame#FeedbackBox {{ background: {bg}; border: 1.5px solid {bd}; border-radius: 7px; }}")
                fl = QVBoxLayout(f_box)
                fl.setContentsMargins(12, 9, 12, 9)
                fl.setSpacing(4)

                hl = QLabel(f"{tag}（危险度 {h['score_delta']:+d}）· 你的选择：{h['choice_text']}")
                hl.setWordWrap(True)
                hl.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                hl.setStyleSheet(f"color: {fg}; background: transparent;")

                bl = self._make_wiki_label(h["feedback"])
                bl.setFont(QFont("Microsoft YaHei UI", 9))
                bl.setStyleSheet("color: #1E293B; background: transparent;")

                fl.addWidget(hl)
                fl.addWidget(bl)
                if grade != "best":
                    best_texts = [
                        ch.text
                        for ch in case.stages[s_idx].choices
                        if ch.grade == "best"
                    ]
                    if best_texts:
                        best_lbl = QLabel("✅ 本步正确选项：" + "；".join(best_texts))
                        best_lbl.setWordWrap(True)
                        best_lbl.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                        best_lbl.setStyleSheet("color: #047857; background: transparent;")
                        fl.addWidget(best_lbl)
                self.left_layout.addWidget(f_box)

        # 当前待决策阶段 OR 终极复盘卡
        if not st.completed and st.stage_index < len(case.stages):
            stage = case.stages[st.stage_index]
            prompt_lbl = QLabel(f"⚡ 第 {st.stage_index + 1}/{len(case.stages)} 步抉择：{stage.prompt}")
            prompt_lbl.setWordWrap(True)
            prompt_lbl.setFont(QFont("Microsoft YaHei UI", 11, QFont.Weight.Bold))
            prompt_lbl.setStyleSheet("color: #B91C1C; margin-top: 6px;")
            self.left_layout.addWidget(prompt_lbl)

            order = (
                st.choice_orders[st.stage_index]
                if st.stage_index < len(st.choice_orders)
                else list(range(len(stage.choices)))
            )
            for disp_i, orig_ci in enumerate(order):
                ch = stage.choices[orig_ci]
                btn = ChoiceButton(chr(65 + disp_i), ch.text, glossary=self.glossary)
                btn.clicked.connect(lambda choice_idx=orig_ci: self._on_choose(choice_idx))
                btn.termClicked.connect(self._on_wiki_term_clicked)
                self.left_layout.addWidget(btn)
        else:
            # 终极救命复盘卡（若患者因致命误操作死亡，展示专属“抢救无效 · 死因与避免方式”总结卡）
            deb = case.debrief
            deb_box = QFrame()
            deb_box.setObjectName("DebriefBox")
            outcome_kind = self._completed_outcome_kind(case, st)
            if st.deceased:
                deb_box.setStyleSheet(
                    "QFrame#DebriefBox { background: #181014; border: 2.5px solid #EF4444; border-radius: 8px; }"
                )
            elif st.poor_prognosis:
                deb_box.setStyleSheet(
                    "QFrame#DebriefBox { background: #1A1625; border: 2.5px solid #8B5CF6; border-radius: 8px; }"
                )
            elif outcome_kind == "fatal_mistake":
                deb_box.setStyleSheet(
                    "QFrame#DebriefBox { background: #1C1112; border: 2.5px solid #EF4444; border-radius: 8px; }"
                )
            elif outcome_kind == "suboptimal":
                deb_box.setStyleSheet(
                    "QFrame#DebriefBox { background: #1C1917; border: 2.5px solid #F59E0B; border-radius: 8px; }"
                )
            else:
                deb_box.setStyleSheet(
                    "QFrame#DebriefBox { background: #0F172A; border: 2px solid #00D2D3; border-radius: 8px; }"
                )
            dl = QVBoxLayout(deb_box)
            dl.setContentsMargins(14, 12, 14, 12)
            dl.setSpacing(6)

            if st.deceased:
                d_dead = QLabel(f"☠ 抢救无效 · 临床死亡（死亡时间：{st.death_time or case.time_str}）")
                d_dead.setWordWrap(True)
                d_dead.setFont(QFont("Microsoft YaHei UI", 12, QFont.Weight.Black))
                d_dead.setStyleSheet("color: #F87171; background: transparent;")
                dl.addWidget(d_dead)

                d_cause = self._make_wiki_label(f"💔 直接致死原因：{st.death_reason}", dark_bg=True)
                d_cause.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                d_cause.setStyleSheet("color: #FECACA; background: transparent;")
                dl.addWidget(d_cause)

                if st.death_avoid_action:
                    d_avoid = QLabel(f"🛡 本可如何避免（本步正确处置）：{st.death_avoid_action}")
                    d_avoid.setWordWrap(True)
                    d_avoid.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                    d_avoid.setStyleSheet("color: #6EE7B7; background: transparent;")
                    dl.addWidget(d_avoid)
            elif st.poor_prognosis:
                d_pp = QLabel(f"🟣 预后不良 · 不可逆损害（转归节点：{st.prognosis_time or case.time_str} · 危险度 ?）")
                d_pp.setWordWrap(True)
                d_pp.setFont(QFont("Microsoft YaHei UI", 12, QFont.Weight.Black))
                d_pp.setStyleSheet("color: #C4B5FD; background: transparent;")
                dl.addWidget(d_pp)

                if st.prognosis_summary:
                    d_ps = QLabel(f"📉 不可逆转归：{st.prognosis_summary}")
                    d_ps.setWordWrap(True)
                    d_ps.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Bold))
                    d_ps.setStyleSheet("color: #FDE68A; background: transparent;")
                    dl.addWidget(d_ps)

                d_pr = self._make_wiki_label(f"⚠ 延误 / 误治原因：{st.prognosis_reason}", dark_bg=True)
                d_pr.setFont(QFont("Microsoft YaHei UI", 9))
                d_pr.setStyleSheet("color: #E2E8F0; background: transparent;")
                dl.addWidget(d_pr)

                if st.prognosis_avoid_action:
                    d_pa = QLabel(f"🛡 本可如何避免（本步正确处置）：{st.prognosis_avoid_action}")
                    d_pa.setWordWrap(True)
                    d_pa.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                    d_pa.setStyleSheet("color: #6EE7B7; background: transparent;")
                    dl.addWidget(d_pa)

            d_head = QLabel(f"🩺 真实诊断：{deb.diagnosis}")
            d_head.setFont(QFont("Microsoft YaHei UI", 11 if st.deceased else 12, QFont.Weight.Black))
            d_head.setStyleSheet("color: #00D2D3; background: transparent;")

            d_tag = self._make_wiki_label(f"💡 保命口诀：{deb.tagline}", dark_bg=True)
            d_tag.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Bold))
            d_tag.setStyleSheet("color: #F8FAFC; background: transparent;")

            d_myth = self._make_wiki_label(f"🚫 避坑红线：{deb.myth_buster}", dark_bg=True)
            d_myth.setFont(QFont("Microsoft YaHei UI", 9))
            d_myth.setStyleSheet("color: #FCA5A5; background: transparent;")

            d_120 = self._make_wiki_label(f"📞 120 / 急诊沟通话术：{deb.call_120_script}", dark_bg=True)
            d_120.setFont(QFont("Microsoft YaHei UI", 9))
            d_120.setStyleSheet("color: #A7F3D0; background: transparent;")

            dl.addWidget(d_head)
            dl.addWidget(d_tag)
            dl.addWidget(d_myth)
            dl.addWidget(d_120)
            self.left_layout.addWidget(deb_box)

            if outcome_kind == "perfect":
                out_text = "🎉 完美医疗 · 患者已顺利出院；最终状态保留在看板，点击下方按钮接听下一床后清走床位"
                out_color = "#047857"
                d_out = QLabel(out_text)
                d_out.setWordWrap(True)
                d_out.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                d_out.setStyleSheet(f"color: {out_color}; background: transparent;")
                self.left_layout.addWidget(d_out)
            elif outcome_kind == "suboptimal":
                out_text = "⚠ 次优脱险 · 存在延误/并发症风险，需随访；最终状态保留在看板，点击下方按钮接听下一床后清走床位"
                out_color = "#B45309"
                d_out = QLabel(out_text)
                d_out.setWordWrap(True)
                d_out.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                d_out.setStyleSheet(f"color: {out_color}; background: transparent;")
                self.left_layout.addWidget(d_out)
            elif outcome_kind == "fatal_mistake":
                out_text = "⚠ 带险脱险 · 曾出现致命性误区，虽未触发死亡或预后不良，仍需密切随访并复盘；最终状态保留在看板，点击下方按钮接听下一床后清走床位"
                out_color = "#B91C1C"
                d_out = QLabel(out_text)
                d_out.setWordWrap(True)
                d_out.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                d_out.setStyleSheet(f"color: {out_color}; background: transparent;")
                self.left_layout.addWidget(d_out)
            elif outcome_kind == "poor_prognosis":
                d_out = QLabel("🟣 预后不良 · 患者已遗留不可逆损害；卡片保留在看板警示，点击下方按钮接听下一床后清走并补位")
                d_out.setWordWrap(True)
                d_out.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                d_out.setStyleSheet("color: #6D28D9; background: transparent;")
                self.left_layout.addWidget(d_out)
            elif outcome_kind == "deceased":
                d_out = QLabel("☠ 抢救无效 · 死亡卡片保留在看板以示警示，点击下方按钮接听下一床后清走并补位")
                d_out.setWordWrap(True)
                d_out.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
                d_out.setStyleSheet("color: #B91C1C; background: transparent;")
                self.left_layout.addWidget(d_out)

            # 下一床来电 / 交班总结按钮
            next_id = self._find_next_uncompleted_case()
            if next_id is not None or self.pending_pool:
                if next_id is not None:
                    next_case = self._get_case(next_id)
                    next_label = f"☎ 接听下一床来电：{next_case.slot_label}（{next_case.scene}） →"
                else:
                    next_label = "☎ 接听下一床来电：候诊患者 →"
                btn_next = QPushButton(next_label)
                btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_next.setFont(QFont("Microsoft YaHei UI", 11, QFont.Weight.Bold))
                btn_next.setStyleSheet(
                    """
                    QPushButton {
                        background: #0284C7;
                        color: #FFFFFF;
                        padding: 12px 16px;
                        border: none;
                        border-radius: 9px;
                    }
                    QPushButton:hover { background: #0369A1; }
                    QPushButton:pressed { background: #075985; }
                    """
                )
                btn_next.clicked.connect(self._on_next_case_clicked)
                self.left_layout.addWidget(btn_next)
            else:
                btn_summary = QPushButton("🏆 08:00 交班完成 · 查看本班救命战报与复盘笔记")
                btn_summary.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_summary.setFont(QFont("Microsoft YaHei UI", 11, QFont.Weight.Bold))
                btn_summary.setStyleSheet(
                    """
                    QPushButton {
                        background: #059669;
                        color: #FFFFFF;
                        padding: 12px 16px;
                        border: none;
                        border-radius: 9px;
                    }
                    QPushButton:hover { background: #047857; }
                    QPushButton:pressed { background: #065F46; }
                    """
                )
                btn_summary.clicked.connect(self._show_shift_summary)
                self.left_layout.addWidget(btn_summary)

        self.left_layout.addStretch(1)

    # ------------------------------------------------------------------ 交互事件处理
    def _append_illustration(self, target_layout, rel_path: str):
        p = self.assets_dir / rel_path
        if not p.exists():
            return
        pm = QPixmap(str(p))
        if pm.isNull():
            return
        lbl = QLabel()
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setPixmap(
            pm.scaledToWidth(480, Qt.TransformationMode.SmoothTransformation)
        )
        lbl.setStyleSheet("background: transparent; margin-top: 4px; border-radius: 6px;")
        target_layout.addWidget(lbl)

    def _on_card_clicked(self, case_id: str):
        st = self.case_states[case_id]
        if not st.unlocked:
            # 允许玩家提前点开任意未接诊事件（像急诊随机接诊一样刺激）
            self._activate_case(case_id, play_ring=True)
        else:
            self._activate_case(case_id, play_ring=False)

    def _on_reveal_clue(self, clue_key, clue_obj=None):
        if not self.current_case_id:
            return
        case = self._get_case(self.current_case_id)
        st = self.case_states[self.current_case_id]
        if st.completed:
            return
        # 兼容旧整数索引调用（如 smoke test）
        if isinstance(clue_key, int):
            stage_clues = self._get_stage_clues(case, st.stage_index)
            if clue_key >= len(stage_clues):
                return
            clue_key, clue_obj = stage_clues[clue_key]

        if clue_key in st.revealed_clues or clue_obj is None:
            return

        clue = clue_obj
        st.revealed_clues.append(clue_key)
        for rf in clue.red_flags:
            if rf not in st.active_red_flags:
                st.active_red_flags.append(rf)
        st.score = self.severity.apply_event(
            current_score=st.score,
            score_delta=clue.score_delta,
            target_severity_key=clue.target_severity_key,
            new_red_flags=clue.red_flags,
            allow_recovery=False,
        )
        # 线索只负责揭示风险，不单独判死；-100 必须留给玩家选项造成的死亡终局。
        # 否则会出现“看线索掉到致命档 → 下一步 best 回血 → 仍显示完美医疗”的复活 bug。
        st.score = max(st.score, -99)
        if clue.expression_override is not None:
            st.expression_override = clue.expression_override
        if clue.bgm_override is not None:
            st.bgm_override = clue.bgm_override
        self.audio.play_sfx("clue_reveal")

        self._sync_audio_and_spectrum()
        self._refresh_board()
        self._render_left_panel()

    def _on_choose(self, choice_idx: int):
        if not self.current_case_id:
            return
        case = self._get_case(self.current_case_id)
        st = self.case_states[self.current_case_id]
        if st.completed or st.stage_index >= len(case.stages):
            return

        stage = case.stages[st.stage_index]
        choice: Choice = stage.choices[choice_idx]

        is_good = choice.grade == "best"
        if not is_good:
            for rf in choice.red_flags:
                if rf not in st.active_red_flags:
                    st.active_red_flags.append(rf)
        st.score = self.severity.apply_event(
            current_score=st.score,
            score_delta=choice.score_delta,
            target_severity_key=choice.target_severity_key,
            new_red_flags=choice.red_flags,
            allow_recovery=is_good,
        )
        st.expression_override = choice.expression_override
        st.bgm_override = choice.bgm_override
        st.status_badge = choice.new_status
        st.summary = choice.new_summary
        if choice.grade == "best":
            st.perfect_choices += 1
            self.audio.play_sfx("choice_good")
        elif choice.grade == "suboptimal":
            st.suboptimal_mistakes += 1
            self.audio.play_sfx("choice_warn")
        else:
            st.fatal_mistakes += 1
            self.audio.play_sfx("choice_fatal")

        st.stage_history.append(
            {
                "choice_text": choice.text,
                "grade": choice.grade,
                "score_delta": choice.score_delta,
                "feedback": choice.feedback,
            }
        )

        # 判定是否触发“操作直接致死”结局（target_severity_key == 'fatal' 或危险度跌穿 -100）
        triggers_death = (choice.target_severity_key == "fatal") or (st.score <= -100)
        outcome_spec = self.severity.get_outcome(choice.outcome) if not triggers_death else None
        triggers_poor_prognosis = outcome_spec is not None
        if triggers_death:
            elapsed = sum(s.time_advance_min for s in case.stages[: st.stage_index + 1])
            death_clock = self._advance_clock_str(case.time_str, elapsed)
            st.score = -100
            st.deceased = True
            st.completed = True
            st.death_time = death_clock
            st.death_reason = choice.feedback
            best_choice = next((ch for ch in stage.choices if ch.grade == "best"), None)
            st.death_avoid_action = best_choice.text if best_choice else case.debrief.tagline
            st.title = case.debrief.diagnosis
            st.status_badge = "☠ 抢救无效"
            st.summary = f"抢救无效 · {death_clock}"
            if not st.bgm_override:
                st.bgm_override = self.severity.pick_bgm_for_expression(32, fallback=self.severity.get_tier(-100).bgm)
            self.lbl_clock.setText(death_clock)
        elif triggers_poor_prognosis:
            elapsed = sum(s.time_advance_min for s in case.stages[: st.stage_index + 1])
            prog_clock = self._advance_clock_str(case.time_str, elapsed)
            st.poor_prognosis = True
            st.outcome_key = outcome_spec.key
            st.completed = True
            st.prognosis_time = prog_clock
            st.prognosis_summary = choice.prognosis_summary or choice.new_summary
            st.prognosis_reason = choice.feedback
            best_choice = next((ch for ch in stage.choices if ch.grade == "best"), None)
            st.prognosis_avoid_action = best_choice.text if best_choice else case.debrief.tagline
            st.title = choice.new_status or case.debrief.diagnosis
            st.status_badge = outcome_spec.badge_text
            st.summary = choice.new_summary or outcome_spec.badge_text
            self.lbl_clock.setText(prog_clock)
        else:
            st.stage_index += 1
            # 病情演进：模拟时钟推进，强化临床实时紧迫感
            if st.stage_index < len(case.stages):
                elapsed = sum(s.time_advance_min for s in case.stages[: st.stage_index])
                self.lbl_clock.setText(self._advance_clock_str(case.time_str, elapsed))
            if st.stage_index >= len(case.stages):
                st.completed = True
                st.title = case.debrief.diagnosis

        # 完成结算：立即记入战报与死亡名额，但保留当前患者最终卡片与表情；
        # 待玩家点击“接听下一床来电”时再由 _on_next_case_clicked() 清走卡片并补位，
        # 这样玩家能先直观看到患者最终状态（脱险 / 预后不良 / 抢救无效）。
        if st.completed and case.id not in self._completed_ids:
            self._completed_ids.add(case.id)
            self.completed_cases.append(case)
            if st.deceased:
                deaths = sum(
                    1 for c in self.completed_cases if self.case_states[c.id].deceased
                )
                if deaths >= self.death_limit:
                    self._trigger_shift_failure()

        if self._find_next_uncompleted_case() is None and not self.pending_pool:
            self._shift_finished = True

        self._sync_audio_and_spectrum()
        self._refresh_board()
        self._render_left_panel()

    def _trigger_shift_failure(self) -> None:
        """抢救无效名额已满：本轮失败，弹窗提示后重新开始值班。"""
        if self._shift_failed:
            return
        self._shift_failed = True
        QTimer.singleShot(0, self._show_failure_and_restart)

    def _show_failure_and_restart(self) -> None:
        if not self._shift_failed:
            return
        QMessageBox.warning(
            self,
            "本轮值班失败",
            f"抢救无效患者已达 {self.death_limit} 例，死亡名额已满，本轮值班失败。\n"
            "点击“确定”后重新开始本轮值班。",
        )
        self._restart_shift()

    def _on_next_case_clicked(self):
        """点击“接听下一床来电”后才清走当前已结算患者、补位并接听下一床。"""
        if not self.current_case_id:
            return
        current_id = self.current_case_id
        current_case = self._get_case(current_id)
        current_st = self.case_states.get(current_id)
        if current_st is None:
            return
        if not current_st.completed:
            next_id = self._find_next_uncompleted_case()
            if next_id is not None:
                self._activate_case(next_id, play_ring=True)
            return

        # 1) 当前患者已经在本班结算；现在才清走其在右侧看板的卡片及在院占位
        self.active_cases = [c for c in self.active_cases if c.id != current_id]

        # 2) 优先补入同一区域候诊患者，保持科室看板布局均衡
        if self.pending_pool:
            self._admit_next_case(preferred_zone=current_case.zone)

        # 3) 选择下一床未完成患者；若已无未完成病例则进入交班
        next_id = self._find_next_uncompleted_case()
        if next_id is None:
            self._shift_finished = not self.pending_pool
            self._rebuild_board()
            self._sync_audio_and_spectrum()
            self._refresh_board()
            self._render_left_panel()
            return

        self._shift_finished = False
        self._rebuild_board()
        self._activate_case(next_id, play_ring=True)

    def _find_next_uncompleted_case(self) -> Optional[str]:
        for c in self.active_cases:
            if not self.case_states[c.id].completed:
                return c.id
        return None

    def _on_pack_changed(self, index: int):
        if 0 <= index < len(self.packs):
            self.audio.play_sfx("ui_click")
            self.current_scene_pack = self.packs[index]
            counts = self._difficulty_counts(self.current_scene_pack)
            if counts.get(self.current_difficulty, 0) == 0:
                for d in ("easy", "medium", "hard", "all"):
                    if counts.get(d, 0) > 0:
                        self.current_difficulty = d
                        break
            self._sync_difficulty_combo()
            self._load_filtered_scene(auto_start=True)

    def _on_difficulty_changed(self, index: int):
        order = ("easy", "medium", "hard", "all")
        if 0 <= index < len(order) and self.current_scene_pack is not None:
            self.audio.play_sfx("ui_click")
            self.current_difficulty = order[index]
            self._load_filtered_scene(auto_start=True)

    def _toggle_mute(self):
        self.audio.set_muted(not self.audio.muted)
        self.btn_mute.setText("🔇 已静音" if self.audio.muted else "🔊 声音开")

    def _on_volume_changed(self, val: int):
        self.audio.set_volume(val / 100.0)

    def _restart_shift(self):
        self.audio.play_sfx("ui_click")
        self._load_filtered_scene(auto_start=True)

    # ------------------------------------------------------------------ 交班战报与导出
    def _build_report_markdown(self) -> str:
        report_cases = self.completed_cases if self.completed_cases else self.active_cases
        total = len(report_cases)
        perfect = 0
        subopt = 0
        risky = 0
        poor_prog = 0
        deaths = 0
        for c in report_cases:
            st = self.case_states[c.id]
            kind = self._completed_outcome_kind(c, st)
            if kind == "perfect":
                perfect += 1
            elif kind == "suboptimal":
                subopt += 1
            elif kind == "fatal_mistake":
                risky += 1
            elif kind == "poor_prognosis":
                poor_prog += 1
            elif kind == "deceased":
                deaths += 1
        total_fatals = sum(self.case_states[c.id].fatal_mistakes for c in report_cases)
        ratio = perfect / max(1, total)

        if (
            ratio >= 0.92
            and total_fatals == 0
            and deaths == 0
            and poor_prog == 0
            and subopt == 0
            and risky == 0
        ):
            rank = "S 级 · 黄金四分钟守护神"
        elif (
            ratio >= 0.75
            and total_fatals == 0
            and deaths == 0
            and poor_prog == 0
            and subopt == 0
            and risky == 0
        ):
            rank = "A 级 · 冷静救命官"
        elif (
            ratio >= 0.50
            and total_fatals == 0
            and deaths == 0
            and poor_prog == 0
            and risky == 0
        ):
            rank = "B 级 · 合格急救员"
        else:
            rank = "C 级 · 急需复习避坑清单"

        lines = [
            f"# {self.current_pack.title} · 值班交班复盘笔记",
            f"- 交班时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"- 综合评级：**{rank}**",
            f"- 完美化解：**{perfect} / {total}**  |  次优脱险：**{subopt} 例**"
            + (f"  |  带险脱险：**{risky} 例**" if risky else "")
            + f"  |  预后不良：**{poor_prog} 例**  |  抢救无效死亡：**{deaths} 例**  |  致命踩坑：**{total_fatals} 次**",
            "",
            "---",
            "",
        ]
        for c in report_cases:
            st = self.case_states[c.id]
            if st.deceased:
                mark = f"☠ 抢救无效（{st.death_time}）"
            elif st.poor_prognosis:
                mark = f"🟣 预后不良（{st.prognosis_summary or st.prognosis_time}）"
            elif self._completed_outcome_kind(c, st) == "perfect":
                mark = "✅ 安全化解"
            elif st.fatal_mistakes > 0:
                mark = f"⚠ 带险脱险（致命踩坑 {st.fatal_mistakes} 次）"
            elif st.completed:
                mark = f"⚠ 次优脱险（次优选择 {st.suboptimal_mistakes} 次）"
            else:
                mark = "⏳ 待处理"
            lines.append(f"## {c.slot_label} · {c.debrief.diagnosis}（{mark}）")
            lines.append(f"- **保命口诀**：{c.debrief.tagline}")
            lines.append(f"- **避坑红线**：{c.debrief.myth_buster}")
            lines.append(f"- **120 话术**：{c.debrief.call_120_script}")
            lines.append("")
        return "\n".join(lines)

    def _show_shift_summary(self):
        self.audio.play_bgm(self.severity.debrief_bgm)
        md = self._build_report_markdown()

        dlg = QDialog(self)
        dlg.setWindowTitle("08:00 交班战报 · 普通人救命复盘笔记")
        dlg.resize(740, 620)
        lay = QVBoxLayout(dlg)

        browser = QTextBrowser()
        browser.setMarkdown(md)
        browser.setFont(QFont("Microsoft YaHei UI", 10))
        lay.addWidget(browser)

        btns = QHBoxLayout()
        btn_export = QPushButton("💾 导出 Markdown 复盘笔记")
        btn_export.setStyleSheet("background: #0284C7; color: #FFFFFF; font-weight: bold; padding: 8px 16px;")
        btn_restart = QPushButton("↻ 再值一班")
        btn_restart.setStyleSheet("background: #0F172A; color: #FFFFFF; font-weight: bold; padding: 8px 16px;")
        btn_close = QPushButton("关闭")

        def do_export():
            path, _ = QFileDialog.getSaveFileName(
                dlg, "导出救命复盘笔记", "普通人救命复盘笔记.md", "Markdown (*.md)"
            )
            if path:
                Path(path).write_text(md, encoding="utf-8")
                QMessageBox.information(dlg, "导出成功", f"已保存至：\n{path}")

        btn_export.clicked.connect(do_export)
        btn_restart.clicked.connect(lambda: (dlg.accept(), self._restart_shift()))
        btn_close.clicked.connect(dlg.accept)

        btns.addWidget(btn_export)
        btns.addStretch(1)
        btns.addWidget(btn_restart)
        btns.addWidget(btn_close)
        lay.addLayout(btns)
        dlg.exec()

    def closeEvent(self, event):
        self.audio.shutdown()
        super().closeEvent(event)
