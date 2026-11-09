## Только для разработки: автопрогон главы с случайными выборами.
## Запуск: renpy.sh novel test ch1_runs
## В сборку не попадает (см. options.rpy: game/dev/** исключено).

init python:
    def autotest_enable(seed):
        import random
        r = random.Random(seed)
        store._autotest_log = []
        store.autotest_done = False
        _preferences.text_cps = 0
        _preferences.transitions = 0

        def log(kind, val):
            store._autotest_log.append((kind, val))
            print("[autotest %s] %s -> %r" % (seed, kind, val))
            return val

        def _timed(seconds, items, timeout_value, prompt=None):
            vals = [v for _, v in items] + [timeout_value]
            return log("timed", r.choice(vals))

        def _quiet(items, prompt=None):
            return log("quiet", r.choice([v for _, v in items]))

        def _explore(spots, title=None, leave=None, seen=()):
            unseen = [v for _, _, _, v in spots if v not in seen and v != "kitchen"]
            opts = list(unseen)
            if "kitchen" in [s[3] for s in spots] and r.random() < 0.5:
                opts.append("kitchen")
            if leave and (not unseen or r.random() < 0.25):
                opts.append("leave")
            if not opts:
                opts = [v for _, _, _, v in spots]
            return log("explore", r.choice(opts))

        def _forum_index(ids, seen=(), header=None, closable=True):
            unseen = [i for i in ids if i not in seen]
            if unseen and r.random() < 0.8:
                return log("forum", r.choice(unseen))
            return log("forum", "close")

        def _forum_read(tid):
            store.forum_seen.add(tid)
            return "back"

        def _compose(text, title="", to=None):
            return log("compose", r.choice(["send", "erase"]))

        def _call(who, seconds=8.0, whisper=None, whisper_delay=2.5, clock=None):
            return log("call", r.choice(["answer", "decline", "missed"]))

        def _notebook(lines, title=None, delay=0.9, sound=True):
            log("notebook", list(lines))
            return True

        def _forcing(cycles=6, words=(), period=7.0):
            return log("forcing", r.randint(0, cycles))

        def _noop(*a, **k):
            return None

        real_call_screen = renpy.call_screen

        def _call_screen(name, *a, **k):
            if name == "fake_error":
                return log("fake_error", r.choice(["rollback", "ignore", "quit"]))
            if name == "ch2_continue":
                print("[autotest %s] REACHED ch2_continue ia=%s vera=%s san=%s pills=%s ch2=%s" % (seed, store.ia_pts, store.vera_pts, store.san, store.pills, sorted(store.ch2.keys())))
                store.autotest_done = True
                return None
            if name == "ch1_continue":
                print("[autotest %s] REACHED ch1_continue, ch1_done=%s" % (seed, persistent.ch1_done))
                store.autotest_done = True
                return None
            return real_call_screen(name, *a, **k)

        store.timed_choice = _timed
        store.quiet_choice = _quiet
        store.explore = _explore
        store.forum_index = _forum_index
        store.forum_read = _forum_read
        store.forum_compose = _compose
        store.incoming_call = _call
        store.notebook = _notebook
        store.forcing_game = _forcing
        store.glitch = _noop
        store.shake = _noop
        store.date_card = _noop
        store.chapter_card = _noop
        renpy.call_screen = _call_screen
        renpy.input = lambda *a, **k: log("input", "Кирилл")

testsuite ch1_runs:
    before testcase:
        if not screen "main_menu":
            advance until screen "main_menu" timeout 60
    testcase run_a:
        $ autotest_enable(1)
        run Start()
        advance until label ch1_end_stats timeout 2400
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))
    testcase run_b:
        $ autotest_enable(2)
        run Start()
        advance until label ch1_end_stats timeout 2400
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))
    testcase run_c:
        $ autotest_enable(3)
        run Start()
        advance until label ch1_end_stats timeout 2400
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))
    testcase run_d:
        $ autotest_enable(4)
        run Start()
        advance until label ch1_end_stats timeout 2400
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))

## Скриншоты ключевых экранов: renpy.sh novel test shots
testsuite shots:
    setup:
        $ _test.screenshot_directory = "/tmp/claude-0/-home-user-iqooneo9bl/59427f12-dd4e-5951-ae58-8a1722d877f7/scratchpad/shots"
        $ _preferences.text_cps = 0
        $ persistent.player_name = "Кирилл"
    before testcase:
        if not screen "main_menu":
            run MainMenu(confirm=False)
        advance until screen "main_menu" timeout 60
    testcase s_menu:
        pause 1.0
        screenshot "menu.png"
    testcase s_room:
        run Start("ch1_room_explore")
        pause 2.0
        screenshot "explore.png"
    testcase s_vera:
        run Start("ch1_vera_kitchen")
        advance repeat 4
        pause 1.5
        screenshot "vera_kitchen.png"
    testcase s_forum:
        $ forum_seen = set()
        run Start("ch1_forum_loop")
        pause 1.5
        screenshot "forum_index.png"
        click "Гайд. Форсинг для тех, кому некуда идти"
        pause 1.0
        screenshot "forum_thread.png"
    testcase s_forcing:
        run Start("ch1_forcing")
        advance until screen "forcing" timeout 120
        pause 6.0
        screenshot "forcing.png"
    testcase s_phone:
        run Start("ch1_days")
        advance until screen "timed_choice" timeout 120
        pause 1.0
        screenshot "phone_timed.png"
    testcase s_room_ia:
        run Start("ch1_room_inside")
        advance until screen "timed_choice" timeout 200
        screenshot "late.png"
    testcase s_call:
        run Start("ch1_call")
        advance until screen "incoming_call" timeout 120
        pause 3.0
        screenshot "call.png"

