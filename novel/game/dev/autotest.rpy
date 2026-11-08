## Только для разработки: автопрогон главы с случайными выборами.
## Запуск: renpy.sh novel test ch1_runs
## В сборку не попадает (см. options.rpy: game/dev/** исключено).

init python:
    def autotest_enable(seed):
        import random
        r = random.Random(seed)
        store._autotest_log = []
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
            if name == "ch1_continue":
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
        advance until label ch1_end_stats timeout 900
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))
    testcase run_b:
        $ autotest_enable(2)
        run Start()
        advance until label ch1_end_stats timeout 900
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))
    testcase run_c:
        $ autotest_enable(3)
        run Start()
        advance until label ch1_end_stats timeout 900
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))
    testcase run_d:
        $ autotest_enable(4)
        run Start()
        advance until label ch1_end_stats timeout 900
        $ print("[autotest] stats ia=%s vera=%s san=%s pills=%s flags=%s" % (ia_pts, vera_pts, san, pills, sorted(ch1.keys())))
