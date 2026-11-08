## Телефон 2013 года: SMS-переписка и входящие звонки.

default phone_log = []
default phone_contact = "Вера"
default phone_clock = "02:40"

init python:

    def phone_show(contact="Вера", clock=None, clear=False):
        store.phone_contact = contact
        if clock:
            store.phone_clock = clock
        if clear:
            store.phone_log = []
        renpy.show_screen("phone")
        renpy.with_statement(Dissolve(0.3))

    def phone_hide():
        renpy.hide_screen("phone")
        renpy.with_statement(Dissolve(0.3))

    def sms_in(text, who=None, when=None, pause=True):
        store.phone_log.append((who or store.phone_contact, text, False, when or store.phone_clock))
        renpy.sound.play("audio/sfx/sms.ogg")
        renpy.restart_interaction()
        if pause:
            renpy.pause(0.6)

    def sms_out(text, when=None):
        store.phone_log.append(("я", text, True, when or store.phone_clock))
        renpy.sound.play("audio/sfx/key_click.ogg")
        renpy.restart_interaction()

    def sms_unsent(text):
        """Набрал — и стёр. Остаётся в логе зачёркнутым."""
        store.phone_log.append(("я", "{s}" + text + "{/s}", True, "не отправлено"))
        renpy.restart_interaction()

    def incoming_call(who, seconds=8.0, whisper=None, whisper_delay=2.5, clock=None):
        """Входящий. Возвращает 'answer' / 'decline' / 'missed'."""
        renpy.music.play("audio/sfx/phone_vibrate.ogg", channel="amb2", loop=True)
        rv = renpy.call_screen("incoming_call", who=who, seconds=seconds, whisper=whisper,
                               whisper_delay=whisper_delay, clock=clock or store.phone_clock)
        renpy.music.stop(channel="amb2", fadeout=0.2)
        renpy.block_rollback()
        return rv

style phone_text is text:
    font "fonts/PTSans-Regular.ttf"
    size 27
    color "#d6d6d6"

style phone_meta is text:
    font "fonts/PTMono-Regular.ttf"
    size 18
    color "#777777"

style phone_head is text:
    font "fonts/PTSans-Bold.ttf"
    size 30
    color "#cfcfcf"

transform phone_in:
    alpha 0.0 yoffset 60
    ease 0.4 alpha 1.0 yoffset 0
    on hide:
        ease 0.3 alpha 0.0 yoffset 60

screen phone():
    zorder 5
    fixed:
        xysize (620, 1000)
        xpos 70 ypos 26
        at phone_in, Transform(zoom=0.78)

        add "images/fx/phone.png"

        # статус-бар
        text "Билайн  3G" style "phone_meta" xpos 54 ypos 120
        text phone_clock style "phone_meta" xalign 1.0 xoffset -54 ypos 120
        text phone_contact style "phone_head" xpos 54 ypos 152
        add Solid("#4a4a4a") xpos 54 ypos 196 xysize (512, 2)

        viewport:
            xpos 46 ypos 206
            xysize (528, 660)
            yinitial 1.0
            mousewheel True
            draggable True
            vbox:
                spacing 14
                xsize 512
                for who, msg, out, when in phone_log:
                    frame:
                        xalign (1.0 if out else 0.0)
                        xmaximum 420
                        padding (18, 12)
                        background Solid("#3c3c3c" if out else "#242424")
                        vbox:
                            spacing 4
                            text msg style "phone_text"
                            text when style "phone_meta" xalign 1.0
                null height 8

transform call_shake:
    xoffset 0
    linear 0.05 xoffset 4
    linear 0.05 xoffset -4
    linear 0.05 xoffset 3
    linear 0.05 xoffset 0
    pause 0.6
    repeat

transform whisper_in(d=2.5):
    alpha 0.0
    pause d
    ease 1.2 alpha 1.0

screen incoming_call(who, seconds, whisper=None, whisper_delay=2.5, clock="03:12"):
    modal True
    zorder 30

    timer seconds action Return("missed")

    add Solid("#000000aa")

    fixed:
        xysize (620, 1000)
        xalign 0.5 yalign 0.5
        at Transform(zoom=0.9)

        add "images/fx/phone.png" at call_shake
        text clock style "phone_meta" xalign 0.5 ypos 150
        text "входящий вызов" style "phone_meta" xalign 0.5 ypos 300 size 24
        text who style "phone_head" xalign 0.5 ypos 340 size 56

        bar value AnimatedValue(0, seconds, seconds, seconds):
            xysize (420, 4) xalign 0.5 ypos 470
            left_bar Solid("#9a9a9a") right_bar Solid("#2a2a2a")

        textbutton "ответить":
            xpos 110 ypos 720 anchor (0.5, 0.5)
            padding (34, 22)
            background Solid("#3d3d3d") hover_background Solid("#5a5a5a")
            text_style "phone_head"
            action Return("answer")

        textbutton "сбросить":
            xpos 510 ypos 720 anchor (0.5, 0.5)
            padding (34, 22)
            background Solid("#1d1d1d") hover_background Solid("#333333")
            text_style "phone_head"
            action Return("decline")

    if whisper:
        text whisper:
            style "nas_ia_what"
            size 46
            xalign 0.5 yalign 0.93
            at whisper_in(whisper_delay)
