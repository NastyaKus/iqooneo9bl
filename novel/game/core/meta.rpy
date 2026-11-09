## Мета-слой в духе DDLC: игра помнит игрока, а не только Мишу.

default persistent.player_name = None
default persistent.ch1_done = False
default persistent.ch2_done = False
default persistent.ia_noticed = False
default persistent.launches = 0
default persistent.left_during_call = False
default persistent.in_call_scene = False
default persistent.endings = set()

init python:

    def player():
        return persistent.player_name or "ты"

    def game_title():
        return "НАС ТРОЕ" if persistent.ch1_done else "НАС ДВОЕ"

    _NAS_FORBIDDEN = ("миша", "михаил", "миш", "мишка", "ерохин", "misha")

    def nas_name_is_his(name):
        n = name.strip().lower()
        return any(n.startswith(x) for x in _NAS_FORBIDDEN)

    # Что видно в подписи окна/меню
    config.window_title = "Нас двое"

## ---------------------------------------------------------------- ввод имени
style nas_input_prompt is text:
    font "fonts/PTSerif-Italic.ttf"
    size 40
    color "#9a9a9a"
    xalign 0.5
    text_align 0.5

style nas_input_text is input:
    font "fonts/PTSerif-Regular.ttf"
    size 54
    color "#e0e0e0"
    xalign 0.5

screen nas_input(prompt):
    modal True
    zorder 40
    add Solid("#000")
    vbox:
        xalign 0.5 yalign 0.42
        spacing 40
        text prompt style "nas_input_prompt"
        frame:
            xalign 0.5
            xminimum 600
            padding (30, 14)
            background Solid("#151515")
            input id "input" style "nas_input_text"
        text "(нажми «ввод» или «готово» на клавиатуре)":
            font "fonts/PTMono-Regular.ttf" size 20 color "#444" xalign 0.5

## ---------------------------------------------------------------- карточки
style card_date is text:
    font "fonts/PTMono-Regular.ttf"
    size 30
    color "#7a7a7a"
    xalign 0.5

style card_title is text:
    font "fonts/PTSerif-Regular.ttf"
    size 84
    color "#d0d0d0"
    xalign 0.5
    kerning 6

style card_sub is text:
    font "fonts/PTSerif-Italic.ttf"
    size 38
    color "#8a8a8a"
    xalign 0.5

transform card_in:
    alpha 0.0
    ease 1.2 alpha 1.0

screen date_card(line1, line2=None):
    zorder 25
    add Solid("#000")
    vbox:
        xalign 0.5 yalign 0.5 spacing 18
        at card_in
        text line1 style "card_date"
        if line2:
            text line2 style "card_date" color "#555"

screen chapter_card(num, name, sub=None):
    zorder 25
    add Solid("#000")
    vbox:
        xalign 0.5 yalign 0.46 spacing 26
        at card_in
        text num style "card_date"
        text name style "card_title"
        if sub:
            text sub style "card_sub"

init python:
    def date_card(line1, line2=None, t=2.6):
        renpy.show_screen("date_card", line1=line1, line2=line2)
        renpy.with_statement(Dissolve(0.8))
        renpy.pause(t)
        renpy.hide_screen("date_card")
        renpy.with_statement(Dissolve(0.8))

    def chapter_card(num, name, sub=None, t=4.0):
        renpy.show_screen("chapter_card", num=num, name=name, sub=sub)
        renpy.with_statement(Dissolve(1.2))
        renpy.pause(t)
        renpy.hide_screen("chapter_card")
        renpy.with_statement(Dissolve(1.2))

## ---------------------------------------------------------------- заставка при запуске
label splashscreen:
    $ persistent.launches += 1
    scene black

    # Если в прошлый раз игрок закрыл игру посреди звонка — Ия это помнит.
    if persistent.in_call_scene:
        $ persistent.in_call_scene = False
        $ persistent.left_during_call = True
        pause 1.0
        show screen meta_whisper("ты ушёл. прямо посреди звонка.")
        pause 3.5
        show screen meta_whisper("он тоже так делает.")
        pause 3.5
        hide screen meta_whisper
        pause 0.5

    show screen splash_warning
    with Dissolve(1.0)
    pause 5.0
    hide screen splash_warning
    with Dissolve(1.0)
    return

screen splash_warning():
    add Solid("#000")
    vbox:
        xalign 0.5 yalign 0.5 spacing 26 xsize 1300
        text "Эта история — о горе, бессоннице, психическом расстройстве, таблетках и самоповреждении.":
            font "fonts/PTSerif-Regular.ttf" size 34 color "#9a9a9a" text_align 0.5 xalign 0.5
        text "Здесь нет хороших концовок.":
            font "fonts/PTSerif-Italic.ttf" size 34 color "#6a6a6a" text_align 0.5 xalign 0.5
        null height 20
        text "Если тебе сейчас по-настоящему плохо — отложи телефон и напиши живому человеку.":
            font "fonts/PTSerif-Regular.ttf" size 26 color "#555" text_align 0.5 xalign 0.5

screen meta_whisper(msg):
    zorder 60
    text msg:
        style "nas_ia_what"
        size 48
        xalign 0.5 yalign 0.5
        at card_in
