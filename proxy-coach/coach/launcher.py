"""Мини-лаунчер PROXY//COACH и управление сессией подсказчика."""
from __future__ import annotations

import math
import sys
import time

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QKeyEvent, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QScrollArea, QSlider, QSpinBox, QStackedWidget, QVBoxLayout, QWidget,
)

from . import theme as T
from .capture import CaptureThread, DemoSimulator, list_monitors, monitor_geometry
from .config import Config
from .keys import KeyWatcher
from .overlay import OverlayWindow
from .rotation import RotationEngine

VERSION = "1.1"

def build_qss() -> str:
    """Стили собираются после создания QApplication (нужны установленные шрифты)."""
    return f"""
* {{ color: {T.TEXT.name()}; font-family: "{T.family('body')}"; font-size: 13px; }}
QDialog {{ background: {T.BG.name()}; }}
QLabel#h2 {{ font-family: "{T.family('display')}"; font-size: 22px; font-weight: 900; color: {T.YELLOW.name()}; }}
QLabel#h3 {{ font-family: "{T.family('display')}"; font-size: 15px; font-weight: 800; }}
QLabel#muted {{ color: {T.MUTED.name()}; }}
QLabel#mono {{ font-family: "{T.family('mono')}"; font-size: 12px; color: {T.TEXT.name()};
              background: {T.PANEL.name()}; border: 1px solid {T.LINE.name()}; padding: 10px; }}
QPushButton {{ background: {T.PANEL.name()}; border: 1px solid {T.LINE.name()}; padding: 8px 14px;
              font-weight: 600; }}
QPushButton:hover {{ border-color: {T.YELLOW.name()}; color: {T.YELLOW.name()}; }}
QPushButton:checked {{ background: {T.YELLOW.name()}; color: {T.BG.name()}; }}
QPushButton#accent {{ background: {T.YELLOW.name()}; color: {T.BG.name()}; border: none; font-weight: 800; }}
QPushButton#accent:hover {{ background: #ffe34d; color: {T.BG.name()}; }}
QListWidget {{ background: {T.PANEL.name()}; border: 1px solid {T.LINE.name()}; outline: none; }}
QListWidget::item {{ padding: 8px; }}
QListWidget::item:selected {{ background: {T.YELLOW.name()}; color: {T.BG.name()}; }}
QLineEdit, QSpinBox, QComboBox {{ background: {T.PANEL.name()}; border: 1px solid {T.LINE.name()};
              padding: 6px 8px; selection-background-color: {T.YELLOW.name()}; selection-color: {T.BG.name()}; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {T.YELLOW.name()}; }}
QComboBox QAbstractItemView {{ background: {T.PANEL.name()}; selection-background-color: {T.YELLOW.name()};
              selection-color: {T.BG.name()}; }}
QCheckBox {{ spacing: 10px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {T.LINE.name()}; background: {T.PANEL.name()}; }}
QCheckBox::indicator:checked {{ background: {T.YELLOW.name()}; border-color: {T.YELLOW.name()}; }}
QSlider::groove:horizontal {{ height: 4px; background: {T.LINE.name()}; }}
QSlider::sub-page:horizontal {{ background: {T.YELLOW.name()}; }}
QSlider::handle:horizontal {{ width: 12px; margin: -6px 0; background: {T.TEXT.name()}; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QWidget#page {{ background: transparent; }}
QScrollBar:vertical {{ width: 6px; background: transparent; }}
QScrollBar::handle:vertical {{ background: {T.LINE.name()}; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
"""


# ====================================================================== виджеты
class TitleBar(QWidget):
    def __init__(self, win: QWidget):
        super().__init__(win)
        self.win = win
        self.setFixedHeight(44)
        self._drag = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 0, 8, 0)
        lay.addStretch(1)
        for txt, slot in (("—", win.showMinimized), ("✕", win.close)):
            b = QPushButton(txt)
            b.setFixedSize(40, 30)
            b.setStyleSheet("QPushButton{background:transparent;border:none;font-size:15px;color:#8a8a9c}"
                            "QPushButton:hover{color:#ffd400}")
            b.clicked.connect(slot)
            lay.addWidget(b)

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillPath(T.slanted_rect(QRectF(18, 12, 28, 20), 6), T.YELLOW)
        p.setPen(T.BG)
        p.setFont(T.font(12, "display", QFont.Weight.Black))
        p.drawText(QRectF(18, 12, 28, 20), Qt.AlignmentFlag.AlignCenter, "P/")
        p.setPen(T.TEXT)
        p.setFont(T.font(13, "display", QFont.Weight.Bold))
        p.drawText(QRectF(56, 0, 300, 44), Qt.AlignmentFlag.AlignVCenter, "PROXY//COACH")
        p.setPen(T.MUTED)
        p.setFont(T.font(11, "mono"))
        p.drawText(QRectF(176, 0, 300, 44), Qt.AlignmentFlag.AlignVCenter, f"v{VERSION} · rotation assistant")

    def mousePressEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton:
            handle = self.win.windowHandle()
            if handle and handle.startSystemMove():
                return
            self._drag = e.globalPosition().toPoint() - self.win.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):  # noqa: N802
        if self._drag is not None:
            self.win.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e):  # noqa: N802
        self._drag = None


