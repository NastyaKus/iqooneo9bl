"""Палитра, шрифты, общие рисовалки и звук."""
from __future__ import annotations

import math
import struct
import sys
import tempfile
import wave
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPen, QPixmap, QIcon

BG = QColor("#0b0b0f")
BG2 = QColor("#14141b")
PANEL = QColor("#1b1b24")
LINE = QColor("#2c2c3a")
TEXT = QColor("#f2f2f5")
MUTED = QColor("#8a8a9c")
YELLOW = QColor("#ffd400")
ORANGE = QColor("#ff8a00")
TEAL = QColor("#22d3c5")
RED = QColor("#ff3b5c")
WHITE = QColor("#ffffff")

TONES = {"yellow": YELLOW, "teal": TEAL, "red": RED, "white": WHITE}

CHARACTERS = {
    "yixuan": {
        "name": "ИСЮАНЬ", "full": "Исюань", "role": "Основной урон · Rupture",
        "build": "M2 · сигна", "accent": QColor("#f0b429"), "accent2": QColor("#f5f1e6"),
        "tip": "Почти всё время на поле. Копит стан вместе с Фуфу, в стане — финиш цепочки и ульта.",
    },
    "fufu": {
        "name": "ЦЗЮЙ ФУФУ", "full": "Цзюй Фуфу", "role": "Стан · Огонь",
        "build": "M1", "accent": QColor("#ffb000"), "accent2": QColor("#ff5a1f"),
        "tip": "Забежала, кинула EX, ушла. Помогает быстрее набить оглушение и баффает Исюань.",
    },
    "lucia": {
        "name": "ЛЮСИЯ", "full": "Люсия", "role": "Поддержка · Эфир",
        "build": "M1 · сигна", "accent": QColor("#2bc4b4"), "accent2": QColor("#7b8cff"),
        "tip": "EX вешает бафф примерно на 25 секунд. Держи его всегда и обновляй перед станом.",
    },
}

_FAMILY_CACHE: dict[str, str] = {}


def family(kind: str = "display") -> str:
    """Шрифты, которые есть в Windows из коробки (Bahnschrift — Win10+), с запасными вариантами."""
    if kind in _FAMILY_CACHE:
        return _FAMILY_CACHE[kind]
    wanted = {
        "display": ["Bahnschrift", "Segoe UI Black", "Inter Display", "Arial Black", "DejaVu Sans"],
        "body": ["Segoe UI", "Bahnschrift", "Inter", "Arial", "DejaVu Sans"],
        "mono": ["Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Monospace"],
    }[kind]
    have = set(QFontDatabase.families())
    fam = next((f for f in wanted if f in have), wanted[-1])
    _FAMILY_CACHE[kind] = fam
    return fam


def font(size: float, kind: str = "body", weight: QFont.Weight = QFont.Weight.Normal, italic: bool = False) -> QFont:
    f = QFont(family(kind))
    f.setPixelSize(max(1, int(round(size))))
    f.setWeight(weight)
    f.setItalic(italic)
    if kind == "display":
        f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 104)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def with_alpha(c: QColor, a: float) -> QColor:
    out = QColor(c)
    out.setAlphaF(max(0.0, min(1.0, a)))
    return out


def slanted_rect(r: QRectF, slant: float) -> QPainterPath:
    """Параллелограмм: верх сдвинут вправо на slant."""
    p = QPainterPath()
    p.moveTo(r.left() + slant, r.top())
    p.lineTo(r.right(), r.top())
    p.lineTo(r.right() - slant, r.bottom())
    p.lineTo(r.left(), r.bottom())
    p.closeSubpath()
    return p


def cut_corner_rect(r: QRectF, cut: float) -> QPainterPath:
    p = QPainterPath()
    p.moveTo(r.left() + cut, r.top())
    p.lineTo(r.right(), r.top())
    p.lineTo(r.right(), r.bottom() - cut)
    p.lineTo(r.right() - cut, r.bottom())
    p.lineTo(r.left(), r.bottom())
    p.lineTo(r.left(), r.top() + cut)
    p.closeSubpath()
    return p


