"""自定义 UI 组件：事件卡片（CaseCardWidget）、可换行选项按钮（ChoiceButton）、美化下拉框（StyledComboBox）与 32 级表情光谱条（SpectrumBarWidget）。"""
from __future__ import annotations

import sys
from typing import Dict, Optional

from PySide6.QtCore import QPoint, QPointF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListView,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .glossary import CATEGORY_STYLE, GlossaryEntry, MedicalGlossary
from .models import CaseData, CaseRuntimeState, SeverityEngine



UI_FONT_FAMILY = (
    "PingFang SC"
    if sys.platform == "darwin"
    else ("Microsoft YaHei UI" if sys.platform == "win32" else "Noto Sans CJK SC")
)
MONO_FONT_FAMILY = (
    "Menlo"
    if sys.platform == "darwin"
    else ("Consolas" if sys.platform == "win32" else "Monospace")
)


def ui_font(size_px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    f = QFont(UI_FONT_FAMILY)
    f.setPixelSize(size_px)
    f.setWeight(weight)
    return f


def mono_font(size_px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    f = QFont(MONO_FONT_FAMILY)
    f.setPixelSize(size_px)
    f.setWeight(weight)
    return f


def _scene_subtitle(scene: str) -> str:
    """看板卡片副标题：避免所有卡片都重复显示“综合医院”这类泛化机构名。"""
    parts = [p.strip() for p in (scene or "").split("·") if p.strip()]
    if not parts:
        return scene or ""
    generic_first = ("综合医院", "社区医院", "校医院", "儿童医院", "社区卫生服务中心", "医院")
    if len(parts) >= 2 and parts[0] in generic_first:
        return parts[1]
    return parts[0]


class StyledComboBox(QComboBox):
    """现代圆角下拉框：隐藏原生粗糙箭头，用抗锯齿 QPainter 绘制精致 chevron，并统一跨平台弹层样式。"""

    def __init__(
        self,
        min_width: int = 110,
        max_width: Optional[int] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._hovered = False
        self._popup_open = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(min_width)
        if max_width is not None:
            self.setMaximumWidth(max_width)

        # 使用 QListView 作为弹层视图，确保 macOS / Windows 上 ::item 样式完全一致
        list_view = QListView(self)
        list_view.setMouseTracking(True)
        list_view.setSpacing(2)
        list_view.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.setView(list_view)

        self.setStyleSheet(
            """
            QComboBox {
                background: #FFFFFF;
                color: #0F172A;
                border: 1.5px solid #94A3B8;
                border-radius: 8px;
                padding: 4px 28px 4px 10px;
            }
            QComboBox:hover {
                background: #F8FAFC;
                border-color: #0284C7;
            }
            QComboBox:focus, QComboBox:on {
                background: #FFFFFF;
                border: 1.5px solid #0284C7;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 26px;
                border: none;
                background: transparent;
            }
            QComboBox::down-arrow {
                image: none;
                width: 0px;
                height: 0px;
            }
            QComboBox QAbstractItemView {
                background: #FFFFFF;
                color: #0F172A;
                border: 1.5px solid #CBD5E1;
                border-radius: 8px;
                padding: 4px;
                outline: 0;
                selection-background-color: #E0F2FE;
                selection-color: #0369A1;
            }
            QComboBox QAbstractItemView::item {
                min-height: 28px;
                padding: 4px 10px;
                border-radius: 6px;
                color: #0F172A;
            }
            QComboBox QAbstractItemView::item:hover {
                background: #F1F5F9;
                color: #0F172A;
            }
            QComboBox QAbstractItemView::item:selected {
                background: #E0F2FE;
                color: #0369A1;
            }
            QComboBox QAbstractItemView::item:disabled {
                color: #94A3B8;
            }
            """
        )

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def showPopup(self):
        self._popup_open = True
        self.update()
        super().showPopup()

    def hidePopup(self):
        self._popup_open = False
        self.update()
        super().hidePopup()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = QColor("#0284C7") if (self._hovered or self._popup_open or self.hasFocus()) else QColor("#475569")
        pen = QPen(color, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        cx = self.width() - 15.0
        cy = self.height() / 2.0
        half_w = 4.2
        half_h = 2.4

        path = QPainterPath()
        if self._popup_open:
            path.moveTo(QPointF(cx - half_w, cy + half_h))
            path.lineTo(QPointF(cx, cy - half_h))
            path.lineTo(QPointF(cx + half_w, cy + half_h))
        else:
            path.moveTo(QPointF(cx - half_w, cy - half_h))
            path.lineTo(QPointF(cx, cy + half_h))
            path.lineTo(QPointF(cx + half_w, cy - half_h))
        painter.drawPath(path)
        painter.end()


class WikiTextLabel(QLabel):
    """支持药物/医学名词可点击高亮的富文本标签。
    关键交互保障：点击高亮词条时仅弹出词典卡片并拦截事件，绝不误触发父级 ChoiceButton；
    点击普通文字时透传事件，确保选项按钮点击灵敏无死角。
    """

    termClicked = Signal(str, QPoint)

    def __init__(
        self,
        html_body: str = "",
        glossary: Optional[MedicalGlossary] = None,
        link_color: str = "#0369A1",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._raw_html = html_body
        self._glossary = glossary
        self._link_color = link_color
        self._hovered_href: str = ""
        self._pressed_on_link: bool = False
        self._last_click_pos = QPoint()

        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        self.setOpenExternalLinks(False)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.setMouseTracking(True)

        self.linkHovered.connect(self._on_link_hovered)
        self.linkActivated.connect(self._on_link_activated)
        self._render_html()

    def _render_html(self) -> None:
        if self._glossary is not None:
            rendered = self._glossary.annotate_html(self._raw_html, link_color=self._link_color)
        else:
            rendered = self._raw_html
        self.setText(rendered)

    def set_wiki_html(self, html_body: str, link_color: Optional[str] = None) -> None:
        self._raw_html = html_body
        if link_color is not None:
            self._link_color = link_color
        self._render_html()

    def set_link_color(self, link_color: str) -> None:
        if link_color != self._link_color:
            self._link_color = link_color
            self._render_html()

    def _on_link_hovered(self, href: str) -> None:
        self._hovered_href = href or ""
        if self._hovered_href.startswith("wiki:") and self._glossary is not None:
            tid = self._hovered_href[5:]
            entry = self._glossary.get(tid)
            if entry is not None:
                self.setToolTip(f"📖 点击查看「{entry.term}」（{entry.category}）释义")
                self.setCursor(Qt.CursorShape.PointingHandCursor)
                return
        self.setToolTip("")
        self.unsetCursor()

    def _on_link_activated(self, href: str) -> None:
        if href.startswith("wiki:"):
            self.termClicked.emit(href[5:], self._last_click_pos)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._hovered_href.startswith("wiki:"):
            self._pressed_on_link = True
            self._last_click_pos = event.globalPosition().toPoint()
            super().mousePressEvent(event)
            event.accept()
            return
        self._pressed_on_link = False
        event.ignore()

    def mouseReleaseEvent(self, event):
        if self._pressed_on_link:
            self._pressed_on_link = False
            self._last_click_pos = event.globalPosition().toPoint()
            super().mouseReleaseEvent(event)
            event.accept()
            return
        event.ignore()

    def leaveEvent(self, event):
        self._hovered_href = ""
        self._pressed_on_link = False
        self.setToolTip("")
        super().leaveEvent(event)


class WikiPopover(QFrame):
    """医学词典悬浮卡片：点击药物或专业名词后浮现，支持右上角关闭、Esc 关闭与点击其他词条切换。"""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("WikiPopover")
        self.setFixedWidth(452)
        self.setMaximumHeight(540)
        self.setStyleSheet(
            """
            QFrame#WikiPopover {
                background: #FFFFFF;
                border: 1.5px solid #0284C7;
                border-radius: 12px;
            }
            """
        )

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(15, 23, 42, 68))
        self.setGraphicsEffect(shadow)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 13, 14, 12)
        root.setSpacing(8)

        # 顶栏：分类胶囊 + 词条标题 + 关闭按钮
        header = QHBoxLayout()
        header.setSpacing(8)

        self.lbl_cat = QLabel("💊 药物")
        self.lbl_cat.setFont(ui_font(12, QFont.Weight.Bold))
        self.lbl_cat.setStyleSheet(
            "padding: 2px 8px; border-radius: 6px; background: #E0F2FE; color: #0369A1; border: 1px solid #38BDF8;"
        )

        self.lbl_title = QLabel("词条")
        self.lbl_title.setFont(ui_font(17, QFont.Weight.Black))
        self.lbl_title.setStyleSheet("color: #0F172A; background: transparent; border: none;")
        self.lbl_title.setWordWrap(True)

        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(28, 28)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip("关闭词条卡片（Esc）")
        self.btn_close.setStyleSheet(
            """
            QPushButton {
                background: #F1F5F9;
                color: #475569;
                border: none;
                border-radius: 14px;
                font-size: 13px;
                font-weight: bold;
                padding: 0px;
            }
            QPushButton:hover { background: #E2E8F0; color: #0F172A; }
            """
        )
        self.btn_close.clicked.connect(self.hide)

        header.addWidget(self.lbl_cat, alignment=Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(self.lbl_title, stretch=1)
        header.addWidget(self.btn_close, alignment=Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)

        # 别名行（可选）
        self.lbl_alias = QLabel("")
        self.lbl_alias.setWordWrap(True)
        self.lbl_alias.setFont(ui_font(12))
        self.lbl_alias.setStyleSheet("color: #64748B; background: transparent; border: none;")
        root.addWidget(self.lbl_alias)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background: #E2E8F0; max-height: 1px; border: none;")
        root.addWidget(line)

        # 可滚动正文区（兼容详尽的科普释义，防止长词条被截断）
        self.body_scroll = QScrollArea()
        self.body_scroll.setWidgetResizable(True)
        self.body_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.body_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        body_widget = QWidget()
        body_widget.setStyleSheet("background: transparent;")
        body_lay = QVBoxLayout(body_widget)
        body_lay.setContentsMargins(0, 0, 4, 0)
        body_lay.setSpacing(9)

        # 一句话释义
        self.lbl_summary = QLabel("")
        self.lbl_summary.setWordWrap(True)
        self.lbl_summary.setFont(ui_font(14, QFont.Weight.Bold))
        self.lbl_summary.setStyleSheet("color: #0F172A; background: transparent; border: none;")
        body_lay.addWidget(self.lbl_summary)

        # 作用与机制
        self.lbl_mech = QLabel("")
        self.lbl_mech.setWordWrap(True)
        self.lbl_mech.setFont(ui_font(13))
        self.lbl_mech.setStyleSheet("color: #334155; background: transparent; border: none;")
        body_lay.addWidget(self.lbl_mech)

        # 注意事项高亮卡
        self.caution_box = QFrame()
        self.caution_box.setStyleSheet(
            "QFrame { background: #FFFBEB; border: 1px solid #FDE68A; border-left: 3.5px solid #F59E0B; border-radius: 6px; }"
        )
        cl = QVBoxLayout(self.caution_box)
        cl.setContentsMargins(11, 8, 11, 8)
        self.lbl_caution = QLabel("")
        self.lbl_caution.setWordWrap(True)
        self.lbl_caution.setFont(ui_font(13))
        self.lbl_caution.setStyleSheet("color: #92400E; background: transparent; border: none;")
        cl.addWidget(self.lbl_caution)
        body_lay.addWidget(self.caution_box)

        self.body_scroll.setWidget(body_widget)
        root.addWidget(self.body_scroll, stretch=1)

        # 底部操作提示
        footer = QLabel("点击其他高亮词条可切换 · 按 Esc 或点右上角 ✕ 关闭")
        footer.setFont(ui_font(12))
        footer.setStyleSheet("color: #94A3B8; background: transparent; border: none;")
        root.addWidget(footer)

        self.hide()

    def show_entry(self, entry: GlossaryEntry, global_pos: QPoint) -> None:
        icon, bg, fg, bd = CATEGORY_STYLE.get(
            entry.category, ("📖", "#FEF3C7", "#B45309", "#FBBF24")
        )
        self.lbl_cat.setText(f"{icon} {entry.category}")
        self.lbl_cat.setStyleSheet(
            f"padding: 2px 8px; border-radius: 6px; background: {bg}; color: {fg}; border: 1px solid {bd};"
        )
        self.lbl_title.setText(entry.term)
        if entry.aliases:
            self.lbl_alias.setText("常见别名 / 相关称呼：" + "、".join(entry.aliases))
            self.lbl_alias.show()
        else:
            self.lbl_alias.hide()

        self.lbl_summary.setText(entry.summary)
        self.lbl_mech.setText(entry.mechanism)
        self.lbl_caution.setText(f"⚠ 临床注意：{entry.caution}")

        self.adjustSize()
        host = self.parentWidget()
        if host is not None:
            local = host.mapFromGlobal(global_pos)
            margin = 16
            x = local.x() + 14
            y = local.y() + 16
            max_x = max(margin, host.width() - self.width() - margin)
            max_y = max(margin, host.height() - self.height() - margin)
            if x > max_x:
                x = max(margin, local.x() - self.width() - 14)
            if y > max_y:
                y = max(margin, local.y() - self.height() - 16)
            x = max(margin, min(x, max_x))
            y = max(margin, min(y, max_y))
            self.move(x, y)
        self.raise_()
        self.show()


class ChoiceButton(QFrame):
    """支持多行自动换行与选项内词条点击的美观决策按钮，解决 QPushButton 长文本截断问题。"""

    clicked = Signal()
    termClicked = Signal(str, QPoint)

    def __init__(
        self,
        prefix: str,
        text: str,
        glossary: Optional[MedicalGlossary] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setObjectName("ChoiceBtn")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self._hovered = False
        self._pressed = False
        self._glossary = glossary
        self._apply_style()

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 11, 14, 11)
        lay.setSpacing(11)

        self.lbl_prefix = QLabel(prefix)
        self.lbl_prefix.setFixedSize(28, 28)
        self.lbl_prefix.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_prefix.setFont(ui_font(14, QFont.Weight.Black))
        self.lbl_prefix.setStyleSheet(
            "background: #0F172A; color: #FFFFFF; border-radius: 14px; border: none;"
        )

        import html as _html
        raw_html = _html.escape(text, quote=False).replace("\n", "<br>")
        self.lbl_text = WikiTextLabel(raw_html, glossary=glossary, link_color="#0369A1")
        self.lbl_text.setFont(ui_font(14))
        self.lbl_text.setStyleSheet("color: #0F172A; background: transparent; border: none;")
        self.lbl_text.termClicked.connect(self.termClicked.emit)

        lay.addWidget(self.lbl_prefix, alignment=Qt.AlignmentFlag.AlignTop)
        lay.addWidget(self.lbl_text, stretch=1)

    def _apply_style(self):
        if self._pressed:
            self.setStyleSheet(
                "QFrame#ChoiceBtn { background: #020617; border: 2px solid #06B6D4; border-radius: 10px; }"
            )
            if hasattr(self, "lbl_text"):
                self.lbl_text.setStyleSheet("color: #F8FAFC; background: transparent; border: none;")
                self.lbl_text.set_link_color("#38BDF8")
                self.lbl_prefix.setStyleSheet(
                    "background: #06B6D4; color: #020617; border-radius: 14px; border: none;"
                )
        elif self._hovered:
            self.setStyleSheet(
                "QFrame#ChoiceBtn { background: #0F172A; border: 2px solid #00D2D3; border-radius: 10px; }"
            )
            if hasattr(self, "lbl_text"):
                self.lbl_text.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")
                self.lbl_text.set_link_color("#38BDF8")
                self.lbl_prefix.setStyleSheet(
                    "background: #00D2D3; color: #0F172A; border-radius: 14px; border: none;"
                )
        else:
            self.setStyleSheet(
                "QFrame#ChoiceBtn { background: #FFFFFF; border: 1.5px solid #475569; border-radius: 10px; }"
            )
            if hasattr(self, "lbl_text"):
                self.lbl_text.setStyleSheet("color: #0F172A; background: transparent; border: none;")
                self.lbl_text.set_link_color("#0369A1")
                self.lbl_prefix.setStyleSheet(
                    "background: #0F172A; color: #FFFFFF; border-radius: 14px; border: none;"
                )

    def enterEvent(self, event):
        self._hovered = True
        self._apply_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._pressed = False
        self._apply_style()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self._apply_style()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        was_pressed = self._pressed
        self._pressed = False
        self._apply_style()
        if was_pressed and event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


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
        self.setMinimumSize(160, 156)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(3)

        # 顶行：编号 + 状态徽章
        top = QHBoxLayout()
        top.setSpacing(4)
        self.lbl_slot = QLabel(case.slot_label)
        self.lbl_slot.setFont(ui_font(13, QFont.Weight.Bold))
        self.lbl_slot.setStyleSheet("border: none; background: transparent;")

        self.lbl_badge = QLabel("待来电")
        self.lbl_badge.setFont(ui_font(12, QFont.Weight.Bold))
        self.lbl_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        top.addWidget(self.lbl_slot)
        top.addStretch(1)
        top.addWidget(self.lbl_badge)
        layout.addLayout(top)

        # 标题与副标题
        self.lbl_title = QLabel("?")
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_title.setWordWrap(True)
        self.lbl_title.setFont(ui_font(14, QFont.Weight.Bold))

        self.lbl_sub = QLabel(_scene_subtitle(case.scene))
        self.lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_sub.setWordWrap(True)
        self.lbl_sub.setFont(ui_font(12))

        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_sub)

        # 中央表情图标或占位符
        self.lbl_icon = QLabel()
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setMinimumHeight(60)
        layout.addWidget(self.lbl_icon, stretch=1)

        self._pixmap_cache: Dict[int, QPixmap] = {}
        self._path_pixmap_cache: Dict[str, QPixmap] = {}

    def _get_expr_pixmap(self, expr_idx: int) -> QPixmap:
        if expr_idx not in self._pixmap_cache:
            p = self.engine.get_expression_path(expr_idx)
            pm = QPixmap(str(p))
            if not pm.isNull():
                pm = pm.scaled(58, 58, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self._pixmap_cache[expr_idx] = pm
        return self._pixmap_cache[expr_idx]

    def _get_path_pixmap(self, path_str: str) -> QPixmap:
        if path_str not in self._path_pixmap_cache:
            pm = QPixmap(path_str)
            if not pm.isNull():
                pm = pm.scaled(58, 58, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self._path_pixmap_cache[path_str] = pm
        return self._path_pixmap_cache[path_str]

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
            self.lbl_title.setFont(ui_font(24, QFont.Weight.Bold))
            self.lbl_title.setStyleSheet("color: #64748B; background: transparent; border: none;")
            self.lbl_sub.setText(self.case.scene.split("·")[0].strip())
            self.lbl_sub.setStyleSheet("color: #64748B; background: transparent; border: none;")
            self.lbl_icon.clear()
            self.lbl_icon.setText("— ☎ —")
            self.lbl_icon.setStyleSheet("color: #CBD5E1; font-size: 14px; background: transparent; border: none;")
            return

        snap = self.engine.evaluate(
            score=state.display_score(len(self.case.stages)),
            active_red_flags=state.active_red_flags,
            expression_override=state.expression_override,
            bgm_override=state.bgm_override,
            outcome_key=state.outcome_key,
        )
        tier = snap.tier
        outcome = snap.outcome
        expr_idx = snap.expression_index

        card_bg = outcome.card_bg if outcome else tier.card_bg
        card_fg = outcome.card_fg if outcome else tier.card_fg
        # 展示层可以为了警示而抬高“显示危险度”，但副标题始终显示真实累计分。
        score_text = snap.score_display if outcome is not None else str(state.score)

        self.setStyleSheet(
            f"QFrame#CaseCard {{ background: {card_bg}; border: {border_width} solid {border_color}; border-radius: 6px; }}"
        )
        self.lbl_slot.setStyleSheet(f"color: {card_fg}; background: transparent; border: none;")
        self.lbl_title.setFont(ui_font(14, QFont.Weight.Bold))
        self.lbl_title.setText(state.title or self.case.initial_title)
        self.lbl_title.setStyleSheet(f"color: {card_fg}; background: transparent; border: none;")

        self.lbl_sub.setText(f"{state.summary} ({score_text})")
        self.lbl_sub.setStyleSheet(f"color: {card_fg}; background: transparent; border: none;")

        if state.deceased:
            badge_text = "☠ 抢救无效"
            badge_bg = "#111827"
            badge_fg = "#FFFFFF"
        elif outcome is not None:
            badge_text = outcome.badge_text
            badge_bg = outcome.badge_bg
            badge_fg = outcome.badge_fg
        elif state.completed and state.is_perfect_resolution(len(self.case.stages)):
            badge_text = "✓ 已化解"
            badge_bg = "#10B981"
            badge_fg = "#FFFFFF"
        elif state.completed and state.fatal_mistakes > 0:
            badge_text = "⚠ 带险脱险"
            badge_bg = "#B91C1C"
            badge_fg = "#FFFFFF"
        elif state.completed:
            badge_text = "⚠ 次优脱险"
            badge_bg = "#D97706"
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
        if outcome is not None:
            self.lbl_icon.setPixmap(self._get_path_pixmap(str(snap.expression_path)))
        else:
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
