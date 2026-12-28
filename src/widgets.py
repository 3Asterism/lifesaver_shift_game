"""自定义 UI 组件：事件卡片（CaseCardWidget）、可换行选项按钮（ChoiceButton）与 32 级表情光谱条（SpectrumBarWidget）。"""
from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .models import CaseData, CaseRuntimeState, SeverityEngine


def _scene_subtitle(scene: str) -> str:
    """看板卡片副标题：避免所有卡片都重复显示“综合医院”这类泛化机构名。"""
    parts = [p.strip() for p in (scene or "").split("·") if p.strip()]
    if not parts:
        return scene or ""
    generic_first = ("综合医院", "社区医院", "校医院", "儿童医院", "社区卫生服务中心", "医院")
    if len(parts) >= 2 and parts[0] in generic_first:
        return parts[1]
    return parts[0]


class ChoiceButton(QFrame):
    """支持多行自动换行的美观决策按钮，解决 QPushButton 长文本截断问题。"""

    clicked = Signal()

    def __init__(self, prefix: str, text: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("ChoiceBtn")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self._apply_style(hovered=False)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(10)

        self.lbl_prefix = QLabel(prefix)
        self.lbl_prefix.setFixedSize(26, 26)
        self.lbl_prefix.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_prefix.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Black))
        self.lbl_prefix.setStyleSheet(
            "background: #0F172A; color: #FFFFFF; border-radius: 13px; border: none;"
        )

        self.lbl_text = QLabel(text)
        self.lbl_text.setWordWrap(True)
        self.lbl_text.setFont(QFont("Microsoft YaHei UI", 10))
        self.lbl_text.setStyleSheet("color: #0F172A; background: transparent; border: none;")

        lay.addWidget(self.lbl_prefix, alignment=Qt.AlignmentFlag.AlignTop)
        lay.addWidget(self.lbl_text, stretch=1)

    def _apply_style(self, hovered: bool):
        if hovered:
            self.setStyleSheet(
                "QFrame#ChoiceBtn { background: #0F172A; border: 2px solid #00D2D3; border-radius: 8px; }"
            )
            if hasattr(self, "lbl_text"):
                self.lbl_text.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")
                self.lbl_prefix.setStyleSheet(
                    "background: #00D2D3; color: #0F172A; border-radius: 13px; border: none;"
                )
        else:
            self.setStyleSheet(
                "QFrame#ChoiceBtn { background: #FFFFFF; border: 2px solid #1E293B; border-radius: 8px; }"
            )
            if hasattr(self, "lbl_text"):
                self.lbl_text.setStyleSheet("color: #0F172A; background: transparent; border: none;")
                self.lbl_prefix.setStyleSheet(
                    "background: #0F172A; color: #FFFFFF; border-radius: 13px; border: none;"
                )

    def enterEvent(self, event):
        self._apply_style(hovered=True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._apply_style(hovered=False)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class CaseCardWidget(QFrame):
    """右侧值班总览看板中的单格事件卡，复刻原版病房/急诊格子视觉。"""

    clicked = Signal(str)

    def __init__(self, case: CaseData, engine: SeverityEngine, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.case = case
        self.engine = engine
        self._selected = False
        self._unlocked = False

        self.setObjectName("CaseCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(156, 148)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(3)

        # 顶行：编号 + 状态徽章
        top = QHBoxLayout()
        top.setSpacing(4)
        self.lbl_slot = QLabel(case.slot_label)
        self.lbl_slot.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Bold))
        self.lbl_slot.setStyleSheet("border: none; background: transparent;")

        self.lbl_badge = QLabel("待来电")
        self.lbl_badge.setFont(QFont("Microsoft YaHei UI", 8, QFont.Weight.Bold))
        self.lbl_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        top.addWidget(self.lbl_slot)
        top.addStretch(1)
        top.addWidget(self.lbl_badge)
        layout.addLayout(top)

        # 标题与副标题
        self.lbl_title = QLabel("?")
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_title.setWordWrap(True)
        self.lbl_title.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Bold))

        self.lbl_sub = QLabel(_scene_subtitle(case.scene))
        self.lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_sub.setWordWrap(True)
        self.lbl_sub.setFont(QFont("Microsoft YaHei UI", 8))

        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_sub)

        # 中央表情图标或占位符
        self.lbl_icon = QLabel()
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setMinimumHeight(60)
        layout.addWidget(self.lbl_icon, stretch=1)

        self._pixmap_cache: Dict[int, QPixmap] = {}

    def _get_expr_pixmap(self, expr_idx: int) -> QPixmap:
        if expr_idx not in self._pixmap_cache:
            p = self.engine.get_expression_path(expr_idx)
            pm = QPixmap(str(p))
            if not pm.isNull():
                pm = pm.scaled(58, 58, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self._pixmap_cache[expr_idx] = pm
        return self._pixmap_cache[expr_idx]

    def update_state(self, state: CaseRuntimeState, selected: bool):
        self._selected = selected
        self._unlocked = state.unlocked

        border_color = "#00D2D3" if selected else "#1E293B"
        border_width = "3.5px" if selected else "1.5px"

        if not state.unlocked:
            self.setStyleSheet(
                f"QFrame#CaseCard {{ background: #FFFFFF; border: {border_width} solid {border_color}; border-radius: 6px; }}"
            )
            self.lbl_slot.setStyleSheet("color: #475569; background: transparent; border: none;")
            self.lbl_badge.setText("待来电")
            self.lbl_badge.setStyleSheet(
                "padding: 1px 6px; border-radius: 4px; background: #E2E8F0; color: #64748B; border: none;"
            )
            self.lbl_title.setText("?")
            self.lbl_title.setFont(QFont("Microsoft YaHei UI", 22, QFont.Weight.Bold))
            self.lbl_title.setStyleSheet("color: #64748B; background: transparent; border: none;")
            self.lbl_sub.setText(self.case.scene.split("·")[0].strip())
            self.lbl_sub.setStyleSheet("color: #64748B; background: transparent; border: none;")
            self.lbl_icon.clear()
            self.lbl_icon.setText("— ☎ —")
            self.lbl_icon.setStyleSheet("color: #CBD5E1; font-size: 13px; background: transparent; border: none;")
            return

        snap = self.engine.evaluate(
            score=state.score,
            active_red_flags=state.active_red_flags,
            expression_override=state.expression_override,
            bgm_override=state.bgm_override,
        )
        tier = snap.tier
        expr_idx = snap.expression_index

        self.setStyleSheet(
            f"QFrame#CaseCard {{ background: {tier.card_bg}; border: {border_width} solid {border_color}; border-radius: 6px; }}"
        )
        self.lbl_slot.setStyleSheet(f"color: {tier.card_fg}; background: transparent; border: none;")
        self.lbl_title.setFont(QFont("Microsoft YaHei UI", 10, QFont.Weight.Bold))
        self.lbl_title.setText(state.title or self.case.initial_title)
        self.lbl_title.setStyleSheet(f"color: {tier.card_fg}; background: transparent; border: none;")

        self.lbl_sub.setText(f"{state.summary} ({state.score})")
        self.lbl_sub.setStyleSheet(f"color: {tier.card_fg}; background: transparent; border: none;")

        if state.deceased:
            badge_text = "☠ 抢救无效"
            badge_bg = "#111827"
            badge_fg = "#FFFFFF"
        elif state.completed and state.fatal_mistakes == 0:
            badge_text = "✓ 已化解"
            badge_bg = "#10B981"
            badge_fg = "#FFFFFF"
        else:
            badge_text = state.status_badge
            badge_bg = tier.badge_bg
            badge_fg = tier.badge_fg
        self.lbl_badge.setText(badge_text)
        self.lbl_badge.setStyleSheet(
            f"padding: 1px 6px; border-radius: 4px; background: {badge_bg}; color: {badge_fg}; border: none;"
        )

        self.lbl_icon.setText("")
        self.lbl_icon.setStyleSheet("background: transparent; border: none;")
        self.lbl_icon.setPixmap(self._get_expr_pixmap(expr_idx))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.case.id)
        super().mousePressEvent(event)