## Короткий прогон финала: renpy.sh novel test ch1_end
testsuite ch1_end:
    before testcase:
        if not screen "main_menu":
            advance until screen "main_menu" timeout 60
    testcase end_a:
        $ autotest_enable(11)
        run Start("ch1_call")
        advance until eval autotest_done timeout 300
        $ print("[autotest] END OK")
    testcase end_b:
        $ autotest_enable(12)
        run Start("ch1_call")
        advance until eval autotest_done timeout 300
        $ print("[autotest] END OK")
    testcase end_c:
        $ autotest_enable(13)
        run Start("ch1_call")
        advance until eval autotest_done timeout 300
        $ print("[autotest] END OK")

## Все меню (запускать и с RENPY_VARIANT="small phone touch mobile android"): renpy.sh novel test menus
testsuite menus:
    setup:
        $ _test.screenshot_directory = "/tmp/claude-0/-home-user-iqooneo9bl/59427f12-dd4e-5951-ae58-8a1722d877f7/scratchpad/shots"
    before testcase:
        if not screen "main_menu":
            advance until screen "main_menu" timeout 60
    testcase m_main:
        run ShowMenu("preferences")
        pause 1.0
        screenshot "prefs.png"
        run ShowMenu("load")
        pause 1.0
        screenshot "load.png"
        run ShowMenu("about")
        pause 1.0
        screenshot "about.png"
        run Return()
        pause 0.5
        screenshot "main.png"
    testcase m_ingame:
        $ autotest_enable(21)
        run Start("ch1_vera_kitchen")
        advance repeat 6
        pause 1.0
        screenshot "ingame.png"
        run ShowMenu("save")
        pause 1.0
        screenshot "save.png"
        run ShowMenu("history")
        pause 1.0
        screenshot "history.png"
        run ShowMenu("preferences")
        pause 1.0
        run Return()
        $ print("[autotest] MENUS OK")

## Свои экраны на телефоне: RENPY_VARIANT="small phone touch mobile android" renpy.sh novel test ui
testsuite ui:
    setup:
        $ _test.screenshot_directory = "/tmp/claude-0/-home-user-iqooneo9bl/59427f12-dd4e-5951-ae58-8a1722d877f7/scratchpad/shots"
        $ _preferences.text_cps = 0
    before testcase:
        if not screen "main_menu":
            run MainMenu(confirm=False)
        advance until screen "main_menu" timeout 60
    testcase u_forum:
        run Start("ch1_forum_loop")
        pause 1.5
        screenshot "u_forum.png"
        click "Лиза. Дневник (почти два года)"
        pause 1.0
        screenshot "u_thread.png"
    testcase u_compose:
        run Start("ch1_forum_after")
        advance until screen "forum_compose" timeout 60
        pause 2.0
        screenshot "u_compose.png"
    testcase u_explore:
        run Start("ch1_room_explore")
        pause 1.5
        screenshot "u_explore.png"
    testcase u_sms:
        run Start("ch1_days")
        advance until screen "timed_choice" timeout 120
        pause 1.0
        screenshot "u_sms.png"
    testcase u_forcing:
        run Start("ch1_forcing")
        advance until screen "timed_choice" timeout 120
        pause 1.0
        screenshot "u_choice.png"
    testcase u_call:
        run Start("ch1_call")
        advance until screen "incoming_call" timeout 120
        pause 3.0
        screenshot "u_call.png"
    testcase u_notebook:
        $ persistent.player_name = "Кирилл"
        run Start("ch1_notebook")
        advance until screen "notebook" timeout 120
        pause 9.0
        screenshot "u_notebook.png"
        $ print("[autotest] UI OK")


## Глава 2: renpy.sh novel test ch2_runs
testsuite ch2_runs:
    before testcase:
        if not screen "main_menu":
            advance until screen "main_menu" timeout 60
    testcase c2_a:
        $ autotest_enable(31)
        $ persistent.player_name = "Кирилл"
        run Start("ch2_start")
        advance until eval autotest_done timeout 1500
    testcase c2_b:
        $ autotest_enable(32)
        run Start("ch2_start")
        advance until eval autotest_done timeout 1500


## Финал главы 2 + мостик: renpy.sh novel test ch2_end
testsuite ch2_end:
    before testcase:
        if not screen "main_menu":
            run MainMenu(confirm=False)
        advance until screen "main_menu" timeout 60
    testcase e2_a:
        $ autotest_enable(42)
        run Start("ch2_newyear")
        advance until eval autotest_done timeout 600
    testcase e2_b:
        $ autotest_enable(43)
        run Start("ch2_newyear")
        advance until eval autotest_done timeout 600
    testcase e2_c:
        $ autotest_enable(44)
        run Start("ch2_newyear")
        advance until eval autotest_done timeout 600


## Мостик между главами: renpy.sh novel test ch2_bridge
testsuite ch2_bridge:
    testcase e2_bridge:
        $ autotest_enable(41)
        run Start("ch2_start")
        advance until eval (store.ch2.get("hid_notebook_pages")) timeout 300
        $ print("[autotest] BRIDGE OK")
