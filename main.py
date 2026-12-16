# AFFI - AI Assistant (advanced HUD design)
# Dark navy theme, animated core ring that reacts to your voice,
# battery ring, radar sweep, stat cards, quick app buttons, big mic button.
# AI brain: Google Gemini (free key). Chats, writes code, builds websites.
# The API key is typed inside the app (Key button) and saved only on the phone.

import os
import re
import ssl
import json
import math
import datetime
import threading
import urllib.request
import urllib.error

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.core.clipboard import Clipboard
from kivy.storage.jsonstore import JsonStore
from kivy.graphics import Color, Line, Ellipse, RoundedRectangle
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.utils import platform

# ---------------- colors ----------------
BG = (0.035, 0.06, 0.10, 1)
CARD = (0.06, 0.10, 0.16, 1)
BORDER = (0.13, 0.22, 0.34, 1)
CYAN = (0.20, 0.75, 1.00)
BLUE = (0.35, 0.45, 1.00)
PURPLE = (0.65, 0.45, 0.95)
PINK = (0.95, 0.45, 0.80)
TEXT = (1, 1, 1, 1)
MUTED = (0.58, 0.66, 0.76, 1)
MONO = "RobotoMono-Regular"

USER_NAME = "Aftab"

# ---------------- moods ----------------
# Each mood changes the reply style, voice pitch/speed and accent color.
MOODS = {
    "Girlfriend": {
        "desc": "Warm, affectionate, and playful",
        "color": (0.95, 0.45, 0.75),
        "pitch": 1.25, "speed": 1.0,
        "hello": "Hi jaan, main yahin hoon. Bolo kya karun?",
        "open": "Lo jaan, {app} khol diya.",
        "time": "Jaan, abhi {time} baj rahe hain.",
        "battery": "Battery {batt} percent hai, charge kar lo na please.",
        "unknown": "Hmm jaan, ye samajh nahi aaya, phir se bolo na.",
    },
    "Partner": {
        "desc": "Attentive, honest, and dependable",
        "color": (0.25, 0.75, 1.0),
        "pitch": 1.0, "speed": 1.0,
        "hello": "Main sun raha hoon. Batao kya karna hai.",
        "open": "Theek hai, {app} khol raha hoon.",
        "time": "Abhi {time} ho rahe hain.",
        "battery": "Battery {batt} percent hai.",
        "unknown": "Sach kahun to ye samajh nahi aaya. Ek baar aur bolo.",
    },
    "Assistant": {
        "desc": "Capable, direct, and easy to talk to",
        "color": (0.40, 0.60, 1.0),
        "pitch": 1.0, "speed": 1.05,
        "hello": "Assistant ready. Command boliye.",
        "open": "Opening {app}.",
        "time": "Time is {time}.",
        "battery": "Battery at {batt} percent.",
        "unknown": "Command not recognized. Please repeat.",
    },
    "Zen": {
        "desc": "Calm, present, and unhurried",
        "color": (0.25, 0.85, 0.60),
        "pitch": 0.9, "speed": 0.85,
        "hello": "Saans lijiye. Main yahin hoon, aaram se boliye.",
        "open": "Aaram se, {app} khul raha hai.",
        "time": "Abhi {time} hain. Koi jaldi nahi.",
        "battery": "Battery {batt} percent hai. Sab theek hai.",
        "unknown": "Koi baat nahi, dobara aaram se boliye.",
    },
    "Hype": {
        "desc": "Energetic, specific, and motivating",
        "color": (1.0, 0.75, 0.15),
        "pitch": 1.15, "speed": 1.2,
        "hello": "Let's gooo! Bolo bhai, aaj kya todna hai?",
        "open": "Boom! {app} open! Chalo shuru karo!",
        "time": "{time} baj gaye! Time waste nahi karna, chalo!",
        "battery": "{batt} percent battery! Full power mein raho!",
        "unknown": "Arre bhai, phir se bolo, full energy ke saath!",
    },
}
DEFAULT_MOOD = "Assistant"

