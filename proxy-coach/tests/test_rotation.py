from coach.config import Config
from coach.detectors import Observation
from coach.rotation import RotationEngine, State

TH = Config(user_path="/nonexistent/user.json").th


def run(eng, t0, t1, dt=0.1, **kw):
    t = t0
    while t < t1:
        eng.update(Observation(t=t, **kw))
        t += dt
    return t


def test_idle_to_opener_to_main():
    e = RotationEngine(TH)
    run(e, 0, 1, in_combat_raw=False)
    assert e.state == State.IDLE
    run(e, 1, 1.5, in_combat_raw=True, daze=0.0, active="lucia")
    assert e.state == State.OPENER
    assert e.view(1.5).hints[0].id == "opener"
    e.on_ex(1.6)  # Люсия на поле
    assert e.lucia_left(2.0) is not None and abs(e.lucia_left(2.0) - 24.6) < 1e-6
    run(e, 1.6, 2.0, in_combat_raw=True, daze=0.0, active="fufu")
    e.on_ex(2.0)
    run(e, 2.0, 2.3, in_combat_raw=True, daze=0.1, active="yixuan")
    assert e.state == State.MAIN_DPS


def test_prestun_stun_post_cycle():
    e = RotationEngine(TH)
    run(e, 0, 11, in_combat_raw=True, daze=0.2)  # открытие истекает по времени
    assert e.state == State.MAIN_DPS
    run(e, 11, 11.5, in_combat_raw=True, daze=0.8)
    assert e.state == State.PRE_STUN
    assert any(h.id == "prestun" for h in e.view(11.5).hints)
    run(e, 11.5, 12, in_combat_raw=True, daze=1.0)
    assert e.state == State.STUN
    v = e.view(12)
    assert v.step == 4 and any(h.id == "stun" for h in v.hints)
    run(e, 12, 13, in_combat_raw=True, daze=0.9, ult_ready=True)
    assert e.view(13).hints[0].title == "УЛЬТА ИСЮАНЬ"
    run(e, 13, 15, in_combat_raw=True, daze=0.0)
    assert e.state == State.POST_STUN
    run(e, 15, 18, in_combat_raw=True, daze=0.0)
    assert e.state == State.MAIN_DPS


def test_parry_has_top_priority_and_expires():
    e = RotationEngine(TH)
    run(e, 0, 11, in_combat_raw=True, daze=0.8)
    e.update(Observation(t=11.0, in_combat_raw=True, daze=0.8, flash=True))
    assert e.view(11.0).hints[0].id == "parry"
    run(e, 11.1, 12.5, in_combat_raw=True, daze=0.8)
    assert all(h.id != "parry" for h in e.view(12.5).hints)


def test_lucia_warning_and_leave_combat():
    e = RotationEngine(TH)
    run(e, 0, 11, in_combat_raw=True, daze=0.1)
    e.manual_lucia(11)
    run(e, 11, 12, in_combat_raw=True, daze=0.1)
    assert all(h.id != "lucia" for h in e.view(12).hints)
    run(e, 12, 32, in_combat_raw=True, daze=0.1)  # осталось меньше 5 с
    assert any(h.id == "lucia" for h in e.view(32).hints)
    run(e, 32, 36, in_combat_raw=False)  # ульта/катсцена прячет HUD — бой ещё не кончился
    assert e.state != State.IDLE
    run(e, 36, 40, in_combat_raw=False)
    assert e.state == State.IDLE and not e.view(40).hints


def test_disabled_hints_are_hidden():
    e = RotationEngine(TH, {"prestun": False, "lucia": False})
    run(e, 0, 11, in_combat_raw=True, daze=0.2)
    run(e, 11, 11.5, in_combat_raw=True, daze=0.8)
    assert e.state == State.PRE_STUN
    assert not any(h.id in ("prestun", "lucia") for h in e.view(11.5).hints)
