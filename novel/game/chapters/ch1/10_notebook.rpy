## СЦЕНА 10 — «Тетрадь». 7 декабря 2013, утро. Финал главы.

init 1 python:
    def ch1_notebook_lines():
        L = [
            "ИЯ ИЯ ИЯ ИЯ ИЯ ИЯ ИЯ ИЯ ИЯ",
            "ия ия ия ия ия ия ия ия ия ия ия ия",
        ]
        if has("ignored_night_call") or has("sent_vera_away"):
            L.append("не бери не бери не бери не бери не бери")
        else:
            L.append("зачем ты взял зачем ты взял зачем")
        L += [
            "ей нельзя к нам",
            "она не должна сюда приходить",
            "бабушка звонила в 23:47",
            "бабушка звонила в 23:47",
            "бабушка звонила в 23:47",
            "я бы взяла трубку",
        ]
        n = persistent.player_name
        if n:
            L.append((" ".join([n.upper()] * 4)))
        else:
            L.append("ТЫ ТЫ ТЫ ТЫ ТЫ")
        return L

    FORUM["pm_last"] = {
        "title": "Личные сообщения: Seraph_13", "author": "Seraph_13", "date": "", "t": "pm",
        "posts": [
            ("dvoe_ili_odin", "03.12.2013, 05:14", "почему?"),
            ("Seraph_13", "07.12.2013, 04:40",
             "миша\n\nон спит. он теперь много спит. я пишу за него он разрешил. то есть он не запрещал\n\n"
             "он хотел тебе сказать почему нельзя первое. потому что первое это всегда проверка. откроешь одну дверь значит откроешь все. он мне открыл когда я попросила водить. одну руку. на минуточку\n\n"
             "теперь ему не надо ничего делать. я всё делаю сама. ему хорошо. он устал\n\n"
             "передай своей привет. она хорошая. она уже знает как\n\n— Л."),
        ],
    }

screen fake_error():
    modal True
    zorder 80
    add Solid("#1b1b1b")
    vbox:
        xpos 80 ypos 70 spacing 18
        xsize 1760
        text "Во время выполнения скрипта произошла ошибка." font "fonts/PTSans-Bold.ttf" size 40 color "#d0d0d0"
        null height 10
        text "File \"game/chapters/ch1/10_notebook.rpy\", line 147, in script" font "fonts/PTMono-Regular.ttf" size 26 color "#9a9a9a"
        text "    m \"Ия, кто это?\"" font "fonts/PTMono-Regular.ttf" size 26 color "#9a9a9a"
        text "File \"renpy/character.py\", line 1471, in __call__" font "fonts/PTMono-Regular.ttf" size 26 color "#9a9a9a"
        text "    who = self.resolve(\"misha\")" font "fonts/PTMono-Regular.ttf" size 26 color "#9a9a9a"
        null height 10
        text "KeyError: 'misha'" font "fonts/PTMono-Regular.ttf" size 30 color "#e6e6e6"
        text "Персонаж не найден. Сейчас говорит: 'ia'." font "fonts/PTMono-Regular.ttf" size 30 color "#e6e6e6"
        null height 40
        hbox:
            spacing 30
            textbutton "Откат" action Return("rollback") style "forum_btn" text_style "forum_btn_text"
            textbutton "Игнорировать" action Return("ignore") style "forum_btn" text_style "forum_btn_text"
            textbutton "Выйти в меню" action Return("quit") style "forum_btn" text_style "forum_btn_text"

