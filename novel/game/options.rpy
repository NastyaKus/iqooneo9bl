## Основные настройки игры «Нас двое».

define config.name = _("Нас двое")
define gui.show_name = False
define config.version = "0.2.1-ch2"

define gui.about = _p("""
Личная визуальная новелла. Не для распространения.

Глава 1 — «Форсинг».

Эта история о горе, одиночестве, психическом расстройстве и самоповреждении.
Если тебе сейчас плохо — пожалуйста, поговори с живым человеком.
Телефон доверия (бесплатно, круглосуточно): 8-800-2000-122.
""")

define build.name = "nasdvoe"

define config.has_sound = True
define config.has_music = True
define config.has_voice = False

define config.main_menu_music = "audio/music/title.ogg"

define config.enter_transition = Dissolve(.4)
define config.exit_transition = Dissolve(.4)
define config.intra_transition = Dissolve(.3)
define config.after_load_transition = Dissolve(.5)
define config.end_game_transition = Fade(.5, .5, .5)

define config.window = "auto"
define config.window_show_transition = Dissolve(.25)
define config.window_hide_transition = Dissolve(.25)

## Скорость текста по умолчанию — печать, а не мгновенно.
default preferences.text_cps = 45
default preferences.afm_time = 15
default preferences.music_volume = 0.7
default preferences.sfx_volume = 0.8

define config.default_language = "russian"

define config.save_directory = "nasdvoe-2013"
define config.window_icon = "gui/window_icon.png"

## Откат назад разрешён, но не через таймерные выборы (см. core/timed_choice.rpy).
define config.rollback_enabled = True
define config.hard_rollback_limit = 50

## Мобильные: альбомная ориентация задаётся в .android.json.

init python:
    build.classify('**~', None)
    build.classify('**.bak', None)
    build.classify('**/.**', None)
    build.classify('**/#**', None)
    build.classify('**/thumbs.db', None)
    build.classify('game/**.rpy', None)
    build.classify('game/tl/None/**', None)
    build.classify('game/dev/**', None)
    build.documentation('*.html')
    build.documentation('*.txt')

    build.archive("assets", "all")
    build.classify("game/**.png", "assets")
    build.classify("game/**.jpg", "assets")
    build.classify("game/**.webp", "assets")
    build.classify("game/**.ogg", "assets")
    build.classify("game/**.opus", "assets")
    build.classify("game/**.ttf", "assets")
    build.classify("game/**.otf", "assets")

define build.itch_project = None
