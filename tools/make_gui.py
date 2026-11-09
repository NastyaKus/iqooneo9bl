#!/usr/bin/env python3
"""Генерирует серые GUI-текстуры и служебные картинки для «Нас двое».

Запуск:  python3 tools/make_gui.py
Пишет в novel/game/gui и novel/game/images/fx, novel/game/images/placeholder.
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "novel", "game")
GUI = os.path.join(ROOT, "gui")
FX = os.path.join(ROOT, "images", "fx")
PH = os.path.join(ROOT, "images", "placeholder")
FONTS = os.path.join(ROOT, "fonts")

W, H = 1920, 1080
rng = np.random.default_rng(1311)


def save(img, *path):
    p = os.path.join(*path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p, optimize=True)
    print("  ", os.path.relpath(p, ROOT))


def noise(w, h, lo, hi):
    return rng.integers(lo, hi, (h, w), dtype=np.uint8)


def vignette_mask(w, h, power=2.2, strength=1.0):
    y, x = np.mgrid[0:h, 0:w]
    nx = (x - w / 2) / (w / 2)
    ny = (y - h / 2) / (h / 2)
    d = np.sqrt(nx ** 2 * 0.85 + ny ** 2)
    v = np.clip(d / 1.25, 0, 1) ** power
    return (v * 255 * strength).clip(0, 255).astype(np.uint8)


def grey_bg(w, h, base=26, spread=10, blur=1.2, vig=0.9):
    n = noise(w, h, base - spread, base + spread).astype(np.float32)
    img = Image.fromarray(n.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(img).astype(np.float32)
    # тусклые вертикальные потёки, как на старых обоях
    streaks = rng.normal(0, 1, w).cumsum()
    streaks = (streaks - streaks.min()) / (np.ptp(streaks) + 1e-6)
    a += (streaks[None, :] - 0.5) * 6
    a -= vignette_mask(w, h).astype(np.float32) / 255 * base * vig
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "L").convert("RGB")


def main():
    print("GUI:")
    # Фоны меню
    mm = grey_bg(W, H, base=30, spread=9)
    d = ImageDraw.Draw(mm)
    # еле заметное окно-прямоугольник: рама окна хрущёвки
    for i, alpha in enumerate([10, 7, 4]):
        d.rectangle([1180 - i * 3, 160 - i * 3, 1640 + i * 3, 760 + i * 3], outline=(38 + alpha,) * 3, width=2)
    d.line([1410, 160, 1410, 760], fill=(40, 40, 40), width=3)
    d.line([1180, 420, 1640, 420], fill=(40, 40, 40), width=3)
    mm = mm.filter(ImageFilter.GaussianBlur(1.5))
    save(mm, GUI, "main_menu.png")
    save(grey_bg(W, H, base=22, spread=7), GUI, "game_menu.png")

    # Оверлеи
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = np.zeros((H, W), np.float32)
    x = np.linspace(1, 0, W)
    a[:] = (x ** 1.6 * 200)[None, :]
    ov.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    save(ov, GUI, "overlay", "main_menu.png")
    gm = Image.new("RGBA", (W, H), (8, 8, 8, 0))
    a = np.zeros((H, W), np.float32)
    a[:, :640] = 210
    a[:, 640:700] = np.linspace(210, 120, 60)[None, :]
    a[:, 700:] = 120
    gm.putalpha(Image.fromarray(a.astype(np.uint8)))
    save(gm, GUI, "overlay", "game_menu.png")
    save(Image.new("RGBA", (W, H), (0, 0, 0, 190)), GUI, "overlay", "confirm.png")

    # Текстбокс: тёмная полоса снизу с мягким верхним краем и зерном
    th = 278
    tb = np.zeros((th, W, 4), np.uint8)
    g = noise(W, th, 12, 22)
    tb[..., 0] = g
    tb[..., 1] = g
    tb[..., 2] = g
    alpha = np.ones((th, W), np.float32) * 225
    fade = 70
    alpha[:fade] = (np.linspace(0, 1, fade) ** 1.5 * 225)[:, None]
    tb[..., 3] = alpha.astype(np.uint8)
    tbi = Image.fromarray(tb, "RGBA")
    dd = ImageDraw.Draw(tbi)
    dd.line([200, fade + 4, W - 200, fade + 4], fill=(90, 90, 90, 120), width=1)
    save(tbi, GUI, "textbox.png")
    save(tbi.resize((W, int(th * 1.25))), GUI, "phone", "textbox.png")

    nb = Image.new("RGBA", (300, 54), (0, 0, 0, 0))
    dn = ImageDraw.Draw(nb)
    dn.rectangle([0, 50, 300, 52], fill=(150, 150, 150, 140))
    save(nb, GUI, "namebox.png")

    # Кнопки выбора
    for name, fill, line in [("choice_idle_background", 20, 70), ("choice_hover_background", 48, 170)]:
        cw, ch = 1185, 66
        b = Image.new("RGBA", (cw, ch), (fill, fill, fill, 215))
        db = ImageDraw.Draw(b)
        db.line([0, 0, cw, 0], fill=(line, line, line, 200))
        db.line([0, ch - 1, cw, ch - 1], fill=(line, line, line, 200))
        db.rectangle([0, 0, 3, ch], fill=(line, line, line, 255))
        save(b, GUI, "button", name + ".png")
        save(b.resize((int(cw * 1.4), int(ch * 1.3))), GUI, "phone", "button", name + ".png")

    fr = Image.new("RGBA", (120, 120), (14, 14, 14, 235))
    df = ImageDraw.Draw(fr)
    df.rectangle([0, 0, 119, 119], outline=(90, 90, 90, 255), width=2)
    save(fr, GUI, "frame.png")

    # Иконка окна
    ic = Image.new("RGBA", (256, 256), (18, 18, 18, 255))
    di = ImageDraw.Draw(ic)
    try:
        f = ImageFont.truetype(os.path.join(FONTS, "PTSerif-Regular.ttf"), 120)
        di.text((128, 128), "ия", font=f, fill=(200, 200, 200, 255), anchor="mm")
    except OSError:
        pass
    save(ic, GUI, "window_icon.png")

    print("FX:")
    # Зерно: 4 кадра, полупрозрачный шум
    for k in range(4):
        n = noise(960, 540, 0, 255)
        a = (np.abs(rng.normal(0, 1, (540, 960))) * 22).clip(0, 60).astype(np.uint8)
        img = Image.merge("RGBA", [Image.fromarray(n)] * 3 + [Image.fromarray(a)])
        save(img, FX, f"grain{k}.png")

    v = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    v.putalpha(Image.fromarray(vignette_mask(W, H, power=2.6, strength=0.9)))
    save(v, FX, "vignette.png")

    # Полосы сканлайнов для глитч-оверлея
    sl = np.zeros((H, W, 4), np.uint8)
    sl[::3, :, 3] = 26
    save(Image.fromarray(sl, "RGBA"), FX, "scanlines.png")

    # Кольцо для мини-игры форсинга
    R = 512
    ring = Image.new("RGBA", (R, R), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ring)
    dr.ellipse([16, 16, R - 16, R - 16], outline=(220, 220, 220, 255), width=6)
    ring = ring.filter(ImageFilter.GaussianBlur(2.5))
    save(ring, FX, "ring.png")
    glow = Image.new("RGBA", (R, R), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    for i in range(60, 0, -1):
        c = int(200 * (1 - i / 60) ** 2)
        dg.ellipse([R / 2 - i * 4, R / 2 - i * 4, R / 2 + i * 4, R / 2 + i * 4], fill=(230, 230, 230, c // 6))
    glow = glow.filter(ImageFilter.GaussianBlur(12))
    save(glow, FX, "glow.png")
    dot = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    ImageDraw.Draw(dot).ellipse([20, 20, 44, 44], outline=(230, 230, 230, 230), width=3)
    save(dot.filter(ImageFilter.GaussianBlur(0.8)), FX, "spot.png")

    # Бумага для тетради (в клетку)
    pw, ph = 1100, 1000
    pa = noise(pw, ph, 200, 218).astype(np.float32)
    paper = Image.fromarray(pa.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8)).convert("RGB")
    dp = ImageDraw.Draw(paper)
    for x in range(40, pw, 34):
        dp.line([x, 0, x, ph], fill=(176, 176, 176), width=1)
    for y in range(40, ph, 34):
        dp.line([0, y, pw, y], fill=(176, 176, 176), width=1)
    dp.line([110, 0, 110, ph], fill=(140, 140, 140), width=2)
    pa = np.asarray(paper).astype(np.float32)
    pa -= vignette_mask(pw, ph, power=3.0)[..., None].astype(np.float32) / 255 * 70
    save(Image.fromarray(pa.clip(0, 255).astype(np.uint8)), FX, "paper.png")

    # Экран телефона 2013 года (корпус)
    pw, ph = 620, 1000
    body = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    db = ImageDraw.Draw(body)
    db.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=70, fill=(16, 16, 16, 250), outline=(70, 70, 70, 255), width=4)
    db.rounded_rectangle([34, 110, pw - 35, ph - 120], radius=6, fill=(30, 30, 30, 255), outline=(50, 50, 50, 255), width=2)
    db.ellipse([pw / 2 - 34, ph - 95, pw / 2 + 34, ph - 27], outline=(70, 70, 70, 255), width=3)
    db.rounded_rectangle([pw / 2 - 60, 50, pw / 2 + 60, 60], radius=5, fill=(40, 40, 40, 255))
    save(body, FX, "phone.png")

    # Заглушки спрайтов: женский силуэт
    print("PLACEHOLDER:")
    sw, sh = 760, 1040
    for name, shade in [("silhouette_vera", 70), ("silhouette_ia", 110)]:
        s = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        ds = ImageDraw.Draw(s)
        c = (shade, shade, shade, 235)
        ds.ellipse([sw / 2 - 105, 90, sw / 2 + 105, 340], fill=c)            # голова
        if name.endswith("ia"):
            ds.polygon([(sw / 2 - 125, 170), (sw / 2 + 125, 170), (sw / 2 + 165, 640), (sw / 2 - 165, 640)], fill=c)  # длинные волосы
        ds.rectangle([sw / 2 - 45, 320, sw / 2 + 45, 400], fill=c)              # шея
        ds.rounded_rectangle([sw / 2 - 230, 380, sw / 2 + 230, sh + 60], radius=150, fill=c)  # плечи/тело
        s = s.filter(ImageFilter.GaussianBlur(3))
        save(s, PH, name + ".png")


if __name__ == "__main__":
    random.seed(1311)
    main()


def mirror_phone():
    """Мобильный вариант GUI ищет картинки в gui/phone/... — дублируем недостающие."""
    import shutil
    for dirpath, _, files in os.walk(GUI):
        rel = os.path.relpath(dirpath, GUI)
        if rel.split(os.sep)[0] == "phone":
            continue
        for fn in files:
            if not fn.endswith(".png"):
                continue
            dst = os.path.join(GUI, "phone", rel, fn)
            if not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(os.path.join(dirpath, fn), dst)


if __name__ == "__main__":
    mirror_phone()
