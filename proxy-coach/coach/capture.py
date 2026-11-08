"""Захват экрана (только чтение пикселей) и демо-симулятор.

Захват берёт с монитора лишь маленькие области из конфига, поэтому 30 к/с почти не грузят систему.
"""
from __future__ import annotations

import math
import random
import time

import numpy as np
from PySide6.QtCore import QObject, QThread, QTimer, Signal

from .config import Config, roi_px
from .detectors import FrameAnalyzer, Observation


def list_monitors() -> list[tuple[int, int, int, int]]:
    """[(left, top, width, height), ...] — индекс 1.. как в mss (0 = все мониторы)."""
    import mss

    with mss.mss() as sct:
        return [(m["left"], m["top"], m["width"], m["height"]) for m in sct.monitors]


def monitor_geometry(idx: int) -> tuple[int, int, int, int]:
    try:
        mons = list_monitors()
    except Exception:  # noqa: BLE001 — нет доступа к экрану: берём основной экран Qt
        from PySide6.QtGui import QGuiApplication

        g = QGuiApplication.primaryScreen().geometry()
        return g.x(), g.y(), g.width(), g.height()
    if not (1 <= idx < len(mons)):
        idx = 1 if len(mons) > 1 else 0
    return mons[idx]


def grab_full(idx: int) -> np.ndarray:
    """Скрин всего монитора в BGR."""
    import mss

    with mss.mss() as sct:
        mons = sct.monitors
        mon = mons[idx] if 1 <= idx < len(mons) else mons[min(1, len(mons) - 1)]
        return np.ascontiguousarray(np.asarray(sct.grab(mon))[..., :3])


class CaptureThread(QThread):
    observed = Signal(object)  # Observation
    failed = Signal(str)

    def __init__(self, cfg: Config, parent: QObject | None = None):
        super().__init__(parent)
        self.cfg = cfg
        self._running = True

    def stop(self) -> None:
        self._running = False
        self.wait(2000)

    def run(self) -> None:
        try:
            import mss
        except ImportError:
            self.failed.emit("нет модуля mss: pip install mss")
            return
        analyzer = FrameAnalyzer(self.cfg)
        period = 1.0 / max(5, int(self.cfg["fps"]))
        frames, fps_t0, fps = 0, time.perf_counter(), 0.0
        try:
            with mss.mss() as sct:
                mons = sct.monitors
                idx = int(self.cfg["monitor"])
                mon = mons[idx] if 1 <= idx < len(mons) else mons[min(1, len(mons) - 1)]
                while self._running:
                    t0 = time.perf_counter()
                    crops = {}
                    for name, roi in self.cfg.rois.items():
                        x, y, w, h = roi_px(roi, mon["width"], mon["height"])
                        box = {"left": mon["left"] + x, "top": mon["top"] + y, "width": w, "height": h}
                        img = np.asarray(sct.grab(box))[..., :3]
                        if name == "assist_flash":
                            img = img[::2, ::2]  # большая зона — хватит половины разрешения
                        crops[name] = np.ascontiguousarray(img)
                    obs = analyzer.analyze_crops(crops, time.monotonic())
                    frames += 1
                    now = time.perf_counter()
                    if now - fps_t0 >= 1.0:
                        fps, frames, fps_t0 = frames / (now - fps_t0), 0, now
                    obs.fps = fps
                    self.observed.emit(obs)
                    dt = period - (time.perf_counter() - t0)
                    if dt > 0:
                        time.sleep(dt)
        except Exception as e:  # noqa: BLE001 — показываем пользователю любую ошибку захвата
            self.failed.emit(f"ошибка захвата: {e}")


class DemoSimulator(QObject):
    """Показательный бой без игры: синтетические наблюдения и «нажатия» игрока.

    Нужен, чтобы посмотреть оверлей (и похвастаться) без запуска ZZZ.
    """

    observed = Signal(object)
    lucia_cast = Signal()
    ex_pressed = Signal()

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self._tick)
        self.rng = random.Random(7)

    def start(self) -> None:
        self.t0 = time.monotonic()
        self.cycle_t0 = 0.0
        self.phase = "intro"
        self.daze = 0.0
        self.next_flash = 6.0
        self.flash_on_until = -1.0
        self.did: set[str] = set()
        self.active = "yixuan"
        self.timer.start()

    def stop(self) -> None:
        self.timer.stop()

    def _tick(self) -> None:
        t = time.monotonic()
        el = t - self.t0
        obs = Observation(t=t, fps=30.0)

        if el < 1.5:  # секунда «вне боя»
            self.observed.emit(obs)
            return
        obs.in_combat_raw, obs.team_hp, obs.boss_hp = True, 1.0, 0.9
        ct = el - 1.5 - self.cycle_t0  # время в текущем цикле
        events: list[Signal] = []  # «нажатия» отправляем после кадра, когда портрет уже сменился

        # открытие: игрок жмёт Люсию EX, потом Фуфу EX
        if "open_lucia" not in self.did and ct > 1.6:
            self.did.add("open_lucia")
            self.active = "lucia"
            events.append(self.lucia_cast)
        if "open_fufu" not in self.did and ct > 3.2:
            self.did.add("open_fufu")
            self.active = "fufu"
            events.append(self.ex_pressed)
        if ct > 4.0:
            self.active = "yixuan"

        if self.phase in ("intro", "build"):
            self.phase = "build"
            self.daze = min(1.0, max(0.0, (ct - 4.0) / 13.0))
            if self.daze > 0.82 and "refresh" not in self.did:
                self.did.add("refresh")
                events.append(self.lucia_cast)
            if self.daze >= 1.0:
                self.phase, self.stun_t0 = "stun", ct
        elif self.phase == "stun":
            st = ct - self.stun_t0
            self.daze = max(0.0, 1.0 - st / 9.0)
            obs.ult_ready = st > 3.0
            obs.ult_score = 0.8 if obs.ult_ready else 0.3
            if st > 9.5:
                self.phase = "build"
                self.cycle_t0 += ct
                self.did = {"open_lucia", "open_fufu"}
                self.daze = 0.0
        obs.daze = self.daze

        # вспышки под парирование
        if el > self.next_flash and self.phase != "stun":
            obs.flash = True
            self.next_flash = el + self.rng.uniform(5.0, 9.0)
        obs.flash_ratio = 0.08 if obs.flash else 0.004 + 0.002 * math.sin(el)
        obs.active, obs.active_score = self.active, 0.9
        self.observed.emit(obs)
        for sig in events:
            sig.emit()
