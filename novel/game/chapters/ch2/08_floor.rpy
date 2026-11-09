## Сцена 9 — «Первое января». Финал главы 2.

image hand_text = Text("я тоже\nхочу жить", font="fonts/Caveat-Regular.ttf", size=84, color="#22263a", line_spacing=-12, text_align=0.5)

screen ch2_continue():
    modal True
    add Solid("#000")
    vbox:
        xalign 0.5 yalign 0.5 spacing 30
        text "продолжение следует" style "card_sub" size 46
        text "сохрани игру сейчас — следующая глава продолжится отсюда" style "card_date" size 24
        null height 20
        hbox:
            xalign 0.5 spacing 40
            textbutton "Сохранить" action ShowMenu("save") style "forum_btn" text_style "forum_btn_text"
            if renpy.has_label("ch3_start"):
                textbutton "Глава третья" action Return("ch3") style "forum_btn" text_style "forum_btn_text"
            textbutton "В главное меню" action Return() style "forum_btn" text_style "forum_btn_text"

label ch2_floor:
    window hide
    stop music fadeout 2.0
    stop amb fadeout 2.0
    stop amb2 fadeout 2.0
    scene black
    with Dissolve(2.0)
    pause 3.0

    $ date_card("1 января 2014, среда", "06:12")

    scene bg kitchen_night
    with Dissolve(3.0)
    play amb a_fridge fadein 3.0 volume 0.7

    "Холодно."
    "Щека — на чём-то твёрдом и холодном. Линолеум. В клеточку. Я вижу клеточки очень близко, каждую трещинку, каждую крошку."
    "Я лежу на полу кухни."
    "Дверца холодильника открыта. Из неё падает жёлтый свет — на пол, на мою руку, на ножку табуретки. Холодильник гудит так громко, будто кричит."
    "Я не помню, как здесь оказался."
    "Последнее, что я помню..."
    if has("heard_vera_out"):
        "...Вера в кресле. Плед. Пустой коридор. Я стою и зову Ию, и никто не отвечает. Это было в три. Сейчас шесть."
        "Три часа. Где были три часа?"
    elif has("cut_vera_off"):
        "...мандариновые шкурки на клеёнке. Ия ест дольку за долькой. Это было в час. Сейчас шесть."
        "Пять часов. Где были пять часов?"
    else:
        "...хлопнувшая дверь. Тёмный коридор. Это было около часа. Сейчас шесть."
        "Пять часов. Где были пять часов?"
    "Я сажусь. Голова тяжёлая, как будто её налили свинцом. Во рту — вкус мандаринов и чего-то металлического."
    "На столе — ничего не тронуто. Оливье. Бокалы. Огрызок бенгальского огня."
    "Табуретка у окна отодвинута. Как будто кто-то с неё встал."

    "Я поднимаю руку, чтобы опереться о стол."
    "И вижу."

    window hide
    scene cg hand
    show hand_text:
        anchor (0.5, 0.5) xpos 0.45 ypos 0.56 rotate -15 alpha 0.0
        pause 1.2
        ease 2.0 alpha 0.88
    with Dissolve(2.0)
    pause 3.5
    window auto

    "На ладони. Синей шариковой ручкой. Буквы ползут по линиям, проваливаются в складки кожи, но читаются."
    "«я тоже хочу жить»."
    $ glitch(0.3, 0.6)
    "Почерк — не мой."
    "У меня «я» с петлёй, с первого класса. Здесь — без петли. Круглые буквы, аккуратные, с наклоном вправо. Учительские."
    "Я знаю этот почерк. Он на тетрадном листке у телефона в прихожей. «Мишенька — сотовый»."
    "Нет."
    "Нет. Это мой почерк. Просто рука затекла, я лежал на ней, я писал во сне, левой, как-то криво. Это мой почерк, просто другой."
    "Логично."
    $ add(sanity=-8, ia=2)
    $ flag2("woke_on_floor")

    window hide
    scene bg kitchen_night
    with dissolve
    window auto

    if has("ia_left"):
        "Тишина."
        "Три часа назад она ушла. Я звал — она не отвечала. Я стоял в коридоре и думал, что не знаю, как жить без неё."
        "А теперь на моей руке написано, что она тоже хочет."
        play sound s_whisper volume 0.5
        show ia sad at pos_center, ghost(0.55)
        with Dissolve(2.0)
        "Она сидит на табуретке у окна. Полупрозрачная, как дым от бенгальского огня."
        iy "Я вернулась."
        iy "Ты меня почти потерял, Миша. Ещё немного — и меня бы не стало. Ты понимаешь? Совсем. Как её."
        iy "Не делай так больше. Пожалуйста. Мне было так темно."
        "Я киваю. Я плачу и киваю. Я обещаю."
        "Я обещаю что угодно, лишь бы тепло слева больше не уходило."
        "Вера спит в кресле в прихожей. Я слышу, как она сопит. Я не иду к ней. Я сижу на полу кухни, и Ия держит меня за руку с надписью."
        $ add(ia=3, vera=-1)
    else:
        show ia smile at pos_center
        with Dissolve(1.5)
        "Ия сидит на табуретке у окна. Улыбается. В руке — мандарин."
        iy "Доброе утро. С Новым годом."
        m "Ия. Что это?"
        "Я показываю ладонь."
        iy "А. Это."
        "Она отрывает дольку. Кладёт в рот. Мандарин в её пальцах становится на одну дольку меньше. Я смотрю на это и не могу отвести глаз."
        $ _a = ia_says("это я написала. ты спал, а мне было одиноко. я хотела, чтобы ты знал.", "это просто записка. ты же оставляешь мне записки в голове. я тоже хочу оставлять.", "это правда. я написала правду.")
        iy "[_a]"
        if has("boundary_set"):
            m "Мы договорились. Никаких записей без меня. Ты сказала «хорошо»."
            show ia neutral at pos_center
            iy "Я и не писала без тебя. Ты был рядом. Ты держал ручку."
            iy "Просто ты спал."
        "Я смотрю на свою руку. На её улыбку. На мандариновую кожуру на клеёнке."
        "Табуретка у окна. Отодвинута."
        $ add(ia=2)

    ## ------------------------------------------------------------ мета
    stop amb fadeout 3.0
    play music m_dark fadein 6.0 volume 0.5
    $ glitch(0.4, 0.9)
    show ia creepy at pos_center, close_up
    with Dissolve(0.3)
    if persistent.player_name:
        iyp "[persistent.player_name]."
    iyp "Ты же видел, как он лежал. Пять часов на полу."
    iyp "А знаешь, кто в это время ходил по квартире?"
    iyp "Нет. Пока не скажу."
    iyp "Скажу, когда ты вернёшься. Ты же вернёшься? Он всегда возвращается."
    $ persistent.ia_noticed = True

    window hide
    scene black
    with Dissolve(0.2)
    play sound s_boom
    pause 3.0

    $ persistent.ch2_done = True
    $ renpy.save_persistent()
    stop music fadeout 1.0

    $ chapter_card("КОНЕЦ ВТОРОЙ ГЛАВЫ", "Голос", None, t=3.5)
    show screen date_card("Глава третья — «Таблетки»", "январь 2014")
    with Dissolve(1.0)
    pause 4.0
    hide screen date_card
    with Dissolve(1.0)
    jump ch2_end_stats

label ch2_end_stats:
    $ renpy.notify("Сохраните игру — третья глава продолжит с этого места.")
    $ renpy.choice_for_skipping()
    call screen ch2_continue
    if _return == "ch3" and renpy.has_label("ch3_start"):
        jump ch3_start
    return
