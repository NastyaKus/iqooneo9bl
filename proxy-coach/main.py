"""PROXY//COACH — подсказчик ротации для ZZZ. Запуск: python main.py"""
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from coach.config import Config
from coach.launcher import Launcher


def main() -> int:
    if sys.platform == "win32":
        import ctypes

        try:  # чёткая картинка на HiDPI и правильные координаты для захвата
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:  # noqa: BLE001
            pass
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("PROXY//COACH")
    win = Launcher(Config())
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
