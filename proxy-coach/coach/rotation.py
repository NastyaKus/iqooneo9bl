"""Логика ротации Исюань / Фуфу / Люсия: стейт-машина и подсказки.

Не зависит от Qt и от экрана: на вход Observation и события клавиш, на выход — View.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .detectors import Observation


class State(str, Enum):
    IDLE = "IDLE"
    OPENER = "OPENER"
    MAIN_DPS = "MAIN_DPS"
    PRE_STUN = "PRE_STUN"
    STUN = "STUN"
    POST_STUN = "POST_STUN"


STATE_LABELS = {
    State.IDLE: "вне боя",
    State.OPENER: "открытие",
    State.MAIN_DPS: "исюань на поле",
    State.PRE_STUN: "скоро стан",
    State.STUN: "СТАН",
    State.POST_STUN: "после стана",
}

STEPS = (
    ("ЛЮСИЯ", "EX · бафф"),
    ("ФУФУ", "EX · стан"),
    ("ИСЮАНЬ", "копим стан"),
    ("РЕФРЕШ", "Люсия + Фуфу EX"),
    ("ЦЕПОЧКА", "→ ульта Исюань"),
)


@dataclass
class Hint:
    id: str
    title: str
    sub: str = ""
    priority: int = 0
    tone: str = "yellow"  # yellow | teal | red | white
    expires: float = 0.0
    born: float = 0.0


@dataclass
class View:
    t: float
    state: State
    step: int
    hints: list[Hint]
    lucia_left: float | None
    lucia_total: float
    daze: float | None
    ult_ready: bool
    active: str | None
    in_combat: bool
    obs: Observation | None = None
    log: list[str] = field(default_factory=list)


class RotationEngine:
    def __init__(self, thresholds: dict, enabled: dict | None = None):
        self.th = thresholds
        self.enabled = enabled or {}
        self.reset()

    def reset(self) -> None:
        self.state = State.IDLE
        self.state_since = 0.0
        self.lucia_until: float | None = None
        self.fufu_ex_at: float | None = None
        self.last_combat_seen = -1e9
        self.active: str | None = None
        self.hints: dict[str, Hint] = {}
        self.cooldowns: dict[str, float] = {}
        self.last_obs: Observation | None = None
        self.log: list[str] = []

    # ---------- события ----------
    def on_ex(self, t: float) -> None:
        """Игрок нажал клавишу EX. Кому засчитать — решает детектор портрета."""
        if self.active == "lucia":
            self._lucia_cast(t)
        elif self.active == "fufu":
            self.fufu_ex_at = t
            self._say(t, "фуфу ex")

    def manual_lucia(self, t: float) -> None:
        """Запасной хоткей: «я только что прожал EX Люсией»."""
        self._lucia_cast(t)

    def _lucia_cast(self, t: float) -> None:
        self.lucia_until = t + self.th["lucia_buff_s"]
        self.hints.pop("lucia", None)
        self._say(t, "люсия ex → бафф 25с")

    # ---------- основной тик ----------
    def update(self, obs: Observation) -> None:
        t = obs.t
        self.last_obs = obs
        if obs.active:
            self.active = obs.active

        if obs.in_combat_raw:
            self.last_combat_seen = t
        in_combat = t - self.last_combat_seen <= self.th["combat_grace_s"]

        if not in_combat:
            if self.state != State.IDLE:
                self._goto(State.IDLE, t)
                self.hints.clear()
            return

        if self.state == State.IDLE:
            self._goto(State.OPENER, t)
            self.fufu_ex_at = None
            if self.enabled.get("opener", True):
                self._hint(t, Hint("opener", "ЛЮСИЯ EX → ФУФУ EX", "потом Исюань на поле", 30, "teal"), ttl=6.0)

        daze = obs.daze if obs.daze is not None else 0.0
        st = self.state
        age = t - self.state_since

        if st == State.OPENER:
            buffed = self.lucia_until is not None and self.lucia_until > t
            fufu_done = self.fufu_ex_at is not None and self.fufu_ex_at >= self.state_since
            if (buffed and (fufu_done or age > 6.0)) or age > 10.0:
                self.hints.pop("opener", None)
                self._goto(State.MAIN_DPS, t)
            elif daze >= self.th["prestun_daze"]:
                self.hints.pop("opener", None)
                self._goto(State.PRE_STUN, t)

        elif st in (State.MAIN_DPS, State.POST_STUN):
            if st == State.POST_STUN and age > 2.5:
                self._goto(State.MAIN_DPS, t)
            if daze >= self.th["stun_daze"]:
                self._goto(State.STUN, t)
            elif daze >= self.th["prestun_daze"]:
                self._goto(State.PRE_STUN, t)

        elif st == State.PRE_STUN:
            if daze >= self.th["stun_daze"]:
                self._goto(State.STUN, t)
            elif daze < self.th["prestun_daze"] - 0.15:
                self._goto(State.MAIN_DPS, t)

        elif st == State.STUN:
            if age > self.th["stun_max_s"] or (age > 1.5 and daze <= self.th["stun_end_daze"]):
                self._goto(State.POST_STUN, t)

        self._state_hints(t, obs)

    def _state_hints(self, t: float, obs: Observation) -> None:
        en = self.enabled
        st = self.state

        if st == State.PRE_STUN and en.get("prestun", True):
            self._hint(t, Hint("prestun", "РЕФРЕШ БАФФОВ", "Люсия EX → Фуфу EX → назад на Исюань", 50, "yellow"), ttl=0.4)
        else:
            self.hints.pop("prestun", None)

        if st == State.STUN and en.get("stun", True):
            if obs.ult_ready and en.get("ult", True):
                self._hint(t, Hint("stun", "УЛЬТА ИСЮАНЬ", "цепочка закончилась — жми ульту", 70, "red"), ttl=0.4)
            else:
                self._hint(t, Hint("stun", "СТАН · ЦЕПОЧКА", "закончи цепочку на Исюань", 60, "red"), ttl=0.4)
        else:
            self.hints.pop("stun", None)

        if st == State.POST_STUN:
            self._hint(t, Hint("post", "ПРОВЕРЬ БАФФ ЛЮСИИ", "и снова копим стан", 20, "teal"), ttl=0.4)
        else:
            self.hints.pop("post", None)

        left = self.lucia_left(t)
        if en.get("lucia", True) and st not in (State.STUN, State.OPENER):
            if left is None or left <= self.th["lucia_warn_s"]:
                sub = "бафф кончился" if not left else f"бафф кончится через {left:.0f}с"
                self._hint(t, Hint("lucia", "ЛЮСИЯ EX", sub, 40, "teal"), ttl=0.4)
            else:
                self.hints.pop("lucia", None)
        else:
            self.hints.pop("lucia", None)

        if obs.flash and en.get("parry", True):
            self._hint(t, Hint("parry", "SWITCH!", "быстрая помощь · парирование", 100, "yellow"), ttl=0.9, force=True)

    # ---------- служебное ----------
    def _goto(self, st: State, t: float) -> None:
        if st != self.state:
            self.state, self.state_since = st, t
            self._say(t, f"→ {STATE_LABELS[st]}")

    def _hint(self, t: float, h: Hint, ttl: float, force: bool = False) -> None:
        old = self.hints.get(h.id)
        h.born = old.born if (old and not force and old.title == h.title) else t
        h.expires = t + ttl
        self.hints[h.id] = h

    def _say(self, t: float, msg: str) -> None:
        self.log.append(f"{t:7.1f}  {msg}")
        del self.log[:-40]

    def lucia_left(self, t: float) -> float | None:
        if self.lucia_until is None:
            return None
        left = self.lucia_until - t
        return left if left > 0 else None

    def step(self, t: float) -> int:
        st = self.state
        if st == State.OPENER:
            if self.lucia_left(t) is None:
                return 0
            return 1 if self.fufu_ex_at is None or self.fufu_ex_at < self.state_since else 2
        return {State.IDLE: -1, State.MAIN_DPS: 2, State.POST_STUN: 2,
                State.PRE_STUN: 3, State.STUN: 4}.get(st, -1)

    def view(self, t: float) -> View:
        for k in [k for k, h in self.hints.items() if h.expires < t]:
            del self.hints[k]
        hints = sorted(self.hints.values(), key=lambda h: -h.priority)
        obs = self.last_obs
        return View(
            t=t,
            state=self.state,
            step=self.step(t),
            hints=hints,
            lucia_left=self.lucia_left(t),
            lucia_total=self.th["lucia_buff_s"],
            daze=obs.daze if obs else None,
            ult_ready=bool(obs and obs.ult_ready),
            active=self.active,
            in_combat=self.state != State.IDLE,
            obs=obs,
            log=list(self.log[-8:]),
        )