class SpectrumBarWidget(QFrame):
    """底部全宽 32 级（2排×16列）表情光谱条，实时青色框选当前危险度。"""

    def __init__(self, engine: SeverityEngine, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.engine = engine
        self._active_index: Optional[int] = None
        self.setObjectName("SpectrumBar")
        self.setStyleSheet(
            "QFrame#SpectrumBar { background: #0B0F17; border-radius: 10px; border: 2px solid #1E293B; }"
        )
        self.setFixedHeight(94)

        grid = QGridLayout(self)
        grid.setContentsMargins(10, 5, 10, 5)
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(4)

        self._cells: Dict[int, QLabel] = {}
        for idx in range(1, engine.expression_count + 1):
            lbl = QLabel()
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFixedSize(40, 38)
            p = engine.get_expression_path(idx)
            pm = QPixmap(str(p))
            if not pm.isNull():
                pm = pm.scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                lbl.setPixmap(pm)
            lbl.setStyleSheet("border: 2px solid transparent; border-radius: 6px; background: transparent;")
            row = (idx - 1) // 16
            col = (idx - 1) % 16
            grid.addWidget(lbl, row, col, alignment=Qt.AlignmentFlag.AlignCenter)
            self._cells[idx] = lbl

    def set_active_expression(self, expr_idx: Optional[int]):
        if self._active_index in self._cells:
            self._cells[self._active_index].setStyleSheet(
                "border: 2px solid transparent; border-radius: 6px; background: transparent;"
            )
        self._active_index = expr_idx
        if expr_idx in self._cells:
            self._cells[expr_idx].setStyleSheet(
                "border: 2.5px solid #00D2D3; border-radius: 6px; background: rgba(0, 210, 211, 0.24);"
            )