class NavButton(QPushButton):
    def __init__(self, idx: int, title: str, sub: str):
        super().__init__()
        self.idx, self.title, self.sub = idx, title, sub
        self.setCheckable(True)
        self.setFixedHeight(58)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hover = 0.0
        self.anim = QVariantAnimation(self, duration=160, easingCurve=QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._set_hover)

    def _set_hover(self, v):
        self._hover = float(v)
        self.update()

    def enterEvent(self, e):  # noqa: N802
        self.anim.stop()
        self.anim.setStartValue(self._hover)
        self.anim.setEndValue(1.0)
        self.anim.start()

    def leaveEvent(self, e):  # noqa: N802
        self.anim.stop()
        self.anim.setStartValue(self._hover)
        self.anim.setEndValue(0.0)
        self.anim.start()

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(4 + 6 * self._hover, 4, -4, -4)
        on = self.isChecked()
        if on:
            p.fillPath(T.slanted_rect(r, 12), T.YELLOW)
        elif self._hover > 0:
            p.fillPath(T.slanted_rect(r, 12), T.with_alpha(T.WHITE, 0.05 * self._hover))
        fg = T.BG if on else T.TEXT
        p.setPen(T.with_alpha(fg, 0.55) if on else T.MUTED)
        p.setFont(T.font(11, "mono", QFont.Weight.Bold))
        p.drawText(r.adjusted(18, 8, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, f"0{self.idx + 1}")
        p.setPen(fg)
        p.setFont(T.font(16, "display", QFont.Weight.Black, italic=True))
        p.drawText(r.adjusted(46, 5, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, self.title)
        p.setPen(T.with_alpha(fg, 0.6) if on else T.MUTED)
        p.setFont(T.font(11, "body"))
        p.drawText(r.adjusted(46, 0, 0, -8), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, self.sub)


class BigButton(QPushButton):
    """Жирная скошенная кнопка с пульсацией."""

    def __init__(self, text: str, tone: QColor = T.YELLOW, pulse: bool = True, w: int = 230, h: int = 62):
        super().__init__(text)
        self.tone, self.pulse = tone, pulse
        self.setFixedSize(w, h)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._t0 = time.monotonic()
        self._hover = False
        if pulse:
            tm = QTimer(self)
            tm.timeout.connect(self.update)
            tm.start(33)

    def enterEvent(self, e):  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, e):  # noqa: N802
        self._hover = False
        self.update()

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = time.monotonic() - self._t0
        r = QRectF(self.rect()).adjusted(8, 8, -8, -8)
        filled = self.tone != T.PANEL
        if self.pulse and self.isEnabled():
            k = 0.5 + 0.5 * math.sin(t * 3.2)
            p.fillPath(T.slanted_rect(r.adjusted(-6 * k, -6 * k, 6 * k, 6 * k), 18), T.with_alpha(self.tone, 0.18 + 0.12 * k))
        path = T.slanted_rect(r, 16)
        if filled:
            p.fillPath(path, self.tone if self.isEnabled() else T.LINE)
            if self._hover:
                p.fillPath(path, T.with_alpha(T.WHITE, 0.18))
            T.draw_hazard_stripes(p, QRectF(r.right() - 46, r.top(), 46, r.height()), T.with_alpha(T.BG, 0.25), 7, t * 30)
            p.setPen(T.BG)
        else:
            p.fillPath(path, T.PANEL)
            p.setPen(QPen(T.YELLOW if self._hover else T.LINE, 1.5))
            p.drawPath(path)
            p.setPen(T.YELLOW if self._hover else T.TEXT)
        p.setFont(T.font(20, "display", QFont.Weight.Black, italic=True))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, self.text())


