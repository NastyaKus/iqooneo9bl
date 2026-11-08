"""PROXY//COACH — подсказчик ротации для ZZZ. Запуск: python main.py

--selftest  открыть лаунчер, прогнать детекторы на синтетическом кадре и выйти (для проверки сборки).
"""
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication

from coach.config import Config
from coach.launcher import Launcher


def close_splash() -> None:
    """Закрыть сплэш PyInstaller (есть только внутри собранного exe)."""
    try:
        import pyi_splash  # type: ignore

        pyi_splash.close()
    except Exception:  # noqa: BLE001
        pass


def selftest(win: Launcher) -> int:
    import numpy as np

    import cv2
    import mss

    from coach.detectors import FrameAnalyzer
    from coach.rotation import RotationEngine

    frame = np.full((1080, 2560, 3), 30, np.uint8)
    obs = FrameAnalyzer(win.cfg).analyze(frame, 1.0)
    eng = RotationEngine(win.cfg.th)
    eng.update(obs)
    eng.view(1.0)
    parts = [f"opencv {cv2.__version__}", f"mss {mss.__version__}"]
    if sys.platform == "win32":  # проверяем, что виндовый бэкенд pynput попал в сборку
        from pynput import keyboard

        parts.append(f"pynput {keyboard.Listener.__module__}")
    print("selftest ok:", ", ".join(parts))
    return 0


def main() -> int:
    if sys.platform == "win32":
        import ctypes

        try:  # чёткая картинка на HiDPI и правильные координаты для захвата
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:  # noqa: BLE001
            pass
        try:  # своя иконка в панели задач, а не иконка python
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("proxy.coach.zzz")
        except Exception:  # noqa: BLE001
            pass
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("PROXY//COACH")
    win = Launcher(Config())
    app.setWindowIcon(win.windowIcon())
    win.show()
    close_splash()

    if "--selftest" in sys.argv:
        code = {"value": 1}

        def run():
            try:
                code["value"] = selftest(win)
            finally:
                win.close()
                app.exit(code["value"])

        QTimer.singleShot(1500, run)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
