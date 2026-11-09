## Форум «Попутчики» образца 2013 года: список тем, тема, личные сообщения, ответ.
##
## Данные тем лежат в chapters/ch1/forum_data.rpy (словарь FORUM).
##
##   $ tid = forum_index(["faq", "guide", "locked"], seen=forum_seen)
##   $ forum_read("guide")
##   $ forum_compose("Здравствуйте. Мне 19...", title="Ответ в тему")

default forum_seen = set()

init python:

    def forum_index(ids, seen=(), header="Попутчики › Тульповодство", closable=True):
        return renpy.call_screen("forum_index", ids=ids, seen=seen, header=header, closable=closable)

    def forum_read(tid):
        store.forum_seen.add(tid)
        renpy.sound.play("audio/sfx/mouse_click.ogg")
        return renpy.call_screen("forum_thread", tid=tid)

    def forum_compose(text, title="Ответ", to=None):
        renpy.sound.play("audio/sfx/keyboard.ogg")
        rv = renpy.call_screen("forum_compose", body=text, title=title, to=to)
        renpy.sound.stop()
        return rv

style forum_text is text:
    font "fonts/PTSans-Regular.ttf"
    size 34
    color "#1e1e1e"
    line_spacing 4

style forum_small is forum_text:
    size 25
    color "#4a4a4a"

style forum_bold is forum_text:
    font "fonts/PTSans-Bold.ttf"

style forum_link is forum_text:
    font "fonts/PTSans-Bold.ttf"
    color "#2e2e2e"
    hover_color "#000000"
    underline True

style forum_btn is button:
    background Solid("#9a9a9a")
    hover_background Solid("#7a7a7a")
    padding (22, 10)

style forum_btn_text is forum_text:
    font "fonts/PTSans-Bold.ttf"
    size 30
    color "#111111"

transform browser_in:
    alpha 0.0
    ease 0.3 alpha 1.0

## Окно браузера — общая рамка.
screen browser_frame(url, title):
    add Solid("#0c0c0c")
    frame:
        at browser_in
        xalign 0.5 yalign 0.5
        xysize (1820, 1020)
        padding (0, 0)
        background Solid("#5a5a5a")
        vbox:
            # заголовок окна
            frame:
                xfill True ysize 44 padding (16, 6)
                background Solid("#3a3a3a")
                text title style "forum_small" color "#c8c8c8" yalign 0.5
            # адресная строка
            frame:
                xfill True ysize 54 padding (16, 8)
                background Solid("#4a4a4a")
                frame:
                    xfill True yfill True padding (12, 4)
                    background Solid("#d0d0d0")
                    text url style "forum_small" color "#2a2a2a" yalign 0.5
            transclude

screen forum_index(ids, seen=(), header="Попутчики › Тульповодство", closable=True):
    modal True
    zorder 15
    use browser_frame("http://poputchiki-forum.ru/viewforum.php?f=3", "Попутчики :: Тульповодство — Mozilla Firefox"):
        frame:
            xfill True yfill True padding (60, 30)
            background Solid("#c4c4c4")
            vbox:
                spacing 14
                hbox:
                    xfill True
                    vbox:
                        spacing 6
                        text "ПОПУТЧИКИ" style "forum_bold" size 56 color "#2a2a2a"
                        text "форум о тульпах, осознанных снах и внутренних собеседниках · с 2011 года" style "forum_small"
                    if closable:
                        textbutton "Закрыть вкладку ×":
                            style "forum_btn" text_style "forum_btn_text"
                            xalign 1.0 yalign 0.5
                            action Return("close")
                text header style "forum_bold" size 30
                add Solid("#8a8a8a") xysize (1700, 2)
                viewport:
                    xfill True
                    ysize 600
                    mousewheel True
                    draggable True
                    scrollbars "vertical"
                    vbox:
                        spacing 14
                        for tid in ids:
                            $ th = FORUM[tid]
                            hbox:
                                spacing 24
                                text ("×" if th.get("locked") else ("•" if tid not in seen else "·")) style "forum_bold" min_width 40
                                vbox:
                                    spacing 2
                                    textbutton th["title"]:
                                        style "default" padding (0, 6)
                                        text_style "forum_link"
                                        text_color ("#5a5a5a" if tid in seen else "#1a1a1a")
                                        action Return(tid)
                                    text "%s · ответов: %d · %s" % (th["author"], max(0, len(th["posts"]) - 1), th.get("date", "")) style "forum_small"
                            add Solid("#adadad") xysize (1660, 1)
                        null height 40

screen forum_thread(tid):
    modal True
    zorder 15
    $ th = FORUM[tid]
    use browser_frame("http://poputchiki-forum.ru/viewtopic.php?t=%s" % th.get("t", "1337"), "%s — Mozilla Firefox" % th["title"]):
        frame:
            xfill True yfill True padding (40, 26)
            background Solid("#c4c4c4")
            vbox:
                spacing 12
                hbox:
                    spacing 30
                    textbutton "« К списку тем" style "forum_btn" text_style "forum_btn_text" action Return("back")
                    text th["title"] style "forum_bold" size 32 yalign 0.5
                if th.get("locked"):
                    text "Тема закрыта модератором. Вы не можете отвечать в эту тему." style "forum_small" color "#2a2a2a"
                viewport:
                    xfill True
                    ysize 760
                    mousewheel True
                    draggable True
                    scrollbars "vertical"
                    vbox:
                        spacing 16
                        xsize 1680
                        for author, date, body in th["posts"]:
                            frame:
                                xfill True
                                padding (22, 18)
                                background Solid("#b0b0b0")
                                hbox:
                                    spacing 26
                                    vbox:
                                        xsize 220
                                        spacing 6
                                        frame:
                                            xysize (96, 96) background Solid("#8a8a8a")
                                            text author[0].upper() style "forum_bold" size 52 xalign 0.5 yalign 0.5 color "#e0e0e0"
                                        text author style "forum_bold" size 24
                                        text FORUM_USERS.get(author, "участник") style "forum_small"
                                    vbox:
                                        xsize 1380
                                        spacing 8
                                        text date style "forum_small"
                                        add Solid("#9a9a9a") xysize (1360, 1)
                                        text body style "forum_text"

screen forum_compose(body, title="Ответ", to=None):
    modal True
    zorder 16
    default shown = False
    use browser_frame("http://poputchiki-forum.ru/posting.php?mode=reply", "%s — Mozilla Firefox" % title):
        frame:
            xfill True yfill True padding (60, 40)
            background Solid("#c4c4c4")
            vbox:
                spacing 20
                text title style "forum_bold" size 34
                if to:
                    text "Кому: " + to style "forum_text"
                frame:
                    xfill True ysize 600 padding (24, 20)
                    background Solid("#e2e2e2")
                    text body style "forum_text" slow_cps 38 slow_abortable True
                hbox:
                    spacing 24
                    textbutton "Отправить" style "forum_btn" text_style "forum_btn_text" action Return("send")
                    textbutton "Стереть" style "forum_btn" text_style "forum_btn_text" action Return("erase")