# ---------------- AI (Gemini) ----------------
GEMINI_MODELS = ["gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash"]
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

BASE_RULES = (
    "You are AFFI, a voice assistant app on the phone of a user named Aftab in Pakistan. "
    "He speaks Urdu/Hindi mixed with English. Always reply in Roman Urdu "
    "(Urdu written in English letters), unless he writes in English. "
    "Keep spoken replies short: 1 to 3 sentences, no markdown, no emojis, "
    "because your reply is read aloud. "
)
MOOD_STYLE = {
    "Girlfriend": "Personality: warm, affectionate and playful, like a caring girlfriend. "
                  "Sweet but respectful, never explicit.",
    "Partner": "Personality: attentive, honest and dependable, like a trusted partner.",
    "Assistant": "Personality: capable, direct and easy to talk to.",
    "Zen": "Personality: calm, present and unhurried. Speak gently.",
    "Hype": "Personality: energetic, specific and motivating, like a hype coach.",
}
CODE_RULES = (
    "The user wants code. Reply with ONE short Roman Urdu sentence, then the full "
    "working code inside a single ``` code block. Code comments in English."
)
SITE_RULES = (
    "Build a complete, modern, mobile-friendly website as ONE single HTML file with "
    "all CSS and JavaScript inside it. No external images (use CSS gradients, emojis "
    "or inline SVG). Make it look professional. Reply with ONLY the HTML, "
    "starting with <!DOCTYPE html>. No explanation."
)

SITE_WORDS = ("website", "web site", "webpage", "web page", "landing page")
CODE_WORDS = ("code", "program", "script", "function", "python", "javascript",
              "html", "css", "kotlin", "c++", "sql")

ASSISTANT_NAME = "AFFI"

Window.clearcolor = BG
Window.softinput_mode = "below_target"   # keyboard does not hide text boxes
ANDROID = platform == "android"

if ANDROID:
    from jnius import autoclass, PythonJavaClass, java_method
    from android.runnable import run_on_ui_thread
    from android.permissions import request_permissions, Permission

    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    Intent = autoclass("android.content.Intent")
    IntentFilter = autoclass("android.content.IntentFilter")
    BatteryManager = autoclass("android.os.BatteryManager")
    SpeechRecognizer = autoclass("android.speech.SpeechRecognizer")
    TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
    WebView = autoclass("android.webkit.WebView")
    LayoutParams = autoclass("android.view.ViewGroup$LayoutParams")
    Locale = autoclass("java.util.Locale")
    RecognizerIntent = autoclass("android.speech.RecognizerIntent")
else:
    def run_on_ui_thread(f):
        return f

APPS = {
    "youtube": "com.google.android.youtube",
    "whatsapp": "com.whatsapp",
    "instagram": "com.instagram.android",
    "facebook": "com.facebook.katana",
    "chrome": "com.android.chrome",
    "camera": "com.android.camera",
    "settings": "com.android.settings",
    "gmail": "com.google.android.gm",
    "maps": "com.google.android.apps.maps",
    "play store": "com.android.vending",
}

HEALTH_NAMES = {1: "Unknown", 2: "Good", 3: "Overheat", 4: "Dead",
                5: "Over volt", 6: "Failure", 7: "Cold"}


# ---------------- helpers ----------------
def gradient_text(text):
    stops = [CYAN, BLUE, PURPLE, PINK]
    n = len(text)
    out = ""
    for i, ch in enumerate(text):
        t = i / max(n - 1, 1) * (len(stops) - 1)
        j = min(int(t), len(stops) - 2)
        f = t - j
        c = [stops[j][k] + (stops[j + 1][k] - stops[j][k]) * f for k in range(3)]
        out += "[color=%02x%02x%02x]%s[/color]" % (
            int(c[0] * 255), int(c[1] * 255), int(c[2] * 255), ch)
    return out


