## Визуальные эффекты: серый мир, зерно, виньетка, глитч, тряска, порча текста.

init -20 python:

    # --- Глитч-шейдер: полосы со сдвигом + расслоение каналов + сканлайны -------------
    renpy.register_shader("nas.glitch", variables="""
        uniform float u_glitch;
        uniform float u_time;
        uniform sampler2D tex0;
        varying vec2 v_tex_coord;
    """, fragment_250="""
        if (u_glitch > 0.0) {
            float gt = floor(u_time * 15.0);
            float band = floor(v_tex_coord.y * 26.0);
            float r = fract(sin(band * 12.9898 + gt * 78.233) * 43758.5453);
            float shift = 0.0;
            if (r > 1.0 - 0.45 * u_glitch) {
                shift = (r - 0.5) * 0.10 * u_glitch;
            }
            vec2 uv = vec2(clamp(v_tex_coord.x + shift, 0.0, 1.0), v_tex_coord.y);
            float sp = 0.008 * u_glitch;
            vec4 c = texture2D(tex0, uv);
            vec4 ca = texture2D(tex0, vec2(clamp(uv.x + sp, 0.0, 1.0), uv.y));
            vec4 cb = texture2D(tex0, vec2(clamp(uv.x - sp, 0.0, 1.0), uv.y));
            float line = step(0.5, fract(v_tex_coord.y * 360.0)) * 0.10 * u_glitch;
            gl_FragColor = vec4(ca.r - line, c.g - line, cb.b - line, c.a);
        }
    """)

    # --- «Дыхание» картинки: едва заметное колыхание по горизонтали ------------------
    renpy.register_shader("nas.wobble", variables="""
        uniform float u_wobble;
        uniform float u_time;
        uniform sampler2D tex0;
        varying vec2 v_tex_coord;
    """, fragment_250="""
        if (u_wobble > 0.0) {
            vec2 uv = v_tex_coord;
            uv.x += sin(uv.y * 18.0 + u_time * 1.7) * 0.0025 * u_wobble;
            uv.y += cos(uv.x * 11.0 + u_time * 1.3) * 0.0015 * u_wobble;
            gl_FragColor = texture2D(tex0, clamp(uv, 0.0, 1.0));
        }
    """)

## Весь мир серый. Применяется ко всему слою master — то есть к любому арту,
## который пришлёт Кирилл, даже цветному.
transform grey_world:
    matrixcolor SaturationMatrix(0.0) * ContrastMatrix(1.06) * BrightnessMatrix(-0.025)

## Чуть «светлее» мира — только для Ии на поздних этапах.
transform ia_light:
    matrixcolor SaturationMatrix(0.0) * BrightnessMatrix(0.06)

init 1 python:
    config.layer_transforms["master"] = [grey_world]

## ---------------------------------------------------------------- камеры
transform cam_glitch(s=0.7):
    mesh True
    shader "nas.glitch"
    u_glitch s
    pause 0
    repeat

transform cam_wobble(s=1.0):
    mesh True
    shader "nas.wobble"
    u_wobble s
    pause 0
    repeat

