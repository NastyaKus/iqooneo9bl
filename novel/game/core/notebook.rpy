## Тетрадь Миши: строки «от руки» появляются по одной.
##
##   $ notebook(["строка", "строка", ...], title="тетрадь, стр. 47")

init python:
    def notebook(lines, title=None, delay=0.9, sound=True):
        if sound:
            renpy.sound.play("audio/sfx/page_turn.ogg")
        return renpy.call_screen("notebook", lines=lines, title=title, delay=delay)

style notebook_line is text:
    font "fonts/Caveat-Regular.ttf"
    size 48
    color "#2b2b2b"
    line_spacing -6

style notebook_title is text:
    font "fonts/PTMono-Regular.ttf"
    size 22
    color "#6a6a6a"

transform note_line(d):
    alpha 0.0 xoffset -6
    pause d
    ease 0.6 alpha 1.0 xoffset 0

transform paper_in:
    alpha 0.0 rotate -1.5 zoom 0.97
    ease 0.5 alpha 1.0 rotate -0.8 zoom 1.0

screen notebook(lines, title=None, delay=0.9):
    modal True
    zorder 14
    add Solid("#000000cc")

    fixed:
        xysize (1100, 1000)
        xalign 0.5 yalign 0.5
        at paper_in
        add "images/fx/paper.png"
        if title:
            text title style "notebook_title" xpos 130 ypos 20
        vbox:
            xpos 140 ypos 70
            xsize 900
            spacing 2
            for i, line in enumerate(lines):
                text line style "notebook_line" at note_line(0.4 + i * delay)

    # закрыть можно только после того, как все строки проявились
    timer (0.6 + len(lines) * delay) action SetScreenVariable("can_close", True)
    default can_close = False
    if can_close:
        button:
            xfill True yfill True
            background None
            action Return(True)
        text "коснись, чтобы закрыть":
            font "fonts/PTMono-Regular.ttf" size 20 color "#5a5a5a"
            xalign 0.5 yalign 0.985
