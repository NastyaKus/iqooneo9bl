from pathlib import Path

import numpy as np
from PIL import Image

from coach.config import Config
from coach.detectors import FlashDetector, FrameAnalyzer, bar_fill, mask_ratio, match_portrait, portrait_hist

ORANGE = (0, 150, 255)  # BGR, H≈17 в OpenCV
RED = (40, 30, 230)


def bar(fill: float, w=400, h=12, color=ORANGE):
    img = np.full((h, w, 3), 25, np.uint8)
    img[:, : int(w * fill)] = color
    return img


def test_bar_fill_levels():
    lo, hi = [8, 110, 170], [32, 255, 255]
    for f in (0.0, 0.25, 0.5, 0.76, 1.0):
        assert abs(bar_fill(bar(f), lo, hi) - f) < 0.01


def test_bar_fill_ignores_lonely_glint():
    lo, hi = [8, 110, 170], [32, 255, 255]
    img = bar(0.3)
    img[:, 380:384] = ORANGE  # блик справа
    assert abs(bar_fill(img, lo, hi) - 0.3) < 0.02


def test_red_hue_wraps():
    img = bar(1.0, color=RED)
    assert mask_ratio(img, [170, 120, 120], [8, 255, 255]) > 0.95
    assert mask_ratio(bar(1.0), [170, 120, 120], [8, 255, 255]) < 0.01


def test_flash_detector_fires_on_spike_only():
    d = FlashDetector(min_ratio=0.012, jump=3.0, cooldown_s=0.7)
    t = 0.0
    for _ in range(30):  # спокойный фон с жёлтым UI
        t += 0.033
        assert not d.update(0.006, t)
    t += 0.033
    assert d.update(0.06, t)
    t += 0.033
    assert not d.update(0.06, t)  # кулдаун
    for _ in range(40):
        t += 0.033
        d.update(0.006, t)
    assert d.update(0.07, t + 0.033)


def test_portrait_matching():
    rng = np.random.default_rng(1)
    def face(color):
        img = np.full((90, 90, 3), color, np.uint8)
        return np.clip(img + rng.integers(-15, 15, img.shape), 0, 255).astype(np.uint8)
    refs = {"yixuan": portrait_hist(face((230, 230, 240))),
            "fufu": portrait_hist(face((20, 190, 250))),
            "lucia": portrait_hist(face((200, 150, 60)))}
    name, score = match_portrait(face((25, 185, 245)), refs)
    assert name == "fufu" and score > 0.5


def test_full_frame_analysis():
    cfg = Config(user_path="/nonexistent/user.json")
    W, H = 2560, 1080
    frame = np.full((H, W, 3), 30, np.uint8)
    def paint(name, color, fill=1.0):
        x, y, w, h = cfg.rois[name]
        x0, y0, ww, hh = int(x * W), int(y * H), int(w * W), int(h * H)
        frame[y0:y0 + hh, x0:x0 + int(ww * fill)] = color
    paint("team_hp", (60, 230, 140))  # зелёная полоса HP своего персонажа
    obs = FrameAnalyzer(cfg).analyze(frame, 1.0)
    assert obs.in_combat_raw and obs.daze is None  # обычные враги: оглушения сверху нет
    paint("enemy_hp", RED)
    paint("enemy_daze", ORANGE, 0.6)
    obs = FrameAnalyzer(cfg).analyze(frame, 1.0)
    assert obs.in_combat_raw
    assert abs(obs.daze - 0.6) < 0.02

    calm = np.full((H, W, 3), 30, np.uint8)
    obs2 = FrameAnalyzer(cfg).analyze(calm, 1.0)
    assert not obs2.in_combat_raw and obs2.daze is None


def test_red_pillar_is_not_an_hp_bar():
    lo, hi = [170, 120, 120], [8, 255, 255]
    img = np.full((20, 400, 3), 25, np.uint8)
    img[:, 200:260] = RED  # вертикальная колонна посреди зоны
    assert bar_fill(img, lo, hi) == 0.0
    low_hp = bar(0.12, color=RED)  # у врага 12% HP — бой всё равно виден
    assert abs(bar_fill(low_hp, lo, hi) - 0.12) < 0.01


FIX = Path(__file__).resolve().parent / "fixtures"


def load_2560(name):
    """Скрины прислал игрок в 1280x540; растягиваем до 2560x1080, как его экран."""
    img = Image.open(FIX / name).convert("RGB").resize((2560, 1080), Image.Resampling.BICUBIC)
    return np.ascontiguousarray(np.asarray(img)[..., ::-1])  # RGB -> BGR, как с экрана


def test_real_combat_screenshot():
    cfg = Config(user_path="/nonexistent/user.json")
    obs = FrameAnalyzer(cfg).analyze(load_2560("combat_lucia.jpg"), 0.0)
    assert obs.in_combat_raw
    assert obs.daze is None  # бой с обычными врагами, полосы босса нет
    assert not obs.ult_ready  # ульта на скрине серая
    assert obs.active == "lucia"


def test_real_town_screenshot_is_not_combat():
    cfg = Config(user_path="/nonexistent/user.json")
    obs = FrameAnalyzer(cfg).analyze(load_2560("town.jpg"), 0.0)
    assert not obs.in_combat_raw
    assert obs.active is None
