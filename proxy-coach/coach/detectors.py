"""Детекторы: чистые функции на numpy (кадры в BGR, как отдаёт OpenCV/mss).

Ничего не нажимают и ничего не знают про игру, кроме цветов и областей из конфига.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .config import Config, roi_px
from .imgops import bgr_to_hsv, correl, hs_hist


def hsv_mask(img_bgr: np.ndarray, lo, hi) -> np.ndarray:
    """Булева маска пикселей в HSV-диапазоне. Если lo[0] > hi[0], оттенок переходит через 0."""
    hsv = bgr_to_hsv(img_bgr)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    sv = (s >= lo[1]) & (s <= hi[1]) & (v >= lo[2]) & (v <= hi[2])
    if lo[0] <= hi[0]:
        hm = (h >= lo[0]) & (h <= hi[0])
    else:
        hm = (h >= lo[0]) | (h <= hi[0])
    return hm & sv


def mask_ratio(img_bgr: np.ndarray, lo, hi) -> float:
    if img_bgr.size == 0:
        return 0.0
    return float(hsv_mask(img_bgr, lo, hi).mean())


def bar_fill(img_bgr: np.ndarray, lo, hi, column_fill: float = 0.45) -> float:
    """Доля заполнения горизонтальной полосы, растущей слева направо.

    Столбец считается заполненным, если в нём >= column_fill пикселей нужного цвета.
    Берём самый правый заполненный столбец, но только если слева от него
    полоса в основном сплошная: так одиночный блик справа не даёт 100%.
    """
    if img_bgr.size == 0:
        return 0.0
    cols = hsv_mask(img_bgr, lo, hi).mean(axis=0) >= column_fill
    n = cols.size
    if not cols.any():
        return 0.0
    idx = np.flatnonzero(cols)
    # идём справа налево и ищем позицию, левее которой >= 80% столбцов заполнены
    filled_prefix = np.cumsum(cols)
    for right in idx[::-1]:
        if filled_prefix[right] >= 0.8 * (right + 1):
            return float(right + 1) / n
    return 0.0  # цвет есть, но это не полоса от левого края (колонна, эффект и т.п.)


def brightness_score(img_bgr: np.ndarray) -> float:
    """0..1: насколько область яркая и насыщенная (готовая ульта светится)."""
    if img_bgr.size == 0:
        return 0.0
    hsv = bgr_to_hsv(img_bgr).astype(np.float32) / 255.0
    s, v = hsv[..., 1], hsv[..., 2]
    # верхние 25% пикселей: иконка маленькая, фон вокруг тёмный
    score = np.sort((0.35 * s + 0.65 * v).ravel())
    top = score[int(score.size * 0.75):]
    return float(top.mean()) if top.size else 0.0


def portrait_hist(img_bgr: np.ndarray) -> list[float]:
    return hs_hist(img_bgr).astype(float).tolist()


def match_portrait(img_bgr: np.ndarray, refs: dict[str, list[float]]) -> tuple[str | None, float]:
    """Лучший эталон портрета по корреляции гистограмм. refs: имя -> hist."""
    if not refs or img_bgr.size == 0:
        return None, 0.0
    cur = hs_hist(img_bgr)
    best, best_score = None, -1.0
    for name, ref in refs.items():
        r = np.asarray(ref, dtype=np.float32)
        if r.shape != cur.shape:
            continue
        score = correl(cur, r)
        if score > best_score:
            best, best_score = name, score
    return best, best_score


@dataclass
class FlashDetector:
    """Ловит резкий всплеск жёлтого относительно фона (сигнал быстрой помощи / парирования)."""

    min_ratio: float = 0.012
    jump: float = 3.0
    cooldown_s: float = 0.7
    alpha: float = 0.08
    baseline: float = 0.0
    _last_fire: float = -1e9
    _primed: bool = False

    def update(self, ratio: float, t: float) -> bool:
        if not self._primed:
            self.baseline, self._primed = ratio, True
            return False
        fired = (
            ratio >= self.min_ratio
            and ratio >= self.baseline * self.jump + self.min_ratio * 0.5
            and t - self._last_fire >= self.cooldown_s
        )
        if fired:
            self._last_fire = t
        else:
            # во время вспышки фон не обновляем, иначе он «привыкнет» к ней
            self.baseline += self.alpha * (ratio - self.baseline)
        return fired


@dataclass
class Observation:
    t: float
    in_combat_raw: bool = False
    team_hp: float = 0.0  # заполненность твоей полосы HP (есть только в бою)
    boss_hp: float = 0.0  # полоса HP босса сверху (у обычных врагов её нет)
    daze: float | None = None
    flash: bool = False
    flash_ratio: float = 0.0
    ult_score: float = 0.0
    ult_ready: bool = False
    active: str | None = None
    active_score: float = 0.0
    fps: float = 0.0
    extra: dict = field(default_factory=dict)


class FrameAnalyzer:
    """Склеивает все детекторы: кадр -> Observation."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        th = cfg.th
        self.flash = FlashDetector(th["flash_min_ratio"], th["flash_jump"], th["flash_cooldown_s"])

    def crop(self, frame: np.ndarray, name: str) -> np.ndarray:
        h, w = frame.shape[:2]
        x, y, cw, ch = roi_px(self.cfg.rois[name], w, h)
        return frame[y:y + ch, x:x + cw]

    def analyze(self, frame: np.ndarray, t: float) -> Observation:
        """Полный кадр -> Observation (удобно для тестов и скринов)."""
        return self.analyze_crops({n: self.crop(frame, n) for n in self.cfg.rois}, t)

    def analyze_crops(self, crops: dict[str, np.ndarray], t: float) -> Observation:
        """Уже вырезанные области (захват берёт с экрана только их) -> Observation."""
        cfg, th, col = self.cfg, self.cfg.th, self.cfg.colors
        obs = Observation(t=t)

        # Бой = на экране боевой HUD с твоей полосой HP (сверху слева, рядом с портретом).
        # Полосы меряем «от левого края»: случайные пятна цвета (колонны, эффекты) не считаются.
        cf = th["daze_column_fill"]
        obs.team_hp = bar_fill(crops["team_hp"], col["team_hp"]["lo"], col["team_hp"]["hi"], cf)
        obs.in_combat_raw = obs.team_hp >= th["combat_hp_fill"]

        # Оглушение видно только у босса/элитки: у них полоса HP и daze сверху по центру.
        obs.boss_hp = bar_fill(crops["enemy_hp"], col["enemy_hp"]["lo"], col["enemy_hp"]["hi"], cf)
        if obs.in_combat_raw and obs.boss_hp >= th["boss_hp_fill"]:
            d = col["enemy_daze"]
            obs.daze = bar_fill(crops["enemy_daze"], d["lo"], d["hi"], th["daze_column_fill"])

        f = col["assist_flash"]
        obs.flash_ratio = mask_ratio(crops["assist_flash"], f["lo"], f["hi"])
        obs.flash = self.flash.update(obs.flash_ratio, t)

        obs.ult_score = brightness_score(crops["ult_icon"])
        obs.ult_ready = obs.ult_score >= th["ult_ready_score"]

        refs = cfg.data.get("portraits") or {}
        if refs:
            name, score = match_portrait(crops["active_portrait"], refs)
            obs.active_score = score
            if score >= th["portrait_min_score"]:
                obs.active = name
        return obs
