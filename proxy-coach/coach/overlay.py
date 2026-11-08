"""Прозрачный оверлей поверх игры. Мышь и клавиатуру не перехватывает (click-through)."""
from __future__ import annotations

import math
import sys
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from . import theme as T
from .config import ROI_LABELS, roi_px
from .rotation import STATE_LABELS, STEPS, State, View


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _ease_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


class OverlayPainter:
    """Вся отрисовка оверлея. Отдельно от окна, чтобы рисовать и превью на скриншоте."""

    def __init__(self, cfg):
        self.config = cfg  # Config: читаем каждый кадр, чтобы правки настроек применялись сразу
        self.debug = False

    @property
    def cfg(self) -> dict:
        return self.config.overlay

    @property
    def rois(self) -> dict:
        return self.config.rois

    def paint(self, p: QPainter, W: int, H: int, view: View | None, now: float) -> None:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        s = H / 1080 * float(self.cfg.get("scale", 1.0))
        p.setOpacity(float(self.cfg.get("opacity", 0.95)))

        if view is None or not view.in_combat:
            self._idle_chip(p, W, H, s, view, now)
        else:
            self._lucia_ring(p, W, H, s, view, now)
            self._strip(p, W, H, s, view, now)
            self._status(p, W, H, s, view, now)
            if view.hints:
                self._banner(p, W, H, s, view.hints[0], now)
                self._sub_chips(p, W, H, s, view.hints[1:3], now)
        if self.debug:
            p.setOpacity(1.0)
            self._debug(p, W, H, s, view)

    # ---------- элементы ----------
    def _idle_chip(self, p, W, H, s, view, now):
        r = QRectF(24 * s, H * 0.26, 300 * s, 34 * s)
        p.fillPath(T.slanted_rect(r, 10 * s), T.with_alpha(T.BG, 0.72))
        dot = 0.5 + 0.5 * math.sin(now * 3)
        p.setBrush(T.with_alpha(T.YELLOW, 0.4 + 0.6 * dot))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(r.left() + 24 * s, r.center().y()), 5 * s, 5 * s)
        p.setPen(T.TEXT)
        p.setFont(T.font(14 * s, "display", QFont.Weight.Bold))
        p.drawText(r.adjusted(38 * s, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, "PROXY//COACH")
        p.setPen(T.MUTED)
        p.setFont(T.font(12 * s, "body"))
        p.drawText(r.adjusted(160 * s, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, "жду бой…")

    def _banner(self, p, W, H, s, hint, now):
        age = now - hint.born
        tone = T.TONES.get(hint.tone, T.YELLOW)
        parry = hint.id == "parry"
        k = _ease_back(age / 0.22)
        w = (620 if parry else 560) * s
        h = (92 if parry else 76) * s
        cx, cy = W / 2, H * 0.165
        punch = 1.0 + (0.12 * max(0.0, 1 - age / 0.25) if parry else 0.0)

        p.save()
        p.translate(cx, cy)
        p.scale(punch, punch)
        p.translate(-(1 - k) * 80 * s, 0)
        p.setOpacity(p.opacity() * _ease_out(age / 0.12))
        r = QRectF(-w / 2, -h / 2, w, h)

        # свечение
        glow = QRadialGradient(QPointF(0, 0), w * 0.62)
        pulse = 0.5 + 0.5 * math.sin(now * (14 if parry else 5))
        glow.setColorAt(0, T.with_alpha(tone, 0.16 + 0.14 * pulse))
        glow.setColorAt(0.6, T.with_alpha(tone, 0.05))
        glow.setColorAt(1, T.with_alpha(tone, 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(0, 0), w * 0.62, h * 1.3)

        # тень + тело
        body = T.slanted_rect(r, 26 * s)
        p.fillPath(body.translated(8 * s, 8 * s), T.with_alpha(QColor("#000000"), 0.45))
        p.fillPath(body, tone)
        if parry:
            T.draw_hazard_stripes(p, QRectF(r.left(), r.top(), 70 * s, h), T.with_alpha(T.BG, 0.85), 10 * s, now * 60)
            T.draw_hazard_stripes(p, QRectF(r.right() - 70 * s, r.top(), 70 * s, h), T.with_alpha(T.BG, 0.85), 10 * s, -now * 60)
        # блик
        shine_x = r.left() + ((now * 1.4) % 2.2 - 0.6) * w
        p.save()
        p.setClipPath(body)
        g = QLinearGradient(QPointF(shine_x, 0), QPointF(shine_x + 90 * s, 0))
        g.setColorAt(0, T.with_alpha(T.WHITE, 0))
        g.setColorAt(0.5, T.with_alpha(T.WHITE, 0.35))
        g.setColorAt(1, T.with_alpha(T.WHITE, 0))
        p.fillRect(r, g)
        p.restore()

        p.setPen(T.BG)
        p.setFont(T.font((52 if parry else 40) * s, "display", QFont.Weight.Black, italic=True))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, hint.title)

        # подпись в чёрной плашке под баннером
        if hint.sub:
            p.setFont(T.font(17 * s, "body", QFont.Weight.DemiBold))
            tw = p.fontMetrics().horizontalAdvance(hint.sub) + 48 * s
            sr = QRectF(-tw / 2 + 14 * s, r.bottom() + 6 * s, tw, 32 * s)
            p.fillPath(T.slanted_rect(sr, 10 * s), T.with_alpha(T.BG, 0.88))
            p.fillRect(QRectF(sr.left() + 10 * s, sr.bottom() - 3 * s, 34 * s, 3 * s), tone)
            p.setPen(T.TEXT)
            p.drawText(sr, Qt.AlignmentFlag.AlignCenter, hint.sub)
        p.restore()

    def _sub_chips(self, p, W, H, s, hints, now):
        y = H * 0.165 + 100 * s
        for i, h in enumerate(hints):
            tone = T.TONES.get(h.tone, T.YELLOW)
            p.setFont(T.font(15 * s, "display", QFont.Weight.Bold))
            tw = p.fontMetrics().horizontalAdvance(h.title) + 46 * s
            r = QRectF(W / 2 - tw / 2, y + i * 40 * s, tw, 32 * s)
            a = _ease_out((now - h.born) / 0.2)
            p.save()
            p.setOpacity(p.opacity() * a)
            p.fillPath(T.slanted_rect(r, 10 * s), T.with_alpha(T.BG, 0.82))
            p.fillPath(T.slanted_rect(QRectF(r.left(), r.top(), 16 * s, r.height()), 6 * s), tone)
            p.setPen(tone)
            p.drawText(r.adjusted(18 * s, 0, 0, 0), Qt.AlignmentFlag.AlignCenter, h.title)
            p.restore()

    def _lucia_ring(self, p, W, H, s, view, now):
        cx, cy, rad = 92 * s, H * 0.33, 46 * s
        left, total = view.lucia_left, view.lucia_total
        warn = left is None or left <= 5.0
        tone = T.RED if warn else T.TEAL

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(T.with_alpha(T.BG, 0.78))
        p.drawEllipse(QPointF(cx, cy), rad + 14 * s, rad + 14 * s)

        track = QPen(T.with_alpha(T.WHITE, 0.10), 9 * s)
        p.setPen(track)
        p.setBrush(Qt.BrushStyle.NoBrush)
        box = QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad)
        p.drawEllipse(box)

        if left is not None:
            frac = max(0.0, min(1.0, left / total))
            pen = QPen(tone, 9 * s)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            p.setPen(pen)
            p.drawArc(box, 90 * 16, int(frac * 360 * 16))
            # засечки
            p.setPen(QPen(T.with_alpha(T.BG, 0.9), 2 * s))
            for i in range(5):
                a = math.radians(90 - i * 72)
                p.drawLine(QPointF(cx + math.cos(a) * (rad - 5 * s), cy - math.sin(a) * (rad - 5 * s)),
                           QPointF(cx + math.cos(a) * (rad + 5 * s), cy - math.sin(a) * (rad + 5 * s)))
            p.setPen(T.TEXT if not warn else T.RED)
            p.setFont(T.font(30 * s, "display", QFont.Weight.Black))
            p.drawText(box.adjusted(0, -8 * s, 0, -8 * s), Qt.AlignmentFlag.AlignCenter, f"{left:0.0f}")
            p.setPen(T.MUTED)
            p.setFont(T.font(11 * s, "body", QFont.Weight.DemiBold))
            p.drawText(box.adjusted(0, 30 * s, 0, 0), Qt.AlignmentFlag.AlignCenter, "сек")
        else:
            blink = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(now * 8))
            p.setPen(T.with_alpha(T.RED, blink))
            p.setFont(T.font(26 * s, "display", QFont.Weight.Black, italic=True))
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, "EX!")

        lr = QRectF(cx - 70 * s, cy + rad + 20 * s, 140 * s, 24 * s)
        p.fillPath(T.slanted_rect(lr, 8 * s), tone)
        p.setPen(T.BG)
        p.setFont(T.font(13 * s, "display", QFont.Weight.Bold))
        p.drawText(lr, Qt.AlignmentFlag.AlignCenter, "БАФФ ЛЮСИИ")

    def _strip(self, p, W, H, s, view, now):
        cw, ch, gap = 168 * s, 50 * s, 8 * s
        total = len(STEPS) * cw + (len(STEPS) - 1) * gap
        x0, y = W / 2 - total / 2, H - 150 * s
        for i, (title, sub) in enumerate(STEPS):
            r = QRectF(x0 + i * (cw + gap), y, cw, ch)
            path = T.slanted_rect(r, 14 * s)
            cur = i == view.step
            if cur:
                pulse = 0.5 + 0.5 * math.sin(now * 6)
                p.fillPath(T.slanted_rect(r.adjusted(-4 * s, -4 * s, 4 * s, 4 * s), 15 * s),
                           T.with_alpha(T.YELLOW, 0.25 + 0.25 * pulse))
                p.fillPath(path, T.YELLOW)
                fg, fg2 = T.BG, T.with_alpha(T.BG, 0.75)
            else:
                p.fillPath(path, T.with_alpha(T.BG, 0.78))
                p.setPen(QPen(T.with_alpha(T.WHITE, 0.12), 1.2 * s))
                p.drawPath(path)
                fg, fg2 = (T.with_alpha(T.TEXT, 0.9), T.MUTED)
            p.setPen(fg2)
            p.setFont(T.font(11 * s, "mono", QFont.Weight.Bold))
            p.drawText(r.adjusted(20 * s, 5 * s, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, f"0{i + 1}")
            p.setPen(fg)
            p.setFont(T.font(17 * s, "display", QFont.Weight.Black, italic=True))
            p.drawText(r.adjusted(46 * s, 3 * s, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, title)
            p.setPen(fg2)
            p.setFont(T.font(11.5 * s, "body", QFont.Weight.DemiBold))
            p.drawText(r.adjusted(22 * s, 0, 0, -6 * s), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, sub)

        # мини-полоска оглушения под лентой
        if view.daze is not None:
            br = QRectF(W / 2 - total / 2, y + ch + 12 * s, total, 6 * s)
            p.fillRect(br, T.with_alpha(T.WHITE, 0.10))
            col = T.RED if view.state == State.STUN else (T.YELLOW if view.daze >= 0.75 else T.ORANGE)
            p.fillRect(QRectF(br.left(), br.top(), br.width() * max(0.0, min(1.0, view.daze)), br.height()), col)
            p.setPen(T.MUTED)
            p.setFont(T.font(11 * s, "mono", QFont.Weight.Bold))
            p.drawText(QRectF(br.left(), br.bottom() + 2 * s, total, 16 * s),
                       Qt.AlignmentFlag.AlignRight, f"DAZE {view.daze * 100:3.0f}%")

    def _status(self, p, W, H, s, view, now):
        r = QRectF(24 * s, H * 0.33 + 120 * s, 200 * s, 28 * s)
        p.fillPath(T.slanted_rect(r, 8 * s), T.with_alpha(T.BG, 0.72))
        p.setPen(T.YELLOW if view.state != State.STUN else T.RED)
        p.setFont(T.font(12 * s, "display", QFont.Weight.Bold))
        p.drawText(r.adjusted(14 * s, 0, 0, 0), Qt.AlignmentFlag.AlignVCenter, STATE_LABELS[view.state].upper())
        if view.active:
            p.setPen(T.MUTED)
            p.setFont(T.font(11 * s, "body"))
            name = T.CHARACTERS.get(view.active, {}).get("full", view.active)
            p.drawText(r.adjusted(0, 0, -12 * s, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, name)

    def _debug(self, p, W, H, s, view):
        obs = view.obs if view else None
        vals = {}
        if obs:
            vals = {
                "team_hp": f"hp {obs.team_hp * 100:.0f}%" + ("  БОЙ" if obs.in_combat_raw else ""),
                "enemy_hp": f"boss {obs.boss_hp * 100:.0f}%",
                "enemy_daze": f"daze {obs.daze:.2f}" if obs.daze is not None else "daze —",
                "assist_flash": f"yellow {obs.flash_ratio:.3f}" + ("  FLASH" if obs.flash else ""),
                "ult_icon": f"ult {obs.ult_score:.2f}" + ("  READY" if obs.ult_ready else ""),
                "active_portrait": f"{obs.active or '?'} {obs.active_score:.2f}",
            }
        p.setFont(T.font(12 * s, "mono", QFont.Weight.Bold))
        for name, roi in self.rois.items():
            x, y, w, h = roi_px(roi, W, H)
            p.setPen(QPen(T.TEAL, 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(QRectF(x, y, w, h))
            label = f"{ROI_LABELS.get(name, name)}  {vals.get(name, '')}"
            tw = p.fontMetrics().horizontalAdvance(label) + 10
            p.fillRect(QRectF(x, y - 18 * s, tw, 18 * s), T.with_alpha(T.BG, 0.85))
            p.setPen(T.TEAL)
            p.drawText(QRectF(x + 5, y - 18 * s, tw, 18 * s), Qt.AlignmentFlag.AlignVCenter, label)
        if view:
            lines = [f"state {view.state.value}   fps {obs.fps:.0f}" if obs else view.state.value] + view.log
            r = QRectF(W - 420 * s, H * 0.30, 400 * s, (len(lines) + 1) * 18 * s)
            p.fillRect(r, T.with_alpha(T.BG, 0.85))
            p.setPen(T.TEXT)
            for i, line in enumerate(lines):
                p.drawText(QRectF(r.left() + 10, r.top() + 8 + i * 18 * s, r.width(), 18 * s), Qt.AlignmentFlag.AlignVCenter, line)


class OverlayWindow(QWidget):
    def __init__(self, cfg, geometry: tuple[int, int, int, int]):
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setGeometry(*geometry)
        self.painter = OverlayPainter(cfg)
        self.view: View | None = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        if sys.platform == "win32":
            self._make_click_through()

    def _make_click_through(self) -> None:
        import ctypes

        GWL_EXSTYLE = -20
        WS_EX_LAYERED, WS_EX_TRANSPARENT = 0x00080000, 0x00000020
        WS_EX_TOOLWINDOW, WS_EX_NOACTIVATE, WS_EX_TOPMOST = 0x00000080, 0x08000000, 0x00000008
        hwnd = int(self.winId())
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT
                              | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TOPMOST)

    def set_view(self, view: View) -> None:
        self.view = view

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        self.painter.paint(p, self.width(), self.height(), self.view, time.monotonic())
        p.end()
