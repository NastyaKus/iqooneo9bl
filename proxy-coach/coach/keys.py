"""Глобальный слушатель клавиатуры: ТОЛЬКО читает нажатия, ничего не отправляет.

Нужен, чтобы знать, когда игрок прожал EX (для таймера баффа Люсии), и для хоткеев оверлея.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal


def key_name(key) -> str | None:
    """pynput key -> 'e', 'f8', 'space'... Буквы по виртуальному коду, чтобы русская раскладка не мешала."""
    name = getattr(key, "name", None)
    if name:  # специальные клавиши: Key.f8 -> 'f8'
        return name.lower()
    vk = getattr(key, "vk", None)
    if vk is not None and (0x41 <= vk <= 0x5A or 0x30 <= vk <= 0x39):
        return chr(vk).lower()
    ch = getattr(key, "char", None)
    return ch.lower() if ch else None


class KeyWatcher(QObject):
    pressed = Signal(str)
    unavailable = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._listener = None
        self._down: set[str] = set()

    def start(self) -> bool:
        try:
            from pynput import keyboard
        except Exception as e:  # noqa: BLE001
            self.unavailable.emit(f"слушатель клавиатуры недоступен: {e}")
            return False

        def on_press(key):
            n = key_name(key)
            if n and n not in self._down:  # без автоповтора при удержании
                self._down.add(n)
                self.pressed.emit(n)

        def on_release(key):
            n = key_name(key)
            if n:
                self._down.discard(n)

        try:
            self._listener = keyboard.Listener(on_press=on_press, on_release=on_release)
            self._listener.daemon = True
            self._listener.start()
        except Exception as e:  # noqa: BLE001
            self.unavailable.emit(f"слушатель клавиатуры недоступен: {e}")
            return False
        return True

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
