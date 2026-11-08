## Мини-игра «Форсинг»: дыхание и фокус.
##
## Кольцо медленно расширяется (вдох) и сжимается (выдох).
## Нужно коснуться экрана в момент, когда кольцо совпадёт с бледным контуром — на вершине вдоха.
## Каждое попадание — одна деталь, которая «проявляется». Возвращает число попаданий.
##
##   $ score = forcing_game(cycles=6, words=["тепло", "волосы", ...])

init python:

    import math
    import pygame

    class ForcingGame(renpy.Displayable):

        def __init__(self, cycles=6, period=7.0, words=(), window=0.8, **kwargs):
            super(ForcingGame, self).__init__(**kwargs)
            self.cycles = cycles
            self.period = period
            self.words = list(words)
            self.window = window
            self.start = None
            self.score = 0
            self.tapped = set()
            self.found = []           # (word, angle)
            self.feedback = ""
            self.feedback_st = -10.0
            self.end_st = None
            self.ring = renpy.displayable("images/fx/ring.png")
            self.glow = renpy.displayable("images/fx/glow.png")
            self.last_st = 0.0

        def _phase(self, st):
            t = st - self.start
            cycle = int(t // self.period)
            ph = (t % self.period) / self.period
            return cycle, ph

        def _zoom(self, ph):
            # минимум в ph=0, максимум в ph=0.5
            return 0.32 + 0.68 * (0.5 - 0.5 * math.cos(ph * 2 * math.pi))

        def render(self, width, height, st, at):
            if self.start is None:
                self.start = st + 1.5     # полторы секунды тишины перед началом
            self.last_st = st
            r = renpy.Render(width, height)
            cx, cy = width / 2.0, height / 2.0 - 40

            def blit_center(d, x, y):
                cr = renpy.render(d, width, height, st, at)
                w, h = cr.get_size()
                r.blit(cr, (int(x - w / 2), int(y - h / 2)))

            # свечение — растёт с попаданиями
            g = Transform(self.glow, zoom=1.0 + self.score * 0.35, alpha=min(0.85, 0.08 + self.score * 0.13))
            blit_center(g, cx, cy)

            if st < self.start:
                blit_center(Text("закрой глаза. дыши.", style="forcing_hint"), cx, height - 170)
                renpy.redraw(self, 0)
                return r

            cycle, ph = self._phase(st)

            if cycle >= self.cycles:
                if self.end_st is None:
                    self.end_st = st
                    renpy.timeout(2.0)
                fade = max(0.0, 1.0 - (st - self.end_st) / 1.8)
                blit_center(Transform(self.ring, zoom=0.32, alpha=0.5 * fade), cx, cy)
            else:
                z = self._zoom(ph)
                blit_center(Transform(self.ring, zoom=1.0, alpha=0.16), cx, cy)
                near = abs(ph - 0.5) * self.period < self.window
                blit_center(Transform(self.ring, zoom=z, alpha=0.95 if near else 0.7), cx, cy)
                hint = "вдох..." if ph < 0.5 else "выдох..."
                blit_center(Text(hint, style="forcing_hint"), cx, height - 170)
                blit_center(Text("%d / %d" % (min(cycle + 1, self.cycles), self.cycles), style="forcing_count"), width - 120, 70)

            # найденные слова — по кругу
            for word, ang in self.found:
                rad = 360
                x = cx + math.cos(ang) * rad * 1.25
                y = cy + math.sin(ang) * rad * 0.82
                blit_center(Text(word, style="forcing_word"), x, y)

            # отклик на касание
            fb_age = st - self.feedback_st
            if self.feedback and fb_age < 1.6:
                a = 1.0 - fb_age / 1.6
                blit_center(Transform(Text(self.feedback, style="forcing_feedback"), alpha=a), cx, cy)

            renpy.redraw(self, 0)
            return r

        def event(self, ev, x, y, st):
            if self.end_st is not None and st - self.end_st > 1.9:
                return self.score

            if self.start is None or st < self.start:
                return None

            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                cycle, ph = self._phase(st)
                if cycle >= self.cycles or cycle in self.tapped:
                    raise renpy.IgnoreEvent()
                self.tapped.add(cycle)
                dist = abs(ph - 0.5) * self.period
                if dist < self.window:
                    self.score += 1
                    word = self.words[(self.score - 1) % len(self.words)] if self.words else "..."
                    ang = -math.pi / 2 + (self.score - 1) * (2 * math.pi / max(1, self.cycles)) + 0.35
                    self.found.append((word, ang))
                    self.feedback = word
                    renpy.sound.play("audio/sfx/chime_soft.ogg")
                else:
                    self.feedback = "рано..." if ph < 0.5 else "мысль ускользнула"
                    renpy.sound.play("audio/sfx/thud_soft.ogg")
                self.feedback_st = st
                renpy.redraw(self, 0)
                raise renpy.IgnoreEvent()

            return None

        def visit(self):
            return [self.ring, self.glow]

    def forcing_game(cycles=6, words=(), period=7.0):
        return renpy.call_screen("forcing", cycles=cycles, words=words, period=period)

style forcing_hint is text:
    font "fonts/PTSerif-Italic.ttf"
    size 36
    color "#8c8c8c"

style forcing_count is text:
    font "fonts/PTMono-Regular.ttf"
    size 24
    color "#555555"

style forcing_word is text:
    font "fonts/PTSerif-Italic.ttf"
    size 38
    color "#e6e6e6"
    outlines [(1, "#ffffff22", 0, 0)]

style forcing_feedback is forcing_word:
    size 46

screen forcing(cycles=6, words=(), period=7.0):
    modal True
    zorder 12
    add Solid("#080808")
    add ForcingGame(cycles=cycles, words=words, period=period)
    text "коснись экрана, когда кольцо совпадёт с контуром":
        font "fonts/PTMono-Regular.ttf" size 20 color "#444444"
        xalign 0.5 yalign 0.98
