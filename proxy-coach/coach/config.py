"""Загрузка и сохранение настроек.

Дефолт лежит в config/default_2560x1080.json (внутри exe при сборке),
пользовательские правки — в config/user.json рядом с программой.
Пользовательский файл хранит только то, что отличается, и накладывается поверх дефолта.
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path
from typing import Any

ROI_NAMES = ("team_hp", "enemy_hp", "enemy_daze", "assist_flash", "ult_icon", "active_portrait")

ROI_LABELS = {
    "team_hp": "Твоя полоса HP (бой)",
    "enemy_hp": "HP босса (сверху)",
    "enemy_daze": "Оглушение босса",
    "assist_flash": "Зона жёлтой вспышки",
    "ult_icon": "Иконка ульты",
    "active_portrait": "Портрет активного",
}

COLOR_NAMES = ("team_hp", "enemy_hp", "enemy_daze", "assist_flash")


def bundle_dir() -> Path:
    """Папка с ресурсами (внутри onefile-exe это временная папка _MEIPASS)."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base)
    return Path(__file__).resolve().parent.parent


def user_dir() -> Path:
    """Папка для пользовательских файлов: рядом с exe или с main.py."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


DEFAULT_PATH = bundle_dir() / "config" / "default_2560x1080.json"
USER_PATH = user_dir() / "config" / "user.json"


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def diff(base: dict, cur: dict) -> dict:
    out: dict[str, Any] = {}
    for k, v in cur.items():
        if k not in base:
            out[k] = v
        elif isinstance(v, dict) and isinstance(base[k], dict):
            d = diff(base[k], v)
            if d:
                out[k] = d
        elif v != base[k]:
            out[k] = v
    return out


class Config:
    def __init__(self, default_path: Path = DEFAULT_PATH, user_path: Path = USER_PATH):
        self.default_path = Path(default_path)
        self.user_path = Path(user_path)
        self.default = self._read(self.default_path)
        self.data = copy.deepcopy(self.default)
        if self.user_path.exists():
            try:
                self.data = deep_merge(self.default, self._read(self.user_path))
            except (OSError, ValueError):
                pass  # битый user.json — работаем на дефолте

    @staticmethod
    def _read(p: Path) -> dict:
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    def save(self) -> None:
        self.user_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.user_path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(diff(self.default, self.data), f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.user_path)

    def reset(self) -> None:
        self.data = copy.deepcopy(self.default)
        if self.user_path.exists():
            self.user_path.unlink()

    # --- удобные геттеры ---
    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    @property
    def rois(self) -> dict[str, list[float]]:
        return self.data["rois"]

    @property
    def colors(self) -> dict[str, dict]:
        return self.data["colors"]

    @property
    def th(self) -> dict[str, float]:
        return self.data["thresholds"]

    @property
    def keys(self) -> dict[str, str]:
        return self.data["keys"]

    @property
    def overlay(self) -> dict[str, Any]:
        return self.data["overlay"]


def roi_px(roi: list[float], width: int, height: int) -> tuple[int, int, int, int]:
    """Относительный ROI -> пиксели (x, y, w, h), обрезанные по кадру, минимум 1x1."""
    x, y, w, h = roi
    px = max(0, min(width - 1, int(round(x * width))))
    py = max(0, min(height - 1, int(round(y * height))))
    pw = max(1, min(width - px, int(round(w * width))))
    ph = max(1, min(height - py, int(round(h * height))))
    return px, py, pw, ph