class StatusChip(QWidget):
    def __init__(self, label: str):
        super().__init__()
        self.label, self.value, self.tone = label, "—", T.MUTED
        self.setFixedHeight(46)
        self.setMinimumWidth(160)

    def set(self, value: str, tone: QColor) -> None:
        self.value, self.tone = value, tone
        self.update()

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.fillPath(T.cut_corner_rect(r, 10), T.with_alpha(T.PANEL, 0.9))
        p.fillRect(QRectF(r.left(), r.top() + 10, 3, r.height() - 20), self.tone)
        p.setPen(T.MUTED)
        p.setFont(T.font(10, "mono", QFont.Weight.Bold))
        p.drawText(r.adjusted(14, 6, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, self.label.upper())
        p.setPen(self.tone if self.tone != T.MUTED else T.TEXT)
        p.setFont(T.font(14, "display", QFont.Weight.Bold))
        p.drawText(r.adjusted(14, 0, -6, -6), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, self.value)


class CharacterCard(QWidget):
    def __init__(self, key: str, slot: int):
        super().__init__()
        self.key, self.slot = key, slot
        self.c = T.CHARACTERS[key]
        self.setMinimumSize(250, 330)
        self._hover = 0.0
        self.anim = QVariantAnimation(self, duration=220, easingCurve=QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._set)

    def _set(self, v):
        self._hover = float(v)
        self.update()

    def enterEvent(self, e):  # noqa: N802
        self.anim.stop()
        self.anim.setStartValue(self._hover)
        self.anim.setEndValue(1.0)
        self.anim.start()

    def leaveEvent(self, e):  # noqa: N802
        self.anim.stop()
        self.anim.setStartValue(self._hover)
        self.anim.setEndValue(0.0)
        self.anim.start()

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c1, c2 = self.c["accent"], self.c["accent2"]
        lift = 8 * self._hover
        r = QRectF(self.rect()).adjusted(10, 14 - lift, -10, -22 - lift)
        sl = 34
        body = T.slanted_rect(r, sl)

        p.fillPath(body.translated(0, 10 + lift), T.with_alpha(QColor("#000000"), 0.5))
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, c1.darker(260))
        g.setColorAt(0.55, c1.darker(420))
        g.setColorAt(1, T.BG)
        p.fillPath(body, g)

        p.save()
        p.setClipPath(body)
        # гигантская буква-водяной знак
        p.setPen(T.with_alpha(c1, 0.16 + 0.08 * self._hover))
        p.setFont(T.font(260, "display", QFont.Weight.Black, italic=True))
        p.drawText(r.adjusted(40, -40, 0, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, self.c["full"][0])
        # «ореол» за силуэтом
        rg = QRadialGradient(QPointF(r.center().x() + 20, r.top() + r.height() * 0.38), r.width() * 0.6)
        rg.setColorAt(0, T.with_alpha(c2, 0.35))
        rg.setColorAt(1, T.with_alpha(c2, 0.0))
        p.fillRect(r, rg)
        # полутон-точки
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(T.with_alpha(T.WHITE, 0.05))
        step = 11
        y = r.top()
        while y < r.bottom():
            x = r.left() + (step / 2 if int(y / step) % 2 else 0)
            while x < r.right():
                p.drawEllipse(QPointF(x, y), 1.3, 1.3)
                x += step
            y += step
        T.draw_hazard_stripes(p, QRectF(r.left(), r.top(), r.width(), 10), T.with_alpha(c1, 0.8), 8)
        p.restore()

        p.setPen(QPen(T.with_alpha(c1, 0.55 + 0.45 * self._hover), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(body)

        # номер слота
        sr = QRectF(r.left() + sl + 6, r.top() + 22, 54, 26)
        p.fillPath(T.slanted_rect(sr, 8), c1)
        p.setPen(T.BG)
        p.setFont(T.font(13, "mono", QFont.Weight.Black))
        p.drawText(sr, Qt.AlignmentFlag.AlignCenter, f"#{self.slot}")

        # имя + роль
        nx = r.left() + 18
        p.setPen(T.WHITE)
        p.setFont(T.font(30, "display", QFont.Weight.Black, italic=True))
        p.drawText(QRectF(nx, r.bottom() - 170, r.width() - 20, 40), Qt.AlignmentFlag.AlignLeft, self.c["name"])
        p.setPen(c1.lighter(120))
        p.setFont(T.font(13, "display", QFont.Weight.Bold))
        p.drawText(QRectF(nx, r.bottom() - 128, r.width(), 22), Qt.AlignmentFlag.AlignLeft, self.c["role"].upper())
        # билд
        p.setFont(T.font(12, "mono", QFont.Weight.Bold))
        bw = p.fontMetrics().horizontalAdvance(self.c["build"]) + 26
        br = QRectF(nx, r.bottom() - 100, bw, 24)
        p.fillPath(T.slanted_rect(br, 6), T.with_alpha(T.WHITE, 0.10))
        p.setPen(T.TEXT)
        p.drawText(br, Qt.AlignmentFlag.AlignCenter, self.c["build"])
        # подсказка
        p.setPen(T.with_alpha(T.TEXT, 0.78))
        p.setFont(T.font(12, "body"))
        p.drawText(QRectF(nx, r.bottom() - 68, r.width() - sl - 30, 64),
                   Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignTop, self.c["tip"])


class StepCard(QWidget):
    def __init__(self, idx: str, title: str, when: str, text: str, tone: QColor):
        super().__init__()
        self.idx, self.title, self.when, self.text, self.tone = idx, title, when, text, tone
        self.setMinimumHeight(86)

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 4, -2, -4)
        p.fillPath(T.cut_corner_rect(r, 14), T.with_alpha(T.PANEL, 0.92))
        nr = QRectF(r.left(), r.top(), 74, r.height())
        p.fillPath(T.cut_corner_rect(nr, 14), self.tone)
        p.setPen(T.BG)
        p.setFont(T.font(34, "display", QFont.Weight.Black, italic=True))
        p.drawText(nr, Qt.AlignmentFlag.AlignCenter, f"{self.idx}")
        p.setPen(T.TEXT)
        p.setFont(T.font(17, "display", QFont.Weight.Black, italic=True))
        p.drawText(r.adjusted(94, 12, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, self.title)
        p.setPen(self.tone)
        p.setFont(T.font(11, "mono", QFont.Weight.Bold))
        p.drawText(r.adjusted(0, 14, -16, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, self.when.upper())
        p.setPen(T.with_alpha(T.TEXT, 0.75))
        p.setFont(T.font(12.5, "body"))
        p.drawText(r.adjusted(94, 40, -16, -6), Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignTop, self.text)


class KeyEdit(QLineEdit):
    """Поле бинда: кликни и нажми клавишу."""

    changed = Signal(str)

    def __init__(self, value: str):
        super().__init__(value.upper())
        self.setReadOnly(True)
        self.setFixedWidth(120)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def keyPressEvent(self, e: QKeyEvent):  # noqa: N802
        k = e.key()
        name = None
        if Qt.Key.Key_F1.value <= k <= Qt.Key.Key_F24.value:
            name = f"f{k - Qt.Key.Key_F1.value + 1}"
        elif Qt.Key.Key_A.value <= k <= Qt.Key.Key_Z.value or Qt.Key.Key_0.value <= k <= Qt.Key.Key_9.value:
            name = chr(k).lower()
        elif k == Qt.Key.Key_Space.value:
            name = "space"
        elif k == Qt.Key.Key_Tab.value:
            name = "tab"
        if name:
            self.setText(name.upper())
            self.changed.emit(name)
            self.clearFocus()


# ====================================================================== окно
class Launcher(QWidget):
    def __init__(self, cfg: Config):
        super().__init__(None)
        self.cfg = cfg
        self.setWindowTitle("PROXY//COACH")
        self.setWindowIcon(T.app_icon())
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(1240, 760)
        self.qss = build_qss()
        self.setStyleSheet(self.qss)

        self.session_mode: str | None = None  # None | 'live' | 'demo'
        self.overlay: OverlayWindow | None = None
        self.capture: CaptureThread | None = None
        self.demo: DemoSimulator | None = None
        self.engine: RotationEngine | None = None
        self.sfx = T.Sfx(float(cfg.overlay["volume"]), bool(cfg.overlay["sound"]))
        self._heard: set[tuple[str, float]] = set()
        self._last_fps = 0.0

        self.keys = KeyWatcher(self)
        self.keys.pressed.connect(self._on_key)
        self.keys.unavailable.connect(lambda msg: self.chip_keys.set("недоступна", T.RED))
        self._keys_on = False

        self._t0 = time.monotonic()
        self._build()
        self._fade_in()

        self.bg_timer = QTimer(self)
        self.bg_timer.timeout.connect(self.update)
        self.bg_timer.start(40)
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self._poll_status)
        self.status_timer.start(1500)
        self._poll_status()
        if cfg["listen_keyboard"]:
            self._ensure_keys()

    # ------------------------------------------------------------- разметка
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(0)
        root.addWidget(TitleBar(self))

        body = QHBoxLayout()
        body.setContentsMargins(18, 6, 22, 18)
        body.setSpacing(22)
        root.addLayout(body, 1)

        # навигация
        nav = QVBoxLayout()
        nav.setSpacing(4)
        self.pages = QStackedWidget()
        self.nav_buttons: list[NavButton] = []
        items = [("КОМАНДА", "кто есть кто", self._page_team()),
                 ("РОТАЦИЯ", "что жать и когда", self._page_rotation()),
                 ("КАЛИБРОВКА", "настроить под экран", self._page_calibration()),
                 ("НАСТРОЙКИ", "бинды, звук, оверлей", self._page_settings())]
        for i, (title, sub, page) in enumerate(items):
            b = NavButton(i, title, sub)
            b.clicked.connect(lambda _=False, k=i: self._go(k))
            nav.addWidget(b)
            self.nav_buttons.append(b)
            self.pages.addWidget(page)
        nav.addStretch(1)
        safe = QLabel("✓ только смотрит на экран\n✓ ничего не нажимает за тебя\n✓ не трогает файлы и память игры")
        safe.setObjectName("muted")
        safe.setStyleSheet("color:#22d3c5; font-size:11px; line-height:150%;")
        nav.addWidget(safe)
        navw = QWidget()
        navw.setLayout(nav)
        navw.setFixedWidth(230)
        body.addWidget(navw)

        # правая часть: hero + страницы
        right = QVBoxLayout()
        right.setSpacing(16)
        right.addWidget(self._hero())
        right.addWidget(self.pages, 1)
        body.addLayout(right, 1)
        self._go(0)

    def _hero(self) -> QWidget:
        w = QWidget()
        w.setFixedHeight(190)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(18)

        left = QVBoxLayout()
        left.setSpacing(2)
        self.hero_title = HeroTitle()
        left.addWidget(self.hero_title)
        chips = QHBoxLayout()
        chips.setSpacing(10)
        self.chip_game = StatusChip("Игра")
        self.chip_overlay = StatusChip("Оверлей")
        self.chip_keys = StatusChip("Клавиатура")
        self.chip_fps = StatusChip("Захват")
        for c in (self.chip_game, self.chip_overlay, self.chip_keys, self.chip_fps):
            chips.addWidget(c)
        left.addLayout(chips)
        lay.addLayout(left, 1)

        btns = QVBoxLayout()
        btns.setSpacing(4)
        self.btn_start = BigButton("ЗАПУСК")
        self.btn_start.clicked.connect(self._toggle_live)
        self.btn_demo = BigButton("ДЕМО-БОЙ", T.PANEL, pulse=False, h=56)
        self.btn_demo.clicked.connect(self._toggle_demo)
        btns.addStretch(1)
        btns.addWidget(self.btn_start)
        btns.addWidget(self.btn_demo)
        btns.addStretch(1)
        lay.addLayout(btns)
        return w

    def _page_team(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        cards = QHBoxLayout()
        cards.setSpacing(6)
        for i, key in enumerate(self.cfg["team"], 1):
            cards.addWidget(CharacterCard(key, i))
        lay.addLayout(cards, 1)
        note = QLabel("Порядок в отряде: Исюань → Фуфу → Люсия. Исюань почти всё время на поле, "
                      "Фуфу и Люсия забегают на EX и уходят. Бангбу — любой, который тебе нравится.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        lay.addWidget(note)
        return w

    def _page_rotation(self) -> QWidget:
        inner = QWidget()
        inner.setObjectName("page")
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(4)
        steps = [
            ("Люсия: EX-спешл", "начало боя",
             "Вешает бафф примерно на 25 секунд. Подсказчик показывает таймер слева: кольцо краснеет, когда пора обновить.", T.TEAL),
            ("Фуфу: EX-спешл", "сразу после",
             "Быстро переключись на Фуфу и кинь EX: она помогает набивать оглушение и баффает Исюань.", T.ORANGE),
            ("Исюань: копим стан", "основное время",
             "Обычные атаки, её спешлы, уклонения. Шкала у неё своя, не энергия. Полоса DAZE снизу показывает, сколько осталось до стана.", T.YELLOW),
            ("Рефреш перед станом", "daze ≥ 75%",
             "Люсия EX → Фуфу EX → назад на Исюань. Так все баффы свежие ровно к стану.", T.YELLOW),
            ("Стан: цепочка → ульта", "враг оглушён",
             "Цепочка атак, последний — Исюань. Потом её ульта: это главный момент урона во всей ротации.", T.RED),
            ("SWITCH! на жёлтой вспышке", "всегда",
             "Враг вспыхнул жёлтым — жми переключение: быстрая помощь и парирование. Даёт и урон, и стан, это важнее точной ротации.", T.YELLOW),
        ]
        for i, (title, when, text, tone) in enumerate(steps, 1):
            lay.addWidget(StepCard(str(i) if i < 6 else "!", title, when, text, tone))
        lay.addStretch(1)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setWidget(inner)
        sc.viewport().setAutoFillBackground(False)
        inner.setAutoFillBackground(False)
        return sc

    def _page_calibration(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        h = QLabel("ПОДГОНКА ПОД ТВОЙ ЭКРАН")
        h.setObjectName("h2")
        lay.addWidget(h)
        txt = QLabel(
            "Подсказчик ищет на экране пять областей: HP врага (понять, что идёт бой), полосу оглушения, "
            "жёлтую вспышку, иконку ульты и портрет активного персонажа. Стартовая разметка сделана под "
            "2560×1080, но HUD у всех чуть разный, поэтому один раз стоит откалибровать.\n\n"
            "1. Игра в режиме «окно без рамки» (в полноэкранном режиме оверлей не виден).\n"
            "2. Зайди в VR-тренировку против босса.\n"
            "3. Открой калибровщик → «Скрин через 3 с» → вернись в игру.\n"
            "4. Обведи области и возьми пипеткой цвета полос. Запомни портреты всех трёх персонажей.\n"
            "5. Проверь в бою с debug-рамками (клавиша F10): цифры у рамок должны меняться.")
        txt.setWordWrap(True)
        txt.setObjectName("muted")
        lay.addWidget(txt)
        row = QHBoxLayout()
        b = BigButton("КАЛИБРОВЩИК", T.YELLOW, pulse=False, w=260, h=58)
        b.clicked.connect(self._open_calibrator)
        row.addWidget(b)
        self.b_debug = BigButton("DEBUG-РАМКИ", T.PANEL, pulse=False, w=240, h=58)
        self.b_debug.clicked.connect(self._toggle_debug)
        row.addWidget(self.b_debug)
        row.addStretch(1)
        lay.addLayout(row)
        self.calib_info = QLabel("")
        self.calib_info.setObjectName("mono")
        lay.addWidget(self.calib_info)
        lay.addStretch(1)
        self._update_calib_info()
        return w

    def _page_settings(self) -> QWidget:
        inner = QWidget()
        inner.setObjectName("page")
        grid = QGridLayout(inner)
        grid.setContentsMargins(0, 0, 8, 0)
        grid.setHorizontalSpacing(30)
        grid.setVerticalSpacing(10)
        ov = self.cfg.overlay

        # --- колонка 1: оверлей ---
        f1 = QFormLayout()
        f1.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.cb_monitor = QComboBox()
        try:
            mons = list_monitors()
        except Exception:  # noqa: BLE001
            mons = [(0, 0, 0, 0), (0, 0, 2560, 1080)]
        for i in range(1, len(mons)):
            self.cb_monitor.addItem(f"Монитор {i}: {mons[i][2]}×{mons[i][3]}", i)
        self.cb_monitor.setCurrentIndex(max(0, int(self.cfg["monitor"]) - 1))
        self.cb_monitor.currentIndexChanged.connect(lambda _: self._set(("monitor",), self.cb_monitor.currentData()))
        f1.addRow("Экран игры", self.cb_monitor)

        sp_fps = QSpinBox()
        sp_fps.setRange(10, 60)
        sp_fps.setValue(int(self.cfg["fps"]))
        sp_fps.valueChanged.connect(lambda v: self._set(("fps",), v))
        f1.addRow("Частота анализа, к/с", sp_fps)

        f1.addRow("Прозрачность", self._slider(30, 100, int(ov["opacity"] * 100), lambda v: self._set(("overlay", "opacity"), v / 100)))
        f1.addRow("Размер", self._slider(60, 160, int(ov["scale"] * 100), lambda v: self._set(("overlay", "scale"), v / 100)))
        snd = QCheckBox("Звуковые пинги")
        snd.setChecked(bool(ov["sound"]))
        snd.toggled.connect(self._set_sound)
        f1.addRow("", snd)
        f1.addRow("Громкость", self._slider(0, 100, int(ov["volume"] * 100), self._set_volume))
        grid.addWidget(self._section("ОВЕРЛЕЙ", f1), 0, 0)

        # --- колонка 2: подсказки + бинды ---
        hints = QVBoxLayout()
        labels = {"parry": "SWITCH на жёлтой вспышке", "lucia": "Таймер баффа Люсии", "prestun": "Рефреш перед станом",
                  "stun": "Цепочка в стане", "ult": "Ульта Исюань в стане", "opener": "Подсказка в начале боя"}
        for k, txt in labels.items():
            cb = QCheckBox(txt)
            cb.setChecked(bool(ov["hints"].get(k, True)))
            cb.toggled.connect(lambda v, kk=k: self._set(("overlay", "hints", kk), v))
            hints.addWidget(cb)
        grid.addWidget(self._section("ПОДСКАЗКИ", hints), 0, 1)

        f2 = QFormLayout()
        names = {"ex_special": "EX-спешл в игре", "manual_lucia_ex": "«Я прожал Люсию EX»",
                 "toggle_overlay": "Показать/скрыть оверлей", "toggle_debug": "Debug-рамки"}
        for k, txt in names.items():
            ke = KeyEdit(self.cfg.keys[k])
            ke.changed.connect(lambda v, kk=k: self._set(("keys", kk), v))
            f2.addRow(txt, ke)
        lk = QCheckBox("Слушать клавиатуру (только чтение)")
        lk.setChecked(bool(self.cfg["listen_keyboard"]))
        lk.toggled.connect(self._set_listen)
        f2.addRow("", lk)
        grid.addWidget(self._section("КЛАВИШИ", f2), 1, 0)

        about = QLabel(
            "Таймер Люсии запускается, когда на поле Люсия (её портрет узнан после калибровки) и ты жмёшь "
            "клавишу EX. Если портреты не откалиброваны — жми «Я прожал Люсию EX» после её EX.\n\n"
            "Все настройки сохраняются автоматически в config/user.json рядом с программой.")
        about.setWordWrap(True)
        about.setObjectName("muted")
        about.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(self._section("КАК ЭТО РАБОТАЕТ", about), 1, 1)
        grid.setRowStretch(2, 1)

        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setWidget(inner)
        return sc

    def _section(self, title: str, content) -> QWidget:
        w = Panel(title)
        lay = QVBoxLayout(w)
        lay.setContentsMargins(18, 40, 18, 16)
        if isinstance(content, QWidget):
            lay.addWidget(content)
        else:
            lay.addLayout(content)
        return w

    def _slider(self, lo, hi, val, slot) -> QSlider:
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(lo, hi)
        s.setValue(val)
        s.valueChanged.connect(slot)
        return s

    # ------------------------------------------------------------- настройки
    def _set(self, path: tuple, value) -> None:
        d = self.cfg.data
        for k in path[:-1]:
            d = d[k]
        d[path[-1]] = value
        self.cfg.save()
        if path[0] == "monitor" and self.overlay:
            self.overlay.setGeometry(*monitor_geometry(int(value)))

    def _set_sound(self, v: bool) -> None:
        self.sfx.enabled = v
        self._set(("overlay", "sound"), v)

    def _set_volume(self, v: int) -> None:
        self.sfx.set_volume(v / 100)
        self._set(("overlay", "volume"), v / 100)

    def _set_listen(self, v: bool) -> None:
        self._set(("listen_keyboard",), v)
        if v:
            self._ensure_keys()
        else:
            self.keys.stop()
            self._keys_on = False
            self.chip_keys.set("выключена", T.MUTED)

    def _ensure_keys(self) -> None:
        if not self._keys_on:
            self._keys_on = self.keys.start()
            if self._keys_on:
                self.chip_keys.set("слушаю", T.TEAL)

    # ------------------------------------------------------------- навигация
    def _go(self, i: int) -> None:
        for b in self.nav_buttons:
            b.setChecked(b.idx == i)
        self.pages.setCurrentIndex(i)

    def _fade_in(self) -> None:
        self.setWindowOpacity(0.0)
        a = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=420,
                              easingCurve=QEasingCurve.Type.OutCubic)
        a.valueChanged.connect(self.setWindowOpacity)
        a.start()
        self._fade = a

    # ------------------------------------------------------------- сессия
    def _ensure_overlay(self) -> None:
        if self.overlay is None:
            self.overlay = OverlayWindow(self.cfg, monitor_geometry(int(self.cfg["monitor"])))
        self.overlay.show()
        self.chip_overlay.set("на экране", T.TEAL)

    def _new_engine(self) -> None:
        self.engine = RotationEngine(self.cfg.th, self.cfg.overlay["hints"])
        self._heard.clear()

    def _toggle_live(self) -> None:
        if self.session_mode == "live":
            self._stop_session()
            return
        self._stop_session()
        self._new_engine()
        self._ensure_overlay()
        self.capture = CaptureThread(self.cfg)
        self.capture.observed.connect(self._on_obs)
        self.capture.failed.connect(lambda msg: self.chip_fps.set(msg[:22], T.RED))
        self.capture.start()
        self.session_mode = "live"
        self.btn_start.setText("СТОП")
        self.btn_start.tone = T.RED
        self.btn_demo.setEnabled(False)

    def _toggle_demo(self) -> None:
        if self.session_mode == "demo":
            self._stop_session()
            return
        self._stop_session()
        self._new_engine()
        self._ensure_overlay()
        self.demo = DemoSimulator(self)
        self.demo.observed.connect(self._on_obs)
        self.demo.lucia_cast.connect(lambda: self.engine and self.engine.manual_lucia(time.monotonic()))
        self.demo.ex_pressed.connect(lambda: self.engine and self.engine.on_ex(time.monotonic()))
        self.demo.start()
        self.session_mode = "demo"
        self.btn_demo.setText("СТОП ДЕМО")
        self.btn_start.setEnabled(False)

    def _stop_session(self) -> None:
        if self.capture:
            self.capture.stop()
            self.capture = None
        if self.demo:
            self.demo.stop()
            self.demo = None
        if self.overlay:
            self.overlay.hide()
            self.overlay.set_view(None)
        self.session_mode = None
        self.btn_start.setText("ЗАПУСК")
        self.btn_start.tone = T.YELLOW
        self.btn_start.setEnabled(True)
        self.btn_demo.setText("ДЕМО-БОЙ")
        self.btn_demo.setEnabled(True)
        self.chip_overlay.set("скрыт", T.MUTED)
        self.chip_fps.set("—", T.MUTED)

    def _on_obs(self, obs) -> None:
        if not self.engine:
            return
        self.engine.update(obs)
        view = self.engine.view(obs.t)
        if self.overlay:
            self.overlay.set_view(view)
        self._last_fps = obs.fps
        # звук на каждую новую подсказку
        for h in view.hints:
            key = (h.id, round(h.born, 2))
            if key not in self._heard and time.monotonic() - h.born < 0.3:
                self._heard.add(key)
                self.sfx.play("parry" if h.id == "parry" else "stun" if h.id == "stun" else "hint")
        if len(self._heard) > 200:
            self._heard.clear()

    def _on_key(self, name: str) -> None:
        k = self.cfg.keys
        now = time.monotonic()
        if name == k["toggle_overlay"] and self.overlay and self.session_mode:
            self.overlay.setVisible(not self.overlay.isVisible())
            self.chip_overlay.set("на экране" if self.overlay.isVisible() else "скрыт",
                                  T.TEAL if self.overlay.isVisible() else T.MUTED)
        elif name == k["toggle_debug"]:
            self._toggle_debug()
        elif name == k["manual_lucia_ex"] and self.engine:
            self.engine.manual_lucia(now)
        elif name == k["ex_special"] and self.engine and self.session_mode == "live":
            self.engine.on_ex(now)

    def _toggle_debug(self) -> None:
        self._ensure_overlay() if self.session_mode else None
        if self.overlay:
            self.overlay.painter.debug = not self.overlay.painter.debug
            on = self.overlay.painter.debug
            self.b_debug.setText("DEBUG: ВКЛ" if on else "DEBUG-РАМКИ")

    def _open_calibrator(self) -> None:
        from .calibrator import CalibratorDialog

        dlg = CalibratorDialog(self.cfg, self, hide_for_capture=self)
        dlg.setStyleSheet(self.qss)
        dlg.exec()
        self._update_calib_info()
        if self.engine:
            self._new_engine()

    def _update_calib_info(self) -> None:
        portraits = self.cfg.data.get("portraits") or {}
        names = ", ".join(T.CHARACTERS[k]["full"] for k in portraits) or "не запомнены"
        custom = "да" if self.cfg.user_path.exists() else "нет (стартовая разметка 2560×1080)"
        self.calib_info.setText(f"своя калибровка:  {custom}\nпортреты:         {names}\nфайл:             {self.cfg.user_path}")

    def _poll_status(self) -> None:
        title = find_game_window()
        if title is None:
            self.chip_game.set("н/д (не Windows)", T.MUTED)
        elif title:
            self.chip_game.set("найдена", T.TEAL)
        else:
            self.chip_game.set("не запущена", T.ORANGE)
        if self.session_mode == "live":
            self.chip_fps.set(f"{self._last_fps:.0f} к/с", T.TEAL if self._last_fps > 15 else T.ORANGE)
        elif self.session_mode == "demo":
            self.chip_fps.set("демо", T.YELLOW)
        if not self.session_mode:
            self.chip_overlay.set("скрыт", T.MUTED)

    # ------------------------------------------------------------- фон
    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(14, 14, -14, -14)
        t = time.monotonic() - self._t0
        shape = T.cut_corner_rect(r, 26)

        for i in range(6, 0, -1):  # мягкая тень
            p.setPen(QPen(T.with_alpha(QColor("#000000"), 0.05), i * 2.2))
            p.drawPath(shape)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, QColor("#121218"))
        g.setColorAt(1, QColor("#08080b"))
        p.fillPath(shape, g)

        p.save()
        p.setClipPath(shape)
        # медленные диагональные полосы
        p.setPen(QPen(T.with_alpha(T.WHITE, 0.025), 1))
        off = (t * 18) % 40
        x = r.left() - r.height() + off
        while x < r.right():
            p.drawLine(QPointF(x, r.bottom()), QPointF(x + r.height(), r.top()))
            x += 40
        # жёлтое пятно справа сверху, «дышит»
        rg = QRadialGradient(QPointF(r.right() - 160, r.top() + 120), 520)
        rg.setColorAt(0, T.with_alpha(T.YELLOW, 0.10 + 0.03 * math.sin(t * 0.9)))
        rg.setColorAt(1, T.with_alpha(T.YELLOW, 0.0))
        p.fillRect(r, rg)
        rg2 = QRadialGradient(QPointF(r.left() + 120, r.bottom() - 60), 420)
        rg2.setColorAt(0, T.with_alpha(T.TEAL, 0.07))
        rg2.setColorAt(1, T.with_alpha(T.TEAL, 0.0))
        p.fillRect(r, rg2)
        # бегущая плашка-предупреждение снизу
        T.draw_hazard_stripes(p, QRectF(r.left(), r.bottom() - 6, r.width(), 6), T.with_alpha(T.YELLOW, 0.55), 9, t * 20)
        p.restore()

        p.setPen(QPen(T.with_alpha(T.WHITE, 0.07), 1))
        p.drawPath(shape)

    def closeEvent(self, e):  # noqa: N802
        self._stop_session()
        self.keys.stop()
        if self.overlay:
            self.overlay.close()
        super().closeEvent(e)


class HeroTitle(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(118)
        self._t0 = time.monotonic()
        tm = QTimer(self)
        tm.timeout.connect(self.update)
        tm.start(40)

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = time.monotonic() - self._t0
        p.setPen(T.YELLOW)
        p.setFont(T.font(12, "mono", QFont.Weight.Bold))
        p.drawText(QRectF(2, 6, 600, 18), Qt.AlignmentFlag.AlignLeft, "// YIXUAN · JU FUFU · LUCIA — ROTATION ASSIST")
        f = T.font(64, "display", QFont.Weight.Black, italic=True)
        p.setFont(f)
        # «глитч»: редкий сдвиг цветных копий
        glitch = (int(t * 10) % 37) == 0
        if glitch:
            p.setPen(T.with_alpha(T.TEAL, 0.8))
            p.drawText(QRectF(-3, 20, 900, 80), Qt.AlignmentFlag.AlignLeft, "PROXY//COACH")
            p.setPen(T.with_alpha(T.RED, 0.8))
            p.drawText(QRectF(3, 22, 900, 80), Qt.AlignmentFlag.AlignLeft, "PROXY//COACH")
        p.setPen(T.TEXT)
        p.drawText(QRectF(0, 20, 900, 80), Qt.AlignmentFlag.AlignLeft, "PROXY")
        wpx = p.fontMetrics().horizontalAdvance("PROXY")
        p.setPen(T.YELLOW)
        p.drawText(QRectF(wpx, 20, 900, 80), Qt.AlignmentFlag.AlignLeft, "//COACH")
        p.setPen(T.MUTED)
        p.setFont(T.font(13, "body"))
        p.drawText(QRectF(2, 96, 700, 20), Qt.AlignmentFlag.AlignLeft,
                   "Смотрит на бой и подсказывает, что жать. Жмёшь ты сам.")


class Panel(QWidget):
    def __init__(self, title: str):
        super().__init__()
        self.title = title

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.fillPath(T.cut_corner_rect(r, 14), T.with_alpha(T.PANEL, 0.85))
        p.setPen(QPen(T.LINE, 1))
        p.drawPath(T.cut_corner_rect(r, 14))
        p.fillRect(QRectF(r.left() + 18, r.top() + 16, 18, 3), T.YELLOW)
        p.setPen(T.TEXT)
        p.setFont(T.font(13, "display", QFont.Weight.Black))
        p.drawText(QRectF(r.left() + 44, r.top() + 8, r.width(), 20), Qt.AlignmentFlag.AlignVCenter, self.title)


def find_game_window() -> str | None:
    """Заголовок окна игры, '' если не найдено, None если не Windows. Только перечисляет окна."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    found: list[str] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                title = buf.value
                if "zenless" in title.lower() or "绝区零" in title:
                    found.append(title)
                    return False
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else ""