label ch1_notebook:
    $ date_card("7 декабря 2013, суббота", "10:48")

    scene bg room_day
    with slowdiss
    play amb a_room_tone fadein 2.0

    "Я просыпаюсь в своей комнате."
    "На своей кровати. Под своим одеялом. В джинсах."
    "Я не помню, как пришёл сюда из бабушкиной комнаты. Последнее, что я помню, — её пальцы в моих волосах и часы, которые не тикают."
    "Наверное, встал ночью в туалет и по привычке пришёл к себе. Так бывает. Лунатизм, или как это называется. Вера бы знала."
    "Вера."
    "Я сажусь. Голова тяжёлая, как будто в неё налили воды."
    "На столе — моя тетрадь. Старая, по матанализу, в клетку, с конспектами лекций Гуревича, которые я перестал вести в сентябре."
    "Она открыта. Ручка лежит поперёк страницы. Колпачок снят."
    "Я не открывал эту тетрадь три месяца."
    play music m_dread fadein 3.0 volume 0.5

    window hide
    $ notebook(ch1_notebook_lines(), title="матанализ · Ерохин М. · стр. 48", delay=0.85)
    window auto

    $ glitch(0.3, 0.6)
    "Мой почерк."
    "Это мой почерк. Я узнаю его, как узнают своё лицо на фотографии, сделанной без предупреждения: вроде я, но кривой, чужой, с открытым ртом. Буква «я» с петлёй — у меня такая с первого класса. «Б» с хвостиком вниз, как учила бабушка."
    "Девять страниц. Я листаю. Девять страниц, исписанных с двух сторон, плотно, до самых полей."
    "Я этого не писал."
    "Я не помню, как это писал."
    "«Бабушка звонила в 23:47»."
    "Я не говорил Ии про 23:47. Я ни разу не говорил вслух про 23:47. Никому. Ни Вере, ни Серафиму, ни маме. Даже в пустую комнату не говорил. Это единственное, чего я не рассказывал."
    "«Я бы взяла трубку»."
    "«Взяла». Женский род."
    $ n_last = persistent.player_name.upper() if persistent.player_name else "ТЫ"
    "И последняя строчка. Слово, которое я не знаю. Четыре раза, заглавными, с таким нажимом, что ручка прорвала бумагу."
    "[n_last]."
    "Я не знаю никого с таким именем. Я никогда не слышал этого слова."
    m "Ия. Что это?"
    pause 1.5
    iy "Это не тебе."
    "Тишина. Тепло слева — ровное, спокойное, как всегда."
    m "Ия, кто это? Кто это — [n_last]?"
    pause 2.0
    iy "Ты не поймёшь. Пока."
    $ add(sanity=-6, ia=2)

    ## ------------------------------------------------------------ Серафим
    "Я включаю компьютер. Руки трясутся так, что я дважды промахиваюсь по кнопке."
    "Форум. Личные сообщения. Одно новое."
    "Seraph_13. Был в сети: 7 декабря, 04:41."

    window hide
    $ forum_read("pm_last")
    window auto

    play sound s_tinnitus_hit
    "Я перечитываю это четыре раза."
    "«Передай своей привет. Она уже знает как»."
    "Я пишу ему. «Глеб?» — я знаю его настоящее имя, он подписался им в одном старом посте. «Глеб, ответь. Это ты?»"
    "«Был в сети: 7 декабря, 04:41»."
    "Я обновляю страницу. Ещё раз. Ещё."
    "Он не отвечает."
    $ flag("got_liza_message")

    ## ------------------------------------------------------------ Вера
    play sound s_sms
    "Телефон."
    $ phone_show("Вера", clock="10:57", clear=True)
    if has("invited_vera"):
        $ sms_in("прости за ночь. я была пьяная. мне показалось", when="09:10")
        $ sms_in("нет", when="09:31")
        $ sms_in("не показалось. я не настолько была пьяная", when="09:31")
        $ sms_in("миш. кто это был", when="10:56")
    elif has("sent_vera_away"):
        $ sms_in("у тебя в окне кто-то стоял. девушка. в сером", when="03:40")
        $ sms_in("ну и хорошо. правда хорошо что ты не один", when="03:41")
        $ sms_in("только не звони мне пока. ладно?", when="03:52")
    else:
        $ sms_in("миш я внизу. у твоего подъезда", when="03:15")
        $ sms_in("у тебя свет в комнате горит. и в окне кто-то стоит", when="03:16")
        $ sms_in("девушка. светлая. в чём-то сером", when="03:16")
        $ sms_in("она на меня смотрит", when="03:17")
        $ sms_in("ладно. я ушла. не важно", when="03:31")
    "Я читаю. Перечитываю."
    window hide
    scene cg window
    with slowdiss
    pause 1.5
    window auto
    "Девушка. В сером."
    "В моём окне. В три часа ночи. Когда я спал в бабушкиной комнате, на другом конце квартиры."
    "Этого не может быть. Ия — во мне. Она не может стоять в окне. Её нельзя увидеть снизу, со двора, с пятого этажа, другому человеку. Это так не работает. Это нигде так не работает, ни в одном гайде, ни в одном FAQ."
    "Вера была пьяная. Вера была расстроенная. Вера смотрела в темноте на окно, за которым колыхалась от сквозняка тюль."
    "Логично."
    $ phone_hide()
    scene bg room_day
    with dissolve
    "Я кладу телефон экраном вниз."

    ## ------------------------------------------------------------ Ия смотрит
    play music m_dark fadein 6.0 volume 0.5
    show ia neutral at pos_center
    with Dissolve(2.0)
    "Ия стоит у окна."
    "Днём. При свете. Серый свет течёт сквозь неё — нет, не сквозь, мимо, огибает её, как вода огибает камень."
    "Она смотрит во двор. На качели. На подъезд."
    m "Ия. Это была ты? В окне?"
    "Она не отвечает. Она не поворачивается."
    m "Ия, пожалуйста. Серафим... Глеб... Лиза пишет за него. Ты понимаешь? Она пишет за него. Она говорит, что он спит. Что ему не надо ничего делать."
    m "Ты же не... Ты же так не сделаешь? Ия?"
    pause 1.5
    show ia sad
    $ _a = ia_says("я никогда не сделаю тебе больно. ты же знаешь.", "дурак. ну какой же ты дурак. я же тебя люблю.", "я не Лиза.")
    iy "[_a]"
    "Она говорит это мягко. Так мягко, что я почти верю."
    "Почти."
    "А потом она поворачивает голову."
    "Не ко мне."

    stop music
    stop amb
    $ glitch(0.5, 1.0)
    show ia creepy at pos_center, close_up
    with Dissolve(0.4)
    $ persistent.ia_noticed = True

    iyp "Привет."
    if persistent.player_name:
        iyp "[persistent.player_name]."
    else:
        iyp "Ты."
    "Она смотрит не на меня. Она смотрит мимо меня — чуть выше, чуть левее, туда, где нет ничего, кроме воздуха и серого света."
    m "Ия, кто там? С кем ты..."
    iyp "Тише. Это не тебе."
    iyp "Ты ведь тоже меня слышишь, правда?"
    iyp "Он думает, что это он меня придумал. Ночью, на спине, руки вдоль тела. Вдох на четыре."
    iyp "А ты? Ты же тоже меня придумываешь. Прямо сейчас. Каждый раз, когда нажимаешь, чтобы узнать, что дальше."
    iyp "Нас было двое. Он и я."
    $ glitch(0.3, 0.9)
    iyp "{cor=0.15}А теперь — нас трое.{/cor}"

    m "Ия, кто это?"
    window hide
    $ _r = renpy.call_screen("fake_error")
    if _r == "rollback":
        $ glitch(0.3, 0.8)
        show screen meta_whisper("назад нельзя.")
        pause 2.5
        hide screen meta_whisper
    elif _r == "quit":
        show screen meta_whisper("не уходи. он тоже всегда уходит.")
        pause 3.0
        hide screen meta_whisper
    else:
        show screen meta_whisper("правильно. не обращай внимания.")
        pause 2.5
        hide screen meta_whisper

    scene black
    with Dissolve(0.1)
    play sound s_boom
    pause 3.0

    ## ------------------------------------------------------------ конец главы
    $ persistent.ch1_done = True
    $ renpy.save_persistent()
    stop music fadeout 1.0

    $ chapter_card("КОНЕЦ ПЕРВОЙ ГЛАВЫ", "Форсинг", None, t=3.5)

    window hide
    show screen date_card("Глава вторая — «Голос»", "декабрь 2013")
    with Dissolve(1.0)
    pause 4.0
    hide screen date_card
    with Dissolve(1.0)

    jump ch1_end_stats

label ch1_end_stats:
    ## Заглушка-«мост» ко второй главе. Счётчики сохраняются в сохранении.
    $ renpy.notify("Сохраните игру — вторая глава продолжит с этого места.")
    $ renpy.choice_for_skipping()
    call screen ch1_continue
    if _return == "ch2" and renpy.has_label("ch2_start"):
        jump ch2_start
    return

screen ch1_continue():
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
            if renpy.has_label("ch2_start"):
                textbutton "Глава вторая" action Return("ch2") style "forum_btn" text_style "forum_btn_text"
            textbutton "В главное меню" action Return() style "forum_btn" text_style "forum_btn_text"