def draw_hazard_stripes(p: QPainter, r: QRectF, color: QColor, step: float = 14, offset: float = 0.0) -> None:
    p.save()
    p.setClipRect(r)
    pen = QPen(color, step * 0.45)
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    p.setPen(pen)
    x = r.left() - r.height() + (offset % (step * 2))
    while x < r.right() + r.height():
        p.drawLine(QPointF(x, r.bottom()), QPointF(x + r.height(), r.top()))
        x += step * 2
    p.restore()


def app_icon() -> QIcon:
    from .config import bundle_dir

    ico = bundle_dir() / "assets" / "icon.ico"
    if ico.exists():
        icon = QIcon(str(ico))
        if icon.availableSizes():  # плагин ico мог не попасть в сборку — тогда рисуем сами
            return icon
    icon = QIcon()
    for size in (16, 32, 64, 128):
        icon.addPixmap(icon_pixmap(size))
    return icon


def icon_pixmap(size: int) -> QPixmap:
    """Иконка: жёлтый скошенный шильдик с «P/». Рисуется кодом в любом размере."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    k = size / 64
    body = QRectF(2 * k, 8 * k, 60 * k, 48 * k)
    p.fillPath(slanted_rect(body.translated(2 * k, 3 * k), 13 * k), BG)
    p.fillPath(slanted_rect(body, 13 * k), YELLOW)
    p.setPen(BG)
    p.setFont(font(31 * k, "display", QFont.Weight.Black, italic=True))
    p.drawText(body, Qt.AlignmentFlag.AlignCenter, "P/")
    p.end()
    return pm


def make_ping_wavs(volume: float = 1.0) -> dict[str, Path]:
    """Короткие синтезированные пинги (без внешних файлов), пишутся во временную папку.
    Громкость «запекается» в сам файл: winsound не умеет менять громкость."""
    volume = max(0.0, min(1.0, volume))
    out_dir = Path(tempfile.gettempdir()) / "proxy_coach_sfx"
    out_dir.mkdir(exist_ok=True)
    specs = {
        "parry": [(1320, 0.05), (1760, 0.09)],
        "hint": [(880, 0.07)],
        "stun": [(660, 0.06), (990, 0.06), (1320, 0.1)],
    }
    rate = 44100
    paths = {}
    for name, notes in specs.items():
        path = out_dir / f"{name}_{int(volume * 100)}.wav"
        frames = bytearray()
        for freq, dur in notes:
            n = int(rate * dur)
            for i in range(n):
                env = min(1.0, i / 200) * (1 - i / n) ** 2
                v = env * (0.6 * math.sin(2 * math.pi * freq * i / rate)
                           + 0.25 * math.sin(4 * math.pi * freq * i / rate))
                frames += struct.pack("<h", int(v * 22000 * volume))
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(bytes(frames))
        paths[name] = path
    return paths


class Sfx:
    """Пинги. На Windows через встроенный winsound (не тащим в exe QtMultimedia с ffmpeg),
    на других системах — через QSoundEffect, если он есть."""

    def __init__(self, volume: float = 0.6, enabled: bool = True):
        self.enabled = enabled
        self.volume = volume
        self.paths: dict[str, Path] = {}
        self.effects = {}
        self._winsound = None
        if sys.platform == "win32":
            import winsound

            self._winsound = winsound
        self._load()

    def _load(self) -> None:
        try:
            if self._winsound:
                self.paths = make_ping_wavs(self.volume)
                return
            from PySide6.QtCore import QUrl
            from PySide6.QtMultimedia import QSoundEffect

            for name, path in make_ping_wavs().items():
                e = QSoundEffect()
                e.setSource(QUrl.fromLocalFile(str(path)))
                e.setVolume(self.volume)
                self.effects[name] = e
        except Exception:  # noqa: BLE001 — без звука тоже работаем
            self.effects, self.paths = {}, {}

    def set_volume(self, v: float) -> None:
        self.volume = v
        if self._winsound:
            self._load()
        for e in self.effects.values():
            e.setVolume(v)

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        if self._winsound and name in self.paths:
            ws = self._winsound
            ws.PlaySound(str(self.paths[name]), ws.SND_FILENAME | ws.SND_ASYNC | ws.SND_NODEFAULT)
        elif name in self.effects:
            self.effects[name].play()
