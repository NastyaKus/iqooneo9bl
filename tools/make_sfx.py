#!/usr/bin/env python3
"""Синтезирует звуковые эффекты и эмбиенты для «Нас двое» (numpy + ffmpeg).

Запуск: python3 tools/make_sfx.py
Пишет OGG в novel/game/audio/sfx и novel/game/audio/amb.
"""
import os
import subprocess
import tempfile
import wave

import numpy as np

SR = 44100
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "novel", "game", "audio")
rng = np.random.default_rng(2013)


# ---------------------------------------------------------------- утилиты
def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def white(sec):
    return rng.uniform(-1, 1, int(sec * SR))


def band(x, lo=None, hi=None):
    """Полосовой фильтр через FFT."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo:
        m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi:
        m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))


def pink(sec):
    x = white(sec)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X /= np.sqrt(np.maximum(f, 20))
    return norm(np.fft.irfft(X, len(x)))


def env_exp(sec, decay):
    return np.exp(-t_axis(sec) / decay)


def adsr(n, a=0.01, r=0.05):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def place(buf, x, at):
    i = int(at * SR)
    j = min(len(buf), i + len(x))
    buf[i:j] += x[: j - i]


def loopify(x, fade=1.0):
    """Делает петлю без щелчка: хвост накладывается на начало."""
    n = int(fade * SR)
    head, body, tail = x[:n], x[n:-n], x[-n:]
    w = np.linspace(0, 1, n)
    return np.concatenate([head * w + tail * (1 - w), body])


def write(x, sub, name, stereo_width=0.0, q=3):
    x = np.clip(x, -1, 1)
    if stereo_width:
        d = int(stereo_width * SR)
        left, right = x, np.concatenate([np.zeros(d), x[:-d]]) if d else x
        data = np.stack([left, right], 1)
        ch = 2
    else:
        data = x[:, None]
        ch = 1
    pcm = (data * 32767).astype(np.int16)
    out = os.path.join(ROOT, sub, name + ".ogg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        with wave.open(tf.name, "wb") as w:
            w.setnchannels(ch)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tf.name, "-c:a", "libvorbis", "-q:a", str(q), out], check=True)
        os.unlink(tf.name)
    print("  ", sub + "/" + name + ".ogg", "%.1fs" % (len(x) / SR))


def thump(freq=55, sec=0.25, decay=0.07):
    t = t_axis(sec)
    f = freq * (1 + 1.5 * np.exp(-t / 0.02))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env_exp(sec, decay)


def click(sec=0.012, hi=6000):
    x = band(white(sec), 800, hi) * env_exp(sec, 0.002)
    return norm(x, 0.8)


# ---------------------------------------------------------------- эффекты
def heartbeat(bpm, sec):
    buf = np.zeros(int(sec * SR))
    beat = 60 / bpm
    k = 0.0
    while k < sec - 0.4:
        place(buf, thump(52, 0.3, 0.08) * 1.0, k)
        place(buf, thump(46, 0.3, 0.07) * 0.7, k + 0.22 * (beat / 0.5) ** 0.3)
        k += beat
    return norm(band(buf, None, 300), 0.85)


def sfx():
    print("SFX:")
    # глитч-помеха
    x = band(white(0.7), 300, 9000)
    crack = (rng.random(len(x)) > 0.996) * rng.uniform(-1, 1, len(x)) * 3
    am = (np.sin(2 * np.pi * 37 * t_axis(0.7)) > 0) * 0.6 + 0.4
    write(norm((x * am + crack) * adsr(len(x), 0.005, 0.1), 0.7), "sfx", "static_short")
    write(norm(band(white(4.0), 200, 7000) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t_axis(4.0))), 0.4), "sfx", "static_long")

    write(heartbeat(118, 60 / 118 * 8), "sfx", "heartbeat_fast")
    write(heartbeat(58, 60 / 58 * 6), "sfx", "heartbeat_slow")

    # SMS: два коротких писка «старой нокии»
    def beep(f, sec):
        t = t_axis(sec)
        s = np.sign(np.sin(2 * np.pi * f * t)) * 0.3 + np.sin(2 * np.pi * f * t) * 0.7
        return band(s, 200, 5000) * adsr(len(t), 0.003, 0.02)
    buf = np.zeros(int(0.55 * SR))
    place(buf, beep(1760, 0.09), 0.0)
    place(buf, beep(1320, 0.09), 0.13)
    place(buf, beep(1760, 0.14), 0.26)
    write(norm(buf, 0.5), "sfx", "sms")

    write(np.concatenate([click(0.02), np.zeros(2000)]) * 0.6, "sfx", "key_click")
    write(np.concatenate([click(0.015, 4000), np.zeros(1000), click(0.01, 3000) * 0.5, np.zeros(2000)]) * 0.7, "sfx", "mouse_click")

    # клавиатура: неровная печать
    sec = 4.0
    buf = np.zeros(int(sec * SR))
    k = 0.05
    while k < sec - 0.1:
        place(buf, click(0.02, rng.uniform(2500, 6000)) * rng.uniform(0.3, 0.8), k)
        k += rng.choice([0.07, 0.09, 0.11, 0.14, 0.18, 0.35], p=[0.25, 0.25, 0.2, 0.15, 0.1, 0.05])
    write(norm(buf, 0.5), "sfx", "keyboard")

    # вибрация телефона на столе
    sec = 2.2
    buf = np.zeros(int(sec * SR))
    t = t_axis(0.9)
    buzz = np.sin(2 * np.pi * 165 * t) + 0.5 * np.sign(np.sin(2 * np.pi * 165 * t + 0.3))
    rattle = band(white(0.9), 1500, 5000) * (np.sin(2 * np.pi * 82 * t) > 0.7)
    place(buf, (buzz * 0.6 + rattle * 0.5) * adsr(len(t), 0.02, 0.05), 0.0)
    write(norm(band(buf, 80, 6000), 0.7), "sfx", "phone_vibrate")

    # звон «тепла» — мягкий колокольчик
    t = t_axis(2.8)
    bell = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
               [(523.25, 1.0, 1.3), (1046.5, 0.4, 0.8), (1569.8, 0.2, 0.5), (2637, 0.08, 0.3)])
    write(norm(bell * adsr(len(t), 0.004, 0.3), 0.45), "sfx", "chime_soft")
    write(norm(thump(70, 0.5, 0.12) + band(white(0.5), 100, 800) * env_exp(0.5, 0.03) * 0.3, 0.6), "sfx", "thud_soft")

    # перелистывание страницы
    sec = 0.8
    sw = band(white(sec), 1200, 9000) * np.sin(np.pi * np.linspace(0, 1, int(sec * SR))) ** 2
    write(norm(sw * (0.5 + 0.5 * rng.random(len(sw))), 0.4), "sfx", "page_turn")

    # стук в дверь
    buf = np.zeros(int(1.6 * SR))
    for k, a in [(0.0, 1.0), (0.22, 0.9), (0.44, 1.0)]:
        hit = band(white(0.25), 60, 1200) * env_exp(0.25, 0.018) + thump(95, 0.25, 0.04) * 0.8
        place(buf, hit * a, k)
    write(norm(buf, 0.85), "sfx", "door_knock")

    # советский электрический звонок
    sec = 1.4
    t = t_axis(sec)
    tone = np.sign(np.sin(2 * np.pi * 820 * t)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 50 * t)))
    write(norm(band(tone, 300, 4000) * adsr(len(t), 0.01, 0.08), 0.45), "sfx", "doorbell")

    # скрип двери
    sec = 1.8
    t = t_axis(sec)
    f0 = 210 + 120 * np.sin(2 * np.pi * 0.35 * t) + 30 * rng.standard_normal(len(t)).cumsum() / 900
    ph = 2 * np.pi * np.cumsum(f0) / SR
    saw = (ph / (2 * np.pi)) % 1 * 2 - 1
    stick = (np.sin(2 * np.pi * 23 * t) > 0.2).astype(float)
    creak = band(saw * stick, 400, 3500) * np.sin(np.pi * np.linspace(0, 1, len(t)))
    write(norm(creak, 0.45), "sfx", "door_creak")
    buf = np.zeros(int(1.2 * SR))
    place(buf, thump(60, 0.6, 0.12) + band(white(0.6), 80, 2000) * env_exp(0.6, 0.05) * 0.6, 0.0)
    place(buf, click(0.03, 3000) * 0.4, 0.12)
    write(norm(buf, 0.8), "sfx", "door_close")

    # таблетки в блистере / баночке
    buf = np.zeros(int(0.9 * SR))
    for _ in range(26):
        place(buf, click(0.008, rng.uniform(4000, 9000)) * rng.uniform(0.2, 0.9), rng.uniform(0.0, 0.75))
    write(norm(buf, 0.6), "sfx", "pills")

    # зажигалка
    buf = np.zeros(int(1.4 * SR))
    place(buf, click(0.02, 7000), 0.0)
    place(buf, band(white(0.15), 2000, 9000) * env_exp(0.15, 0.03) * 0.8, 0.05)
    fl = band(white(1.1), 80, 900) * np.sin(np.pi * np.linspace(0, 1, int(1.1 * SR))) * 0.4
    place(buf, fl, 0.15)
    write(norm(buf, 0.6), "sfx", "lighter")

    # часы
    buf = np.zeros(int(2.0 * SR))
    place(buf, click(0.01, 5000), 0.0)
    place(buf, click(0.01, 3500) * 0.7, 1.0)
    write(norm(buf, 0.45), "sfx", "clock_tick")

    # шаги
    buf = np.zeros(int(3.0 * SR))
    for k in np.arange(0.1, 2.8, 0.62):
        place(buf, band(white(0.2), 60, 1500) * env_exp(0.2, 0.03) + thump(80, 0.2, 0.03) * 0.6, k + rng.uniform(-0.03, 0.03))
    write(norm(buf, 0.6), "sfx", "footsteps")

    # шёпот: шум с «формантами», без слов
    sec = 2.4
    t = t_axis(sec)
    n = white(sec)
    wh = sum(band(n, f * 0.85, f * 1.15) * (0.5 + 0.5 * np.sin(2 * np.pi * r * t + p)) for f, r, p in
             [(700, 3.1, 0.0), (1200, 4.3, 1.0), (2500, 5.7, 2.0), (3300, 2.2, 0.5)])
    syll = (np.sin(2 * np.pi * 3.4 * t) > -0.2).astype(float)
    write(norm(wh * syll * np.sin(np.pi * np.linspace(0, 1, len(t))), 0.35), "sfx", "whisper", stereo_width=0.012)

    # удар звона в ушах
    t = t_axis(5.0)
    tin = np.sin(2 * np.pi * 7200 * t + 0.4 * np.sin(2 * np.pi * 0.6 * t)) * np.exp(-t / 2.2)
    write(norm(tin * adsr(len(t), 0.01, 0.5), 0.25), "sfx", "tinnitus_hit")

    # короткие гудки «занято»
    buf = np.zeros(int(2.6 * SR))
    for k in np.arange(0, 2.4, 0.7):
        tt = t_axis(0.35)
        place(buf, np.sin(2 * np.pi * 425 * tt) * adsr(len(tt), 0.005, 0.01), k)
    write(norm(buf, 0.35), "sfx", "busy_tone")

    # глубокий удар (для финала главы)
    t = t_axis(5.0)
    boom = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-t / 0.3)) / SR) * np.exp(-t / 1.8)
    boom += band(white(5.0), 30, 300) * np.exp(-t / 0.8) * 0.4
    write(norm(boom, 0.9), "sfx", "boom")

    # чайник / вода из крана — нет. Стакан на стол:
    buf = np.zeros(int(0.8 * SR))
    tt = t_axis(0.6)
    glass = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / d) for f, a, d in [(2100, 1, 0.12), (3400, 0.5, 0.07), (5200, 0.3, 0.05)])
    place(buf, glass, 0.0)
    place(buf, click(0.01) * 0.5, 0.0)
    write(norm(buf, 0.4), "sfx", "glass")


# ---------------------------------------------------------------- эмбиенты
def amb():
    print("AMB:")
    sec = 24
    t = t_axis(sec)
    room = band(pink(sec), 40, 1500) * 0.25 + np.sin(2 * np.pi * 50 * t) * 0.02 + np.sin(2 * np.pi * 100 * t) * 0.01
    write(norm(loopify(room, 2.0), 0.3), "amb", "room_tone")

    hum = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f, a in [(50, 1), (100, 0.6), (150, 0.25), (200, 0.15), (300, 0.05)])
    hum *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t)
    hum += band(white(sec), 200, 2000) * 0.03
    write(norm(loopify(hum, 2.0), 0.28), "amb", "fridge")

    # дождь со снегом по стеклу
    sec = 30
    t = t_axis(sec)
    r = band(pink(sec), 300, 6000) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.05 * t))
    drops = np.zeros(len(t))
    for _ in range(900):
        place(drops, click(0.006, rng.uniform(2000, 8000)) * rng.uniform(0.05, 0.4), rng.uniform(0, sec - 0.1))
    write(norm(loopify(r * 0.6 + drops, 2.5), 0.5), "amb", "rain", stereo_width=0.009)

    # улица: ветер + далёкие машины
    sec = 40
    t = t_axis(sec)
    wind = band(pink(sec), 60, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t + 1) * np.sin(2 * np.pi * 0.023 * t))
    cars = np.zeros(len(t))
    for k in [5, 17, 29]:
        d = 5.0
        cw = band(pink(d), 80, 1200) * np.sin(np.pi * np.linspace(0, 1, int(d * SR))) ** 2
        place(cars, cw * 0.7, k)
    write(norm(loopify(wind + cars, 3.0), 0.45), "amb", "street", stereo_width=0.011)

    # вентилятор компьютера
    sec = 20
    t = t_axis(sec)
    fan = band(pink(sec), 150, 3000) * 0.5 + np.sin(2 * np.pi * 115 * t) * 0.08 + np.sin(2 * np.pi * 7400 * t) * 0.004
    write(norm(loopify(fan, 2.0), 0.25), "amb", "pc_fan")

    # лампа дневного света
    sec = 20
    t = t_axis(sec)
    buzz = sum(a * np.sign(np.sin(2 * np.pi * f * t)) for f, a in [(100, 1), (200, 0.3)])
    flick = np.ones(len(t))
    for _ in range(6):
        i = rng.integers(0, len(t) - 6000)
        flick[i:i + rng.integers(800, 5000)] = 0.2
    write(norm(loopify(band(buzz, 80, 1800) * flick, 1.5), 0.2), "amb", "fluorescent")

    # звон в ушах (петля)
    sec = 16
    t = t_axis(sec)
    tin = np.sin(2 * np.pi * (6400 * t + 30 * np.sin(2 * np.pi * 0.21 * t) / (2 * np.pi * 0.21)))
    tin *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t)
    write(norm(loopify(tin, 2.0), 0.12), "amb", "tinnitus")

    # гул подъезда: низкий дрон + капли
    sec = 24
    t = t_axis(sec)
    stair = band(pink(sec), 30, 400) * 0.6
    for _ in range(14):
        place(stair, click(0.01, 2500) * 0.15, rng.uniform(0, sec - 0.2))
    write(norm(loopify(stair, 2.0), 0.35), "amb", "stairwell")

    # «внутри головы»: давящий низкий дрон с биением
    sec = 30
    t = t_axis(sec)
    drone = np.sin(2 * np.pi * 55 * t) + np.sin(2 * np.pi * 55.7 * t) + 0.5 * np.sin(2 * np.pi * 110.4 * t)
    drone = drone * 0.5 + band(pink(sec), 40, 300) * 0.5
    write(norm(loopify(drone, 3.0), 0.4), "amb", "inner", stereo_width=0.02)


def sfx_ch2():
    print("SFX ch2:")
    # куранты: перезвон + 12 ударов (укороченно: пауза 1.6с)
    def bell(f, sec, dec):
        t = t_axis(sec)
        return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (dec * d)) for m, a, d in
                   [(1, 1.0, 1.0), (2.01, 0.5, 0.6), (2.76, 0.35, 0.45), (5.4, 0.15, 0.25)])
    buf = np.zeros(int(23 * SR))
    for k, f in enumerate([523, 659, 587, 392]):
        place(buf, bell(f, 2.5, 1.0) * 0.5, k * 0.55)
    for k in range(12):
        place(buf, bell(196, 3.0, 1.4), 3.0 + k * 1.6)
    write(norm(band(buf, 60, 6000), 0.7), "sfx", "kuranty")

    # бенгальский огонь
    sec = 6.0
    buf = np.zeros(int(sec * SR))
    for _ in range(2200):
        place(buf, click(0.004, rng.uniform(3000, 10000)) * rng.uniform(0.05, 0.5), rng.uniform(0, sec - 0.05))
    buf += band(white(sec), 2000, 9000) * 0.05
    write(norm(loopify(buf, 0.5), 0.35), "sfx", "sparkler")

    # разбитое стекло
    buf = np.zeros(int(1.6 * SR))
    place(buf, thump(90, 0.3, 0.05), 0.0)
    for _ in range(60):
        t = t_axis(0.3)
        f = rng.uniform(2500, 7500)
        place(buf, np.sin(2 * np.pi * f * t) * np.exp(-t / rng.uniform(0.02, 0.1)) * rng.uniform(0.1, 0.5), rng.uniform(0.0, 0.9))
    place(buf, band(white(0.5), 1500, 9000) * env_exp(0.5, 0.08), 0.0)
    write(norm(buf, 0.8), "sfx", "glass_break")

    # стук по батарее (три удара, металл)
    buf = np.zeros(int(1.8 * SR))
    for k in range(3):
        t = t_axis(0.5)
        hit = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in [(410, 1, 0.12), (1130, 0.6, 0.08), (2270, 0.3, 0.05)])
        place(buf, hit, k * 0.45)
        place(buf, click(0.01, 4000) * 0.5, k * 0.45)
    write(norm(band(buf, 150, 6000), 0.7), "sfx", "radiator_knock")

    # бормотание телевизора за стеной
    sec = 24
    t = t_axis(sec)
    n = white(sec)
    voice = sum(band(n, f * 0.8, f * 1.2) * (0.5 + 0.5 * np.sin(2 * np.pi * r * t + p)) for f, r, p in
                [(300, 2.7, 0), (800, 3.9, 1), (1600, 5.1, 2)])
    voice *= (np.sin(2 * np.pi * 0.4 * t) > -0.3)
    write(norm(loopify(band(voice, 150, 2500), 2.0), 0.3), "amb", "tv")

    # вороны
    buf = np.zeros(int(8 * SR))
    for k in [0.5, 1.1, 4.2, 6.0, 6.5]:
        t = t_axis(0.35)
        f0 = 700 * (1 - 0.3 * t / 0.35)
        caw = np.sign(np.sin(2 * np.pi * np.cumsum(f0) / SR)) * np.sin(np.pi * t / 0.35)
        place(buf, band(caw, 400, 3000) * rng.uniform(0.3, 0.7), k)
    buf += band(pink(8), 80, 1000) * 0.15
    write(norm(loopify(buf, 1.0), 0.4), "amb", "crows")


if __name__ == "__main__":
    import sys
    if "--ch2" in sys.argv:
        sfx_ch2()
    else:
        sfx()
        amb()
        sfx_ch2()