def make_label(text="", size=16, color=TEXT, bold=False, halign="left",
               font=None, markup=False, height=None):
    kw = dict(text=text, font_size=sp(size), color=color, bold=bold,
              halign=halign, valign="middle", markup=markup)
    if font:
        kw["font_name"] = font
    lbl = Label(**kw)
    lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
    if height:
        lbl.size_hint_y = None
        lbl.height = dp(height)
    return lbl


class Card(BoxLayout):
    def __init__(self, radius=20, fill=CARD, border=BORDER, **kw):
        super().__init__(**kw)
        self.radius = dp(radius)
        with self.canvas.before:
            self.fill_color = Color(*fill)
            self.bg = RoundedRectangle(radius=[self.radius])
            self.border_color = Color(*border)
            self.bd = Line(rounded_rectangle=(0, 0, 10, 10, self.radius), width=1.1)
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *a):
        self.bg.pos = self.pos
        self.bg.size = self.size
        self.bd.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)


class PillButton(ButtonBehavior, Card):
    def __init__(self, text, **kw):
        super().__init__(radius=26, **kw)
        self.add_widget(make_label(text, 16, TEXT, bold=True, halign="center"))

    def on_press(self):
        self.border_color.rgba = (*CYAN, 1)

    def on_release(self):
        self.border_color.rgba = BORDER


class MoodRow(ButtonBehavior, Card):
    def __init__(self, name, desc, color, active, **kw):
        fill = (color[0] * 0.25, color[1] * 0.12, color[2] * 0.22, 1) if active else CARD
        border = (*color, 1) if active else BORDER
        super().__init__(radius=18, fill=fill, border=border,
                         padding=(dp(14), dp(8)), spacing=dp(12),
                         size_hint_y=None, height=dp(72), **kw)
        dot = Widget(size_hint_x=None, width=dp(14))
        with dot.canvas:
            Color(*color, 1)
            dot_e = Ellipse(size=(dp(12), dp(12)))
        dot.bind(pos=lambda w, p: setattr(dot_e, "pos", (w.x, w.center_y - dp(6))),
                 size=lambda w, s: setattr(dot_e, "pos", (w.x, w.center_y - dp(6))))
        self.add_widget(dot)
        col = BoxLayout(orientation="vertical")
        col.add_widget(make_label(name, 19, (*color, 1) if active else TEXT, bold=True))
        col.add_widget(make_label(desc, 13, MUTED))
        self.add_widget(col)
        if active:
            self.add_widget(make_label("Active", 15, (*color, 1), bold=True,
                                       halign="right", height=None))
            self.children[0].size_hint_x = None
            self.children[0].width = dp(64)


class StatCard(Card):
    def __init__(self, title, **kw):
        super().__init__(orientation="vertical", padding=(dp(14), dp(10)), **kw)
        self.title = make_label(title, 13, MUTED)
        self.value = make_label("--", 22, TEXT, bold=True)
        self.sub = make_label("", 12, MUTED)
        self.add_widget(self.title)
        self.add_widget(self.value)
        self.add_widget(self.sub)


