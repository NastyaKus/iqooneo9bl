## Point-and-click: исследование локаций.
##
##   $ where = explore([("шкафчик", 0.3, 0.4, "cabinet"), ...], title="Кухня", leave="В комнату", seen=visited)
##
## Координаты — доли экрана (0..1). На телефоне наведения нет, поэтому метки видны всегда.

init python:
    def explore(spots, title=None, leave=None, seen=()):
        return renpy.call_screen("explore", spots=spots, title=title, leave=leave, seen=seen)

transform spot_pulse:
    alpha 0.9 zoom 1.0
    ease 1.2 alpha 0.45 zoom 1.15
    ease 1.2 alpha 0.9 zoom 1.0
    repeat

transform explore_in:
    alpha 0.0
    ease 0.5 alpha 1.0

style explore_label is text:
    font "fonts/PTSerif-Regular.ttf"
    size 30
    color "#d8d8d8"
    outlines [(2, "#000000cc", 0, 0)]
    xalign 0.5
    text_align 0.5

style explore_title is text:
    font "fonts/PTMono-Regular.ttf"
    size 30
    color "#8a8a8a"

style explore_leave is button:
    background Frame("gui/button/choice_idle_background.png", 8, 8)
    hover_background Frame("gui/button/choice_hover_background.png", 8, 8)
    padding (36, 16)

style explore_leave_text is text:
    font "fonts/PTSerif-Regular.ttf"
    size 30
    color "#bdbdbd"
    hover_color "#ffffff"

screen explore(spots, title=None, leave=None, seen=()):
    modal True
    zorder 10

    if title:
        text title style "explore_title" xpos 60 ypos 50 at explore_in

    for label, x, y, value in spots:
        button:
            xpos x ypos y
            anchor (0.5, 0.5)
            padding (24, 18)
            action Return(value)
            at explore_in
            vbox:
                spacing 6
                add "images/fx/spot.png" xalign 0.5 at spot_pulse
                text label style "explore_label" color ("#7a7a7a" if value in seen else "#d8d8d8")

    if leave:
        textbutton leave:
            style "explore_leave"
            text_style "explore_leave_text"
            xalign 0.96 yalign 0.93
            action Return("leave")
            at explore_in
