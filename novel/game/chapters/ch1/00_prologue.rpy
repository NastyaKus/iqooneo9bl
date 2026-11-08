## ПРОЛОГ — «Палата». Март 2014. Из будущего.

label prologue:
    window hide
    scene black
    stop music fadeout 1.0
    pause 1.5
    play amb a_fluorescent fadein 3.0
    pause 1.0
    window show

    "Темно."
    "Нет. Не темно — просто закрыты глаза. Я понимаю это, потому что сквозь веки пробивается белое. Мигающее."
    "Лампа дневного света. Она никак не может решить, гореть ей или нет."
    "Я пробую поднять руку."
    "Рука не поднимается. Что-то держит запястье — мягкое, широкое, туго затянутое. На второй руке — то же самое."
    "Подо мной скрипит клеёнка. Пахнет хлоркой, мокрой тряпкой и чужим потом."

    scene bg ward at from_dark
    with Dissolve(2.0)

    "Потолок в жёлтых разводах. Сетка на окне. За сеткой — ничего: ни неба, ни фонаря, просто серое."
    "Я не помню, как сюда попал."
    "Я помню слишком много всего остального."

    play sound s_whisper
    iyq "Не дёргайся."

    "Голос — рядом. Не в палате."
    "Ближе."
    "Там, где у меня раньше были мысли."

    iyq "Ты же сам говорил: если долго не двигаться, становится не так больно."

    play amb2 a_tinnitus fadein 4.0
    "Где-то в коридоре плачут. Тихо, сдавленно, в рукав."
    "Я знаю этот плач. Я знаю его с семи лет — с того дня, когда во дворе разбили коленку о бордюр, и она ревела вот так же, уткнувшись в мою куртку, чтобы никто не видел."
    "Вера."

    iyq "Не надо про неё."
    iyq "Мы же договорились."

    $ glitch(0.25, 0.5)

    iyq "Ты обещал."
    iyq "Ты обещал, что не уйдёшь."

    "Лампа мигает. Раз. Другой."
    "В темноте между вспышками на краю койки кто-то сидит. Я чувствую, как продавлен матрас."

    show ia blur at pos_center, ghost(0.35)
    with Dissolve(1.5)

    iyq "Ты обещал, что нас будет двое."

    $ glitch(0.6, 1.0)
    scene black
    stop amb
    stop amb2
    with Dissolve(0.1)
    window hide
    pause 2.5

    jump prologue_name

## ---------------------------------------------------------------- имя игрока
label prologue_name:
    window hide
    play amb a_inner fadein 3.0

    if persistent.player_name:
        show screen meta_whisper("ты снова здесь, %s." % persistent.player_name)
        pause 3.5
        hide screen meta_whisper
        show screen meta_whisper("он ещё ничего не знает. не говори ему.")
        pause 3.8
        hide screen meta_whisper
        with Dissolve(1.0)
        jump prologue_title

    show screen meta_whisper("подожди.")
    pause 2.2
    hide screen meta_whisper
    show screen meta_whisper("пока он не проснулся.")
    pause 2.8
    hide screen meta_whisper
    with Dissolve(0.6)

    $ _tries = 0

label prologue_name_ask:
    $ _n = renpy.input("как тебя зовут?", length=20, screen="nas_input").strip()

    if not _n:
        $ _tries += 1
        if _tries == 1:
            show screen meta_whisper("ты можешь молчать. он тоже всегда молчит.")
            pause 3.0
            hide screen meta_whisper
            show screen meta_whisper("но я всё равно спрошу ещё раз.")
            pause 2.6
            hide screen meta_whisper
            jump prologue_name_ask
        else:
            show screen meta_whisper("ладно. буду звать тебя просто — ты.")
            pause 3.0
            hide screen meta_whisper
            $ persistent.player_name = None
            jump prologue_title

    if nas_name_is_his(_n):
        $ glitch(0.3, 0.7)
        show screen meta_whisper("нет. не его.")
        pause 2.2
        hide screen meta_whisper
        show screen meta_whisper("его я и так знаю. твоё.")
        pause 2.8
        hide screen meta_whisper
        jump prologue_name_ask

    if _n.lower() in ("ия", "iya", "ia"):
        show screen meta_whisper("это моё.")
        pause 2.4
        hide screen meta_whisper
        show screen meta_whisper("не шути так.")
        pause 2.4
        hide screen meta_whisper
        jump prologue_name_ask

    $ persistent.player_name = _n
    show screen meta_whisper("%s." % _n)
    pause 2.2
    hide screen meta_whisper
    show screen meta_whisper("хорошо. я запомню.")
    pause 2.8
    hide screen meta_whisper
    with Dissolve(1.0)

label prologue_title:
    stop amb fadeout 2.0
    pause 1.0
    $ chapter_card("ГЛАВА ПЕРВАЯ", "Форсинг", "ноябрь 2013")
    jump ch1_fortieth