class MicButton(ButtonBehavior, Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.active = True
        self.lbl = make_label("MIC", 16, TEXT, bold=True, halign="center", font=MONO)
        self.add_widget(self.lbl)
        self.bind(pos=self.draw, size=self.draw)

    def set_active(self, on):
        self.active = on
        self.lbl.text = "MIC" if on else "OFF"
        self.draw()

    def draw(self, *a):
        self.canvas.before.clear()
        r = min(self.width, self.height) / 2
        cx, cy = self.center
        with self.canvas.before:
            if self.active:
                Color(*CYAN, 0.18)
                Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
                Color(*CYAN, 1)
            else:
                Color(0.10, 0.14, 0.20, 1)
                Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
                Color(0.4, 0.45, 0.5, 1)
            Line(circle=(cx, cy, r - dp(2)), width=dp(1.6))
        self.lbl.size = (2 * r, 2 * r)
        self.lbl.pos = (cx - r, cy - r)


class CoreRing(Widget):
    """Animated HUD ring. level = mic loudness 0..1, battery = 0..100."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.t = 0
        self.level = 0.0
        self.shown_level = 0.0
        self.battery = 0
        self.listening = False
        self.accent = PINK
        Clock.schedule_interval(self.draw, 1 / 30)

    def draw(self, dt):
        speed = 2.2 if self.listening else 1.0
        self.t += dt * speed
        self.shown_level += (self.level - self.shown_level) * 0.25
        lvl = self.shown_level
        cx, cy = self.center
        R = min(self.width, self.height) / 2 * 0.92
        if R <= 0:
            return
        self.canvas.clear()
        with self.canvas:
            # voice glow (grows when you speak)
            for k in range(4):
                r = R * (0.55 + 0.05 * k) * (1 + 0.12 * lvl)
                Color(*CYAN, (0.05 + 0.10 * lvl) * (1 - k / 4))
                Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))

            # thin static rings
            for f, a in ((1.0, 0.22), (0.88, 0.16), (0.66, 0.14)):
                Color(0.35, 0.55, 0.75, a)
                Line(circle=(cx, cy, R * f), width=1)

            # battery ring (segments)
            segs = 48
            on = int(segs * self.battery / 100)
            seg_color = CYAN if self.battery > 20 else (1, 0.35, 0.35)
            for i in range(segs):
                a0 = i * 360 / segs + 1.5
                a1 = a0 + 360 / segs - 3
                if i < on:
                    Color(*seg_color, 0.95)
                else:
                    Color(0.25, 0.32, 0.42, 0.35)
                Line(circle=(cx, cy, R * 0.94, a0, a1), width=dp(1.6))

            # rotating silver arcs
            a = self.t * 35
            Color(0.78, 0.84, 0.93, 0.9)
            Line(circle=(cx, cy, R * 0.80, a, a + 115), width=dp(2.2))
            Line(circle=(cx, cy, R * 0.80, a + 180, a + 240), width=dp(2.2))

            # counter-rotating arc in the mood color
            b = -self.t * 55
            Color(*self.accent, 0.85)
            Line(circle=(cx, cy, R * 0.72, b, b + 50), width=dp(1.6))
            Color(*PURPLE, 0.6)
            Line(circle=(cx, cy, R * 0.72, b + 160, b + 190), width=dp(1.6))

            # radar sweep while listening
            if self.listening:
                sweep = self.t * 120
                for k in range(14):
                    ang = math.radians(sweep - k * 3)
                    Color(*CYAN, 0.30 * (1 - k / 14))
                    Line(points=[cx, cy,
                                 cx + R * 0.64 * math.sin(ang),
                                 cy + R * 0.64 * math.cos(ang)], width=dp(1))

            # crosshair marks
            Color(0.35, 0.55, 0.75, 0.6)
            s = dp(7)
            for i in range(8):
                ang = math.radians(i * 45)
                x = cx + R * 1.03 * math.sin(ang)
                y = cy + R * 1.03 * math.cos(ang)
                Line(points=[x - s, y, x + s, y], width=1)
                Line(points=[x, y - s, x, y + s], width=1)


# ---------------- voice listener ----------------
if ANDROID:
    class VoiceListener(PythonJavaClass):
        __javainterfaces__ = ["android/speech/RecognitionListener"]
        __javacontext__ = "app"

        def __init__(self, app):
            super().__init__()
            self.app = app

        @java_method("(Landroid/os/Bundle;)V")
        def onReadyForSpeech(self, params):
            Clock.schedule_once(lambda dt: self.app.set_status("LISTENING"))

        @java_method("()V")
        def onBeginningOfSpeech(self):
            pass

        @java_method("(F)V")
        def onRmsChanged(self, rms):
            self.app.ring.level = max(0.0, min(1.0, (rms + 2) / 12.0))

        @java_method("([B)V")
        def onBufferReceived(self, buf):
            pass

        @java_method("()V")
        def onEndOfSpeech(self):
            self.app.ring.level = 0.0
            Clock.schedule_once(lambda dt: self.app.set_status("PROCESSING"))

        @java_method("(I)V")
        def onError(self, error):
            self.app.ring.level = 0.0
            Clock.schedule_once(lambda dt: self.app.restart_listening(), 1)

        @java_method("(Landroid/os/Bundle;)V")
        def onResults(self, results):
            text = ""
            matches = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
            if matches is not None and matches.size() > 0:
                text = matches.get(0)
            Clock.schedule_once(lambda dt: self.app.on_heard(text))

        @java_method("(Landroid/os/Bundle;)V")
        def onPartialResults(self, results):
            pass

        @java_method("(ILandroid/os/Bundle;)V")
        def onEvent(self, event_type, params):
            pass


# ---------------- app ----------------
class AffiApp(App):
    def build(self):
        self.title = ASSISTANT_NAME
        self.recognizer = None
        self.listener = None
        self.listening_on = True
        self.battery_pct = 0
        self.mood = DEFAULT_MOOD
        self.tts = None
        self.sheet = None
        self.webview = None
        self.webview_open = False
        self.busy = False
        self.history = []
        self.store = JsonStore(os.path.join(self.user_data_dir, "affi.json"))

        root = BoxLayout(orientation="vertical",
                         padding=(dp(18), dp(14), dp(18), dp(10)), spacing=dp(10))

        # top bar
        top = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.key_btn = PillButton("Key", size_hint_x=None, width=dp(96))
        self.key_btn.bind(on_release=lambda *a: self.open_key_sheet())
        top.add_widget(self.key_btn)
        top.add_widget(make_label(ASSISTANT_NAME, 22, TEXT, bold=True, halign="center"))
        self.mood_btn = PillButton("Mood", size_hint_x=None, width=dp(96))
        self.mood_btn.bind(on_release=lambda *a: self.open_mood_sheet())
        top.add_widget(self.mood_btn)
        root.add_widget(top)

        # greeting + battery card
        head = BoxLayout(size_hint_y=None, height=dp(96), spacing=dp(10))
        greet = BoxLayout(orientation="vertical")
        self.greet_lbl = make_label("", 18, MUTED)
        greet.add_widget(self.greet_lbl)
        greet.add_widget(make_label(USER_NAME, 32, TEXT, bold=True))
        self.mic_state_lbl = make_label("Microphone starting...", 14, MUTED)
        greet.add_widget(self.mic_state_lbl)
        head.add_widget(greet)
        self.batt_card = StatCard("Battery", size_hint_x=None, width=dp(120))
        head.add_widget(self.batt_card)
        root.add_widget(head)

        # core ring with center text
        core = FloatLayout()
        self.ring = CoreRing(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        core.add_widget(self.ring)
        center = BoxLayout(orientation="vertical", size_hint=(0.62, 0.5),
                           pos_hint={"center_x": 0.5, "center_y": 0.5})
        center.add_widget(make_label("—  A I   A S S I S T A N T  —", 12, MUTED,
                                     halign="center", font=MONO))
        center.add_widget(make_label(gradient_text("AFFI"), 40, bold=True,
                                     halign="center", markup=True))
        self.clock_core = make_label("", 16, TEXT, halign="center", font=MONO)
        center.add_widget(self.clock_core)
        self.status_lbl = make_label("S T A R T I N G", 12, MUTED,
                                     halign="center", font=MONO)
        center.add_widget(self.status_lbl)
        core.add_widget(center)
        root.add_widget(core)

        # last heard
        self.heard_lbl = make_label("> say: open youtube", 13, MUTED,
                                    halign="center", font=MONO, height=24)
        root.add_widget(self.heard_lbl)

        # type a message (works even without mic)
        typebar = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.input = TextInput(hint_text="Type: website banao / code likho / koi baat",
                               multiline=False, font_size=sp(14),
                               background_color=