transform cam_shake(a=10, t=0.45):
    xoffset 0 yoffset 0
    linear 0.04 xoffset a yoffset (-a // 2)
    linear 0.04 xoffset (-a) yoffset (a // 3)
    linear 0.04 xoffset (a // 2) yoffset (a // 2)
    linear 0.04 xoffset (-a // 2) yoffset (-a // 3)
    linear 0.04 xoffset 0 yoffset 0
    repeat

transform cam_breath:
    anchor (0.5, 0.5) pos (0.5, 0.5)
    ease 2.6 zoom 1.025
    ease 2.6 zoom 1.0
    repeat

transform cam_tilt:
    anchor (0.5, 0.5) pos (0.5, 0.5)
    ease 6.0 rotate 0.8 zoom 1.04
    ease 6.0 rotate -0.6 zoom 1.03
    repeat

transform cam_dark(a=0.55):
    matrixcolor BrightnessMatrix(-a)

## ---------------------------------------------------------------- спрайты
transform ghost(a=0.45):
    alpha 0.0 blur 18
    ease 1.6 alpha a blur 10
    block:
        ease 2.2 alpha (a - 0.12) blur 12
        ease 2.2 alpha a blur 9
        repeat

transform flicker:
    alpha 1.0
    pause 0.08
    alpha 0.2
    pause 0.05
    alpha 1.0
    pause renpy.random.uniform(0.6, 2.4)
    repeat

transform sway:
    ease 3.0 xoffset 6
    ease 3.0 xoffset -6
    repeat

transform close_up:
    anchor (0.5, 0.25) pos (0.5, 0.25)
    ease 0.6 zoom 1.35 ypos 0.18

transform from_dark:
    matrixcolor BrightnessMatrix(-1.0)
    ease 2.5 matrixcolor BrightnessMatrix(0.0)

## Позиции спрайтов (по умолчанию высота ~1040 из 1080)
transform pos_center:
    xalign 0.5 yalign 1.0
transform pos_left:
    xalign 0.22 yalign 1.0
transform pos_right:
    xalign 0.78 yalign 1.0

## ---------------------------------------------------------------- переходы
define flash = Fade(0.05, 0.0, 0.35, color="#ddd")
define blackout = Fade(0.6, 0.6, 0.6)
define longfade = Fade(1.5, 1.0, 1.5)
define slowdiss = Dissolve(1.5)

## ---------------------------------------------------------------- оверлей: зерно + виньетка
image grain_anim:
    "images/fx/grain0.png"
    zoom 2.0
    pause 0.07
    "images/fx/grain1.png"
    zoom 2.0
    pause 0.07
    "images/fx/grain2.png"
    zoom 2.0
    pause 0.07
    "images/fx/grain3.png"
    zoom 2.0
    pause 0.07
    repeat

default persistent.fx_grain = True

screen nas_overlay():
    zorder 50
    if persistent.fx_grain:
        add "images/fx/vignette.png"
        add "grain_anim" alpha 0.55

init python:
    config.overlay_screens.append("nas_overlay")

## ---------------------------------------------------------------- python-помощники
init python:

    import random as _nas_random

    def glitch(t=0.35, s=0.8, sound=True):
        """Короткий глитч всей сцены."""
        if sound:
            renpy.sound.play("audio/sfx/static_short.ogg", channel="glitch")
        renpy.show_layer_at([cam_glitch(s)], layer="master", camera=True)
        renpy.pause(t, hard=True)
        renpy.show_layer_at([], layer="master", camera=True)
        renpy.sound.stop(channel="glitch", fadeout=0.1)

    def camera_reset():
        renpy.show_layer_at([], layer="master", camera=True)

    def shake(a=12, t=0.4):
        renpy.show_layer_at([cam_shake(a, t)], layer="master", camera=True)
        renpy.pause(t, hard=True)
        renpy.show_layer_at([], layer="master", camera=True)

    _CORRUPT_CHARS = "#%&@ЖЪЫЩ¤§×"

    def corrupt(s, amount=0.25, seed=None):
        """Портит строку: часть букв заменяется мусором. Пробелы не трогаем."""
        r = _nas_random.Random(seed)
        out = []
        for ch in s:
            if ch.strip() and r.random() < amount:
                out.append(r.choice(_CORRUPT_CHARS))
            else:
                out.append(ch)
        return "".join(out)

    # Текстовый тег {cor=0.3}текст{/cor}
    def _cor_tag(tag, argument, contents):
        try:
            amount = float(argument) if argument else 0.25
        except ValueError:
            amount = 0.25
        rv = []
        for kind, text in contents:
            if kind == renpy.TEXT_TEXT:
                text = corrupt(text, amount)
            rv.append((kind, text))
        return rv

    config.custom_text_tags["cor"] = _cor_tag

    renpy.music.register_channel("glitch", mixer="sfx", loop=False)
    renpy.music.register_channel("amb", mixer="sfx", loop=True)
    renpy.music.register_channel("amb2", mixer="sfx", loop=True)
    renpy.music.register_channel("heart", mixer="sfx", loop=True)
