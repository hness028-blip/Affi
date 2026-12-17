# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: CLEANER SCREEN
#   - the Mute button at the top is removed (say/type "mute" / "unmute" still works
#     if you ever need it)
#   - the MIC button at the bottom is moved up into the top bar, where Mute was,
#     so the answer box gets that space; it is now a bigger, shiny, hacker-style
#     rounded square with a neon glow that pulses while she listens
#   - the 8 buttons change places with every new color
from affi_base import *  # noqa
from affi_widgets import *  # noqa
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line, Rectangle
import math


class HackerMic(ButtonBehavior, Widget):
    """Bigger, shiny, hacker-style MIC: rounded square, neon glow that pulses
    while listening, corner brackets and scan lines. Uses the app's own colors."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.active = True
        self.phase = 0.0
        self.lbl = make_label("MIC", 15, TEXT, bold=True, halign="center", font=MONO)
        self.add_widget(self.lbl)
        self.bind(pos=self.draw, size=self.draw)
        Clock.schedule_interval(self._tick, 1 / 20.0)

    def set_active(self, on):
        self.active = on
        self.lbl.text = "MIC" if on else "OFF"
        self.draw()

    def _tick(self, dt):
        self.phase = (self.phase + dt * 2.2) % (2 * math.pi)
        if self.active:
            self.draw()

    def draw(self, *a):
        c = CYAN or (0.3, 0.9, 1.0)
        p = PINK or (1.0, 0.4, 0.7)
        x, y = self.pos
        w, h = self.size
        r = dp(14)
        pulse = 0.5 + 0.5 * math.sin(self.phase) if self.active else 0.0
        self.canvas.before.clear()
        with self.canvas.before:
            # neon glow
            if self.active:
                for i, a_ in ((3, 0.07), (2, 0.11), (1, 0.18)):
                    g = dp(2.5) * i * (0.8 + 0.4 * pulse)
                    Color(*c, a_ * (0.6 + 0.6 * pulse))
                    RoundedRectangle(pos=(x - g, y - g), size=(w + 2 * g, h + 2 * g),
                                     radius=[r + g])
            # body
            Color(0.03, 0.04, 0.07, 1)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[r])
            Color(*c, 0.16 if self.active else 0.05)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[r])
            # shine on the top half
            Color(1, 1, 1, 0.07)
            RoundedRectangle(pos=(x + dp(3), y + h * 0.52), size=(w - dp(6), h * 0.44),
                             radius=[r - dp(3)])
            # scan lines
            Color(*c, 0.10)
            yy = y + dp(4)
            while yy < y + h - dp(4):
                Rectangle(pos=(x + dp(6), yy), size=(w - dp(12), dp(1)))
                yy += dp(4)
            # neon border (pink + cyan)
            Color(*p, 0.55 if self.active else 0.25)
            Line(rounded_rectangle=(x + dp(1), y + dp(1), w - dp(2), h - dp(2), r),
                 width=dp(1))
            Color(*c, 1 if self.active else 0.4)
            Line(rounded_rectangle=(x + dp(3), y + dp(3), w - dp(6), h - dp(6), r - dp(2)),
                 width=dp(1.4))
            # corner brackets
            k = dp(9)
            Color(*c, 0.9 if self.active else 0.35)
            for (bx, by, sx, sy) in ((x - dp(3), y - dp(3), 1, 1), (x + w + dp(3), y - dp(3), -1, 1),
                                     (x - dp(3), y + h + dp(3), 1, -1),
                                     (x + w + dp(3), y + h + dp(3), -1, -1)):
                Line(points=[bx, by + sy * k, bx, by, bx + sx * k, by], width=dp(1.2))
        self.lbl.color = (*c, 1) if self.active else (0.6, 0.65, 0.7, 1)
        self.lbl.size = (w, h)
        self.lbl.pos = (x, y)


class AppPart21:

    def on_start(self):
        r = super().on_start()
        Clock.schedule_once(lambda dt: self._p21_move_mic(), 0.3)
        return r

    def _p21_move_mic(self):
        try:
            mute = getattr(self, "mute_btn", None)
            mic = getattr(self, "mic_btn", None)
            if mute is None or mic is None or mute.parent is None:
                return
            top = mute.parent
            idx = top.children.index(mute)
            top.remove_widget(mute)

            bottom = mic.parent
            if bottom is not None:
                bottom.remove_widget(mic)
                if bottom.parent is not None:
                    bottom.parent.remove_widget(bottom)

            new = HackerMic(size_hint=(None, None), size=(dp(62), dp(56)))
            new.bind(on_release=self.toggle_mic)
            self.mic_btn = mic = new
            top.height = dp(66)
            holder = AnchorLayout(size_hint_x=None, width=dp(74))
            holder.add_widget(mic)
            top.add_widget(holder, index=idx)
            mic.set_active(getattr(self, "listening_on", True))
            self._p21_title(top)
        except Exception:
            try:
                write_crash("part21 move mic failed")
            except Exception:
                pass

    def _new_buttons(self):
        # every color has its own button order: when the color changes,
        # the buttons change places too
        r = super()._new_buttons()
        try:
            import random
            from kivy.uix.gridlayout import GridLayout
            root = self.input.parent.parent
            for w in root.children:
                if isinstance(w, GridLayout) and any(
                        c.children and getattr(c.children[0], "text", "") == "Calculator"
                        for c in w.children):
                    kids = list(w.children)
                    random.Random(str(self.settings.get("theme", ""))).shuffle(kids)
                    w.clear_widgets()
                    for k in kids:
                        w.add_widget(k)
                    break
        except Exception:
            pass
        return r

    def _p21_title(self, top):
        # top title: "AFFI" with a small stylish "by SHUTUP" tag under it
        try:
            from kivy.uix.label import Label
            from kivy.metrics import sp
            for w in top.children:
                if isinstance(w, Label) and w.text.strip() == ASSISTANT_NAME:
                    pk = PINK or (1.0, 0.4, 0.8)
                    hexc = "%02x%02x%02x" % tuple(int(v * 255) for v in pk[:3])
                    w.markup = True
                    w.halign = "center"
                    w.valign = "middle"
                    w.text = ("[b]%s[/b]\n[size=%d][font=%s][color=%s]>_ by SHUTUP[/color]"
                              "[/font][/size]" % (ASSISTANT_NAME, int(sp(10)), MONO, hexc))
                    break
        except Exception:
            pass

    def run_command(self, text, original=None):
        t = (text or "").lower().strip(" .!?")
        if t in ("mute", "awaaz band", "chup", "chup ho jao"):
            if self.settings.get("speak", True):
                self.toggle_mute()
            return
        if t in ("unmute", "awaaz on", "awaaz chalu"):
            if not self.settings.get("speak", True):
                self.toggle_mute()
                return
        return super().run_command(text, original)
