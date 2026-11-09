## Персонажи, скрытые счётчики, определения картинок с заглушками.

## ---------------------------------------------------------------- стили текста
style nas_narr is say_dialogue:
    color "#c9c9c9"

style nas_ia_what is say_dialogue:
    font "fonts/PTSerif-Italic.ttf"
    color "#f4f4f4"
    outlines [(1, "#ffffff18", 0, 0)]

style nas_ia_who is say_label:
    color "#e8e8e8"
    font "fonts/PTSerif-Italic.ttf"

style nas_vera_who is say_label:
    color "#bdbdbd"

style nas_think is say_dialogue:
    color "#9a9a9a"
    italic False

## ---------------------------------------------------------------- персонажи
## Повествование от первого лица — голос Миши в голове.
define narrator = Character(None, what_style="nas_narr")

## Миша вслух.
define m = Character("Миша", who_color="#a8a8a8", what_prefix="— ")

## Вера.
define v = Character("Вера", who_style="nas_vera_who", what_prefix="— ")

## Ия. Её реплики без кавычек и тире: она не звучит, она — есть.
define iy = Character("Ия", who_style="nas_ia_who", what_style="nas_ia_what", what_textshader="dissolve:u__duration=6.0")
## Ия до того, как у неё появилось имя.
define iyq = Character(" ", who_style="nas_ia_who", what_style="nas_ia_what", what_textshader="dissolve:u__duration=8.0")
## Ия, которая говорит уже не с Мишей.
define iyp = Character("Ия", who_style="nas_ia_who", what_style="nas_ia_what", what_textshader="jitter:u__jitter=1.2,1.2", ctc=None)

define mom = Character("Мама", who_color="#9c9c9c", what_prefix="— ")
define galya = Character("Тётя Галя", who_color="#9a9a9a", what_prefix="— ")
define cashier = Character("Кассирша", who_color="#8a8a8a", what_prefix="— ")
define unk = Character("???", who_color="#8a8a8a", what_prefix="— ")
define nvl_n = Character(None, kind=nvl)

## ---------------------------------------------------------------- скрытые счётчики
## Игрок их не видит. См. story.md.
default ia_pts = 0
default vera_pts = 5
default san = 100
default pills = 0

## черты Ии, выбранные в форсинге
default ia_voice = "тихий"     # тихий / звонкий / хрипловатый
default ia_nature = "нежная"   # нежная / насмешливая / серьёзная
default ia_origin = "сон"      # сон / детство / ниоткуда

## флаги главы 1 и 2
default ch1 = {}
default ch2 = {}

init python:
    def add(ia=0, vera=0, sanity=0, pill=0):
        store.ia_pts += ia
        store.vera_pts += vera
        store.san = max(0, min(100, store.san + sanity))
        store.pills += pill

    def flag(name, value=True):
        store.ch1[name] = value

    def has(name):
        return store.ch1.get(name, False) or store.ch2.get(name, False)

    def flag2(name, value=True):
        store.ch2[name] = value

## ---------------------------------------------------------------- картинки
## Арт подкладывается в images/bg, images/sprites, images/cg.
## Если файла нет — показывается серая заглушка с подписью, игра не падает.
init -5 python:

    def _nas_find(base):
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            if renpy.loadable(base + ext):
                return base + ext
        return None

    def _nas_placeholder_bg(label):
        return Fixed(
            Solid("#262626"),
            Text(label, font="fonts/PTMono-Regular.ttf", size=34, color="#4a4a4a", xalign=0.5, yalign=0.5),
            xysize=(1920, 1080),
        )

    def _nas_placeholder_sprite(who, label):
        return Fixed(
            "images/placeholder/silhouette_%s.png" % ("ia" if who == "ia" else "vera"),
            Text(label, font="fonts/PTMono-Regular.ttf", size=28, color="#7a7a7a", xalign=0.5, ypos=760),
            xysize=(760, 1040),
        )

    NAS_BG = [
        "room_night", "room_day", "kitchen", "hallway", "grandma_room",
        "stairwell", "yard", "street", "ward",
        # глава 2
        "cemetery", "room_newyear", "kitchen_night", "sokolov_kitchen", "shop",
    ]
    NAS_CG = [
        "childhood_photo", "vera_lamp", "pills_hand", "ia_bed", "window",
        # глава 2
        "ia_windowsill", "grave", "newyear", "doorway", "hand",
    ]
    NAS_SPRITES = {
        "vera": ["neutral", "smile", "sad", "worried", "angry", "cry", "shocked", "blush", "tipsy", "hurt"],
        "ia": ["neutral", "smile", "sad", "creepy", "jealous", "playful", "frightened", "laugh", "cold"],
        "galya": ["neutral", "drunk"],
    }

    for _n in NAS_BG:
        _f = _nas_find("images/bg/" + _n) or _nas_find("images/bg/bg_" + _n)
        renpy.image(("bg", _n), _f if _f else _nas_placeholder_bg("фон: " + _n))

    for _n in NAS_CG:
        _f = _nas_find("images/cg/" + _n) or _nas_find("images/cg/cg_" + _n)
        renpy.image(("cg", _n), _f if _f else _nas_placeholder_bg("cg: " + _n))

    for _who, _emos in NAS_SPRITES.items():
        for _e in _emos:
            _f = _nas_find("images/sprites/%s_%s" % (_who, _e))
            renpy.image((_who, _e), _f if _f else _nas_placeholder_sprite(_who, _who + " " + _e))

image black = Solid("#000")
image darkgrey = Solid("#141414")
image white = Solid("#d8d8d8")

## Размытая, призрачная Ия — делается из нейтрального спрайта.
image ia blur = Transform("ia neutral", blur=14, alpha=0.55)
image ia faint = Transform("ia neutral", blur=5, alpha=0.75)

## Пустые фоны для сцен «в голове».
image bg void = Solid("#0b0b0b")
image bg mind:
    contains:
        Solid("#101010")
    contains:
        "images/fx/glow.png"
        xalign 0.5 yalign 0.5 zoom 2.2 alpha 0.25
        block:
            ease 4.0 alpha 0.35 zoom 2.35
            ease 4.0 alpha 0.22 zoom 2.2
            repeat
