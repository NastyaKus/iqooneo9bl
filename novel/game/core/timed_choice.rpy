## Таймерные выборы в духе Tiny Bunny: не успел — значит, тоже выбрал.
##
## Использование:
##   $ res = timed_choice(5.0, [("Сказать правду", "truth"), ("Соврать", "lie")], "silence")
##
## По таймауту возвращается последний аргумент. Откат через таймерный выбор запрещён.

init python:

    def timed_choice(seconds, items, timeout_value, prompt=None):
        renpy.music.play("audio/sfx/heartbeat_fast.ogg", channel="heart", loop=True, fadein=0.3)
        rv = renpy.call_screen("timed_choice", items=items, seconds=seconds, timeout_value=timeout_value, prompt=prompt)
        renpy.music.stop(channel="heart", fadeout=0.6)
        renpy.block_rollback()
        return rv

    def quiet_choice(items, prompt=None):
        """Обычный выбор, но в нашем стиле (без таймера). Возвращает значение."""
        rv = renpy.call_screen("timed_choice", items=items, seconds=None, timeout_value=None, prompt=prompt)
        return rv

style timed_bar:
    xsize 900
    ysize 6
    left_bar Solid("#bdbdbd")
    right_bar Solid("#2a2a2a")
    xalign 0.5

style timed_prompt is text:
    font "fonts/PTSerif-Italic.ttf"
    size 34
    color "#9a9a9a"
    xalign 0.5
    text_align 0.5

screen timed_choice(items, seconds, timeout_value, prompt=None):
    modal True
    zorder 20

    if seconds:
        timer seconds action Return(timeout_value)

    add Solid("#00000066")

    vbox:
        xalign 0.5
        yalign 0.45
        spacing 26

        if prompt:
            text prompt style "timed_prompt"

        for caption, value in items:
            textbutton caption:
                style "choice_button"
                text_style "choice_button_text"
                action Return(value)
                at choice_appear

        if seconds:
            null height 10
            bar value AnimatedValue(0, seconds, seconds, seconds) style "timed_bar" at bar_pulse

transform choice_appear:
    alpha 0.0 xoffset -20
    ease 0.35 alpha 1.0 xoffset 0

transform bar_pulse:
    alpha 0.9
    ease 0.5 alpha 0.5
    ease 0.5 alpha 0.9
    repeat
