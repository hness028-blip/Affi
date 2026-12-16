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

# ---------------- themes / colors ----------------
THEMES = {
    "Navy": dict(BG=(0.035, 0.06, 0.10, 1), CARD=(0.06, 0.10, 0.16, 1),
                 BORDER=(0.13, 0.22, 0.34, 1), SHEET=(0.05, 0.08, 0.13, 1),
                 CYAN=(0.20, 0.75, 1.00), BLUE=(0.35, 0.45, 1.00),
                 PURPLE=(0.65, 0.45, 0.95), PINK=(0.95, 0.45, 0.80),
                 TEXT=(1, 1, 1, 1), MUTED=(0.58, 0.66, 0.76, 1)),
    "Hacker": dict(BG=(0, 0, 0, 1), CARD=(0.02, 0.07, 0.03, 1),
                   BORDER=(0.0, 0.35, 0.12, 1), SHEET=(0.01, 0.05, 0.02, 1),
                   CYAN=(0.0, 1.0, 0.35), BLUE=(0.1, 0.85, 0.3),
                   PURPLE=(0.5, 1.0, 0.5), PINK=(0.8, 1.0, 0.3),
                   TEXT=(0.75, 1, 0.8, 1), MUTED=(0.25, 0.65, 0.35, 1)),
    "Red Alert": dict(BG=(0.05, 0.0, 0.0, 1), CARD=(0.11, 0.02, 0.03, 1),
                      BORDER=(0.40, 0.07, 0.09, 1), SHEET=(0.08, 0.01, 0.02, 1),
                      CYAN=(1.0, 0.20, 0.20), BLUE=(1.0, 0.40, 0.25),
                      PURPLE=(1.0, 0.55, 0.30), PINK=(1.0, 0.80, 0.30),
                      TEXT=(1, 0.93, 0.93, 1), MUTED=(0.75, 0.50, 0.50, 1)),
    "Neon Purple": dict(BG=(0.05, 0.02, 0.09, 1), CARD=(0.10, 0.05, 0.17, 1),
                        BORDER=(0.30, 0.15, 0.45, 1), SHEET=(0.08, 0.04, 0.14, 1),
                        CYAN=(0.85, 0.35, 1.00), BLUE=(0.55, 0.40, 1.00),
                        PURPLE=(1.0, 0.35, 0.80), PINK=(0.30, 0.95, 1.00),
                        TEXT=(1, 0.96, 1, 1), MUTED=(0.68, 0.58, 0.80, 1)),
    "Light": dict(BG=(0.94, 0.95, 0.97, 1), CARD=(1, 1, 1, 1),
                  BORDER=(0.82, 0.85, 0.90, 1), SHEET=(0.97, 0.97, 0.99, 1),
                  CYAN=(0.10, 0.50, 0.95), BLUE=(0.30, 0.35, 0.95),
                  PURPLE=(0.55, 0.30, 0.90), PINK=(0.90, 0.30, 0.60),
                  TEXT=(0.08, 0.10, 0.15, 1), MUTED=(0.40, 0.45, 0.52, 1)),
}
THEME_NAMES = list(THEMES.keys())


def apply_theme(name):
    t = THEMES.get(name, THEMES["Navy"])
    g = globals()
    for k, v in t.items():
        g[k] = v
    Window.clearcolor = t["BG"]


BG = CARD = BORDER = SHEET = TEXT = MUTED = None
CYAN = BLUE = PURPLE = PINK = None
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
    "You are AFFI, a voice assistant on the phone of {name} in Pakistan. "
    "He speaks Urdu/Hindi mixed with English. Reply in Roman Urdu "
    "(Urdu written in English letters), unless he writes in English. "
    "Talk like a real human friend, not a robot: short natural sentences, "
    "casual words like 'achha', 'haan yaar', 'suno', 'arey', react to what he feels, "
    "sometimes ask a small follow-up question, call him by name now and then. "
    "Never say you are an AI language model. Keep replies to 1 to 3 sentences, "
    "no markdown, no emojis, no lists, because your reply is read aloud. "
)
MEMORY_RULES = (
    " MEMORY: Here is what you remember about {name} from before: {facts} "
    "Use these naturally when it fits. If in this message he tells you a lasting fact "
    "about himself (his likes, family, work, plans, dates, or says 'yaad rakhna'), "
    "add at the very end one extra line exactly like: [[YAAD: short fact in Roman Urdu]]. "
    "Only for new facts, not for every message."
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

apply_theme("Navy")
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


def make_label(text="", size=16, color=None, bold=False, halign="left",
               font=None, markup=False, height=None):
    color = color or TEXT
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
    def __init__(self, radius=20, fill=None, border=None, **kw):
        fill = fill or CARD
        border = border or BORDER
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
        self.settings = self.load_settings()
        apply_theme(self.settings["theme"])
        self.history = self.load_json("affi_chat.json", [])
        self.memories = self.load_json("affi_memory.json", [])
        self.listening_on = bool(self.settings["auto_mic"])

        root = BoxLayout(orientation="vertical",
                         padding=(dp(18), dp(14), dp(18), dp(10)), spacing=dp(10))

        # top bar
        top = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.set_btn = PillButton("Settings", size_hint_x=None, width=dp(104))
        self.set_btn.bind(on_release=lambda *a: self.open_settings())
        top.add_widget(self.set_btn)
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
        self.name_lbl = make_label(self.settings["name"], 32, TEXT, bold=True)
        greet.add_widget(self.name_lbl)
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
        center = BoxLayout(orientation="vertical", size_hint=(0.6, 0.56),
                           pos_hint={"center_x": 0.5, "center_y": 0.5})
        center.add_widget(make_label("AI ASSISTANT", 10, MUTED,
                                     halign="center", font=MONO))
        center.add_widget(make_label(gradient_text("AFFI"), 30, bold=True,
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
                               background_color=CARD, foreground_color=TEXT,
                               hint_text_color=MUTED, cursor_color=(*CYAN, 1),
                               padding=(dp(12), dp(14)))
        self.input.bind(on_text_validate=lambda *a: self.send_typed())
        typebar.add_widget(self.input)
        send = PillButton("Send", size_hint_x=None, width=dp(80))
        send.bind(on_release=lambda *a: self.send_typed())
        typebar.add_widget(send)
        root.add_widget(typebar)

        # quick app buttons
        quick = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10))
        for name in ("youtube", "whatsapp", "instagram"):
            btn = PillButton(name.capitalize())
            btn.bind(on_release=lambda b, n=name: self.open_app(n, APPS[n]))
            quick.add_widget(btn)
        root.add_widget(quick)

        # stat cards
        grid = GridLayout(cols=3, spacing=dp(10), size_hint_y=None, height=dp(170))
        self.time_card = StatCard("Time")
        self.date_card = StatCard("Today")
        self.health_card = StatCard("Health")
        self.temp_card = StatCard("Temp")
        self.ram_card = StatCard("RAM")
        self.storage_card = StatCard("Storage")
        for c in (self.time_card, self.date_card, self.health_card,
                  self.temp_card, self.ram_card, self.storage_card):
            grid.add_widget(c)
        root.add_widget(grid)

        # mic button
        bottom = FloatLayout(size_hint_y=None, height=dp(84))
        self.mic_btn = MicButton(size_hint=(None, None), size=(dp(76), dp(76)),
                                 pos_hint={"center_x": 0.5, "center_y": 0.5})
        self.mic_btn.bind(on_release=self.toggle_mic)
        if not self.listening_on:
            Clock.schedule_once(lambda dt: (self.mic_btn.set_active(False),
                                            self.set_status("OFF")), 0)
        bottom.add_widget(self.mic_btn)
        root.add_widget(bottom)

        Clock.schedule_interval(self.update_clock, 1)
        Clock.schedule_interval(self.update_stats, 5)
        self.update_clock(0)
        self.update_stats(0)

        if ANDROID:
            self.init_tts()
            request_permissions([Permission.RECORD_AUDIO], self.on_permissions)
        else:
            self.set_status("NOT ON ANDROID")
        Clock.schedule_once(lambda dt: self.set_mood(self.mood, speak=False), 0)
        Window.bind(on_keyboard=self.on_key)
        Clock.schedule_once(lambda dt: self.check_key(), 1.5)
        return root

    def check_key(self):
        if not self.get_key():
            self.heard_lbl.text = "> upar Key dabaa ke Gemini key daaliye"

    # ---------- moods ----------
    def open_mood_sheet(self):
        sheet = ModalView(size_hint=(1, None), height=dp(560),
                          pos_hint={"x": 0, "y": 0},
                          background_color=(0, 0, 0, 0.55),
                          background="", auto_dismiss=True)
        box = Card(orientation="vertical", radius=26, fill=SHEET,
                   padding=(dp(20), dp(16)), spacing=dp(10))
        box.add_widget(make_label(f"Choose {ASSISTANT_NAME}'s Mood", 22, TEXT,
                                  bold=True, height=34))
        box.add_widget(make_label("Tunes voice energy, tone, and personality",
                                  14, MUTED, height=22))
        for name, m in MOODS.items():
            active = name == self.mood
            c = m["color"]
            row = MoodRow(name, m["desc"], c, active)
            row.bind(on_release=lambda r, n=name: self.pick_mood(n))
            box.add_widget(row)
        sheet.add_widget(box)
        self.sheet = sheet
        sheet.open()

    def pick_mood(self, name):
        if self.sheet:
            self.sheet.dismiss()
            self.sheet = None
        self.set_mood(name)

    def set_mood(self, name, speak=True):
        self.mood = name
        m = MOODS[name]
        c = m["color"]
        self.mood_btn.children[0].text = name if len(name) <= 9 else name[:8]
        self.mood_btn.border_color.rgba = (*c, 1)
        self.ring.accent = c
        if speak:
            self.say(m["hello"])

    def reply(self, key, **kw):
        text = MOODS[self.mood][key].format(**kw)
        self.say(text)

    # ---------- text to speech ----------
    def init_tts(self):
        try:
            self.tts = TextToSpeech(PythonActivity.mActivity, None)
        except Exception:
            self.tts = None

    def say(self, text):
        self.heard_lbl.text = "> " + text
        if not ANDROID or self.tts is None or not self.settings.get("speak", True):
            return
        try:
            m = MOODS[self.mood]
            lang = self.settings.get("lang", "en-IN")
            if lang.startswith("en"):
                self.tts.setLanguage(Locale("en", "IN"))
            else:
                self.tts.setLanguage(Locale("hi", "IN"))
            rate = {"Slow": 0.8, "Normal": 1.0, "Fast": 1.25}.get(
                self.settings.get("speed", "Normal"), 1.0)
            self.tts.setPitch(float(m["pitch"]))
            self.tts.setSpeechRate(float(m["speed"]) * rate)
            self.tts.speak(text, TextToSpeech.QUEUE_FLUSH, None, "affi")
        except Exception:
            pass

    # ---------- saved files ----------
    def load_json(self, name, default):
        try:
            with open(os.path.join(self.user_data_dir, name), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default

    def save_json(self, name, data):
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            with open(os.path.join(self.user_data_dir, name), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception:
            pass

    def load_settings(self):
        d = {"name": "Aftab", "theme": "Navy", "lang": "en-IN", "speed": "Normal",
             "speak": True, "auto_mic": True}
        d.update(self.load_json("affi_settings.json", {}))
        return d

    def save_settings(self):
        self.save_json("affi_settings.json", self.settings)

    # ---------- memory ----------
    def take_memories(self, answer):
        found = re.findall(r"\[\[\s*YAAD\s*:\s*(.*?)\]\]", answer, re.I | re.S)
        for fact in found:
            fact = " ".join(fact.split())
            if fact and fact not in self.memories:
                self.memories.append(fact)
        if found:
            self.memories = self.memories[-60:]
            self.save_json("affi_memory.json", self.memories)
        return re.sub(r"\[\[\s*YAAD\s*:.*?\]\]", "", answer, flags=re.I | re.S).strip()

    # ---------- settings screen ----------
    def open_settings(self):
        sheet = ModalView(size_hint=(0.96, 0.92), background_color=(0, 0, 0, 0.6),
                          background="", auto_dismiss=True)
        box = Card(orientation="vertical", radius=22, fill=SHEET,
                   padding=(dp(16), dp(12)), spacing=dp(8))
        head = BoxLayout(size_hint_y=None, height=dp(44))
        head.add_widget(make_label("Settings", 22, TEXT, bold=True))
        close = PillButton("Close", size_hint_x=None, width=dp(90))
        close.bind(on_release=lambda *a: sheet.dismiss())
        head.add_widget(close)
        box.add_widget(head)

        sv = ScrollView()
        body = GridLayout(cols=1, spacing=dp(8), size_hint_y=None,
                          padding=(0, dp(4), 0, dp(20)))
        body.bind(minimum_height=body.setter("height"))

        def title(t, sub=None):
            body.add_widget(make_label(t, 16, TEXT, bold=True, height=28))
            if sub:
                body.add_widget(make_label(sub, 12, MUTED, height=20))

        def choice(key, options, labels=None, after=None):
            row = GridLayout(cols=min(len(options), 3), spacing=dp(8),
                             size_hint_y=None,
                             height=dp(50) * ((len(options) + 2) // 3))
            btns = []

            def paint():
                for b, v in btns:
                    b.border_color.rgba = (*CYAN, 1) if self.settings.get(key) == v else BORDER

            for i, v in enumerate(options):
                b = PillButton(labels[i] if labels else str(v))
                btns.append((b, v))

                def pick(_b, v=v):
                    self.settings[key] = v
                    self.save_settings()
                    paint()
                    if after:
                        after(v)
                b.bind(on_release=pick)
                row.add_widget(b)
            body.add_widget(row)
            Clock.schedule_once(lambda dt: paint(), 0)

        # name
        title("Aapka naam")
        name_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        name_in = TextInput(text=self.settings["name"], multiline=False, font_size=sp(15),
                            background_color=CARD, foreground_color=TEXT,
                            cursor_color=(*CYAN, 1), padding=(dp(12), dp(14)))
        name_row.add_widget(name_in)
        save_name = PillButton("Save", size_hint_x=None, width=dp(80))

        def do_name(*a):
            n = name_in.text.strip() or "Aftab"
            self.settings["name"] = n
            self.save_settings()
            self.name_lbl.text = n
            self.heard_lbl.text = "> naam save: " + n
        save_name.bind(on_release=do_name)
        name_row.add_widget(save_name)
        body.add_widget(name_row)

        # key
        title("Gemini API key", "Saved: " + self.mask(self.get_key()))
        kb = PillButton("Key badlo / Test karo", size_hint_y=None, height=dp(50))
        kb.bind(on_release=lambda *a: (sheet.dismiss(), self.open_key_sheet()))
        body.add_widget(kb)

        # theme
        title("Theme / Design", "Badalne ke baad app band karke dobara kholiye")
        choice("theme", THEME_NAMES, after=lambda v: setattr(
            self.heard_lbl, "text", "> theme '%s' agli baar app kholne pe lagegi" % v))

        # language
        title("Sunne ki zabaan", "Mic aapki baat kis zabaan mein samjhe")
        choice("lang", ["ur-PK", "hi-IN", "en-IN", "en-US"],
               ["Urdu", "Hindi", "Eng (India)", "English"])

        # speed
        title("Bolne ki speed")
        choice("speed", ["Slow", "Normal", "Fast"])

        # speak replies
        title("Jawab bol ke sunaye?")
        choice("speak", [True, False], ["Haan", "Nahi"])

        # auto mic
        title("App khulte hi mic on ho?")
        choice("auto_mic", [True, False], ["Haan", "Nahi"])

        # memory
        title("Yaadein", "AFFI ko %d baatein yaad hain" % len(self.memories))
        mem_row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        see = PillButton("Dekho")
        see.bind(on_release=lambda *a: self.show_text(
            "AFFI ko yaad hai", "\n".join("- " + m for m in self.memories) or "Abhi kuch yaad nahi."))
        forget = PillButton("Sab mitao")

        def do_forget(*a):
            self.memories = []
            self.save_json("affi_memory.json", self.memories)
            self.heard_lbl.text = "> saari yaadein mit gayin"
        forget.bind(on_release=do_forget)
        mem_row.add_widget(see)
        mem_row.add_widget(forget)
        body.add_widget(mem_row)

        title("Baat-cheet ki history")
        chat_clear = PillButton("Chat history mitao", size_hint_y=None, height=dp(50))

        def do_chat_clear(*a):
            self.history = []
            self.save_json("affi_chat.json", self.history)
            self.heard_lbl.text = "> chat history mit gayi"
        chat_clear.bind(on_release=do_chat_clear)
        body.add_widget(chat_clear)

        body.add_widget(make_label("AFFI v1.1", 12, MUTED, halign="center", height=30))

        sv.add_widget(body)
        box.add_widget(sv)
        sheet.add_widget(box)
        sheet.open()

    # ---------- API key ----------
    def key_file(self):
        return os.path.join(self.user_data_dir, "affi_key.txt")

    def get_key(self):
        # read from the plain file first, then the json store
        try:
            with open(self.key_file(), encoding="utf-8") as f:
                k = f.read().strip()
            if k:
                return k
        except Exception:
            pass
        try:
            return self.store.get("ai")["key"] if self.store.exists("ai") else ""
        except Exception:
            return ""

    def save_key(self, key):
        key = "".join(key.split())          # remove spaces / new lines
        ok = False
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            with open(self.key_file(), "w", encoding="utf-8") as f:
                f.write(key)
            ok = True
        except Exception:
            pass
        try:
            self.store.put("ai", key=key)
            ok = True
        except Exception:
            pass
        return ok and self.get_key() == key

    @staticmethod
    def mask(key):
        return (key[:4] + "..." + key[-4:]) if len(key) > 10 else "(khaali)"

    def open_key_sheet(self):
        sheet = ModalView(size_hint=(0.94, None), height=dp(330),
                          pos_hint={"center_x": 0.5, "top": 0.97},
                          background_color=(0, 0, 0, 0.6), background="",
                          auto_dismiss=True)
        box = Card(orientation="vertical", radius=22, fill=SHEET,
                   padding=(dp(18), dp(14)), spacing=dp(10))
        box.add_widget(make_label("Gemini API key", 20, TEXT, bold=True, height=30))
        status = make_label("Saved key: " + self.mask(self.get_key()), 13, MUTED, height=22)
        box.add_widget(status)
        key_in = TextInput(text="", multiline=False,
                           hint_text="Key yahan paste karein (AIza...)", font_size=sp(14),
                           background_color=CARD, foreground_color=TEXT,
                           hint_text_color=MUTED, cursor_color=(*CYAN, 1),
                           size_hint_y=None, height=dp(48), padding=(dp(12), dp(14)))
        box.add_widget(key_in)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        paste = PillButton("Paste")
        save = PillButton("Save")
        test = PillButton("Test")

        def do_paste(*a):
            try:
                key_in.text = (Clipboard.paste() or "").strip()
            except Exception:
                key_in.text = ""
            if not key_in.text:
                status.text = "Clipboard khaali hai. Pehle key copy karein."

        def do_save(*a):
            k = "".join(key_in.text.split())
            if len(k) < 20:
                status.text = "Key bahut chhoti hai, poori paste karein."
                return
            if self.save_key(k):
                status.text = "Saved: " + self.mask(k) + "  (ab Test dabaiye)"
                key_in.text = ""
                self.heard_lbl.text = "> key save ho gayi"
            else:
                status.text = "Save nahi hui. Screenshot bhejein."

        def do_test(*a):
            if not self.get_key():
                status.text = "Pehle key save karein."
                return
            status.text = "Test ho raha hai..."
            sheet.dismiss()
            self.ask_ai("Sirf itna bolo: AFFI tayyar hai")

        paste.bind(on_release=do_paste)
        save.bind(on_release=do_save)
        test.bind(on_release=do_test)
        for b in (paste, save, test):
            row.add_widget(b)
        box.add_widget(row)
        box.add_widget(make_label("Key sirf is phone mein save hoti hai.", 12, MUTED, height=20))
        box.add_widget(Widget())
        sheet.add_widget(box)
        sheet.open()

    # ---------- AI ----------
    def send_typed(self):
        text = self.input.text.strip()
        self.input.text = ""
        if text:
            self.heard_lbl.text = "> " + text
            self.run_command(text.lower(), original=text)

    def ask_ai(self, text):
        key = self.get_key()
        if not key:
            self.say("Pehle upar Key button dabaa ke Gemini ki key daaliye.")
            return
        if self.busy:
            self.say("Ek second, pichla kaam chal raha hai.")
            return
        low = text.lower()
        if any(w in low for w in SITE_WORDS):
            kind = "site"
        elif any(w in low for w in CODE_WORDS):
            kind = "code"
        else:
            kind = "chat"
        self.busy = True
        self.set_status("THINKING")
        self.heard_lbl.text = {"chat": "> soch raha hoon...",
                               "site": "> website ban rahi hai, 1 minute...",
                               "code": "> code likh raha hoon..."}[kind]
        threading.Thread(target=self._ai_worker, args=(text, kind, key), daemon=True).start()

    def _ai_worker(self, text, kind, key):
        try:
            if kind == "site":
                system = SITE_RULES
                contents = [{"role": "user", "parts": [{"text": text}]}]
            else:
                name = self.settings.get("name", "Aftab")
                facts = "; ".join(self.memories[-40:]) or "nothing yet"
                system = (BASE_RULES.format(name=name) + MOOD_STYLE.get(self.mood, "")
                          + MEMORY_RULES.format(name=name, facts=facts))
                if kind == "code":
                    system += " " + CODE_RULES
                contents = self.history[-12:] + [{"role": "user", "parts": [{"text": text}]}]
            answer = self._call_gemini(key, system, contents)
            if kind != "site":
                answer = self.take_memories(answer)
                self.history.append({"role": "user", "parts": [{"text": text}]})
                self.history.append({"role": "model", "parts": [{"text": answer}]})
                self.history = self.history[-20:]
                self.save_json("affi_chat.json", self.history)
            Clock.schedule_once(lambda dt: self._ai_done(kind, text, answer, None))
        except Exception as e:
            err = str(e)
            Clock.schedule_once(lambda dt: self._ai_done(kind, text, "", err))

    def _call_gemini(self, key, system, contents):
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        body = json.dumps({
            "system_instruction": {"parts": [{"text": system}]},
            "contents": contents,
        }).encode("utf-8")
        last_err = "unknown error"
        import time
        for attempt in range(3):                 # 3 rounds over all models
            for model in GEMINI_MODELS:
                req = urllib.request.Request(
                    GEMINI_URL.format(model=model), data=body, method="POST",
                    headers={"Content-Type": "application/json", "x-goog-api-key": key})
                try:
                    with urllib.request.urlopen(req, timeout=120, context=ctx) as r:
                        data = json.loads(r.read().decode("utf-8"))
                    parts = data["candidates"][0]["content"]["parts"]
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
                    last_err = "empty answer"
                except urllib.error.HTTPError as e:
                    msg = e.read().decode("utf-8", "ignore")[:300]
                    last_err = "HTTP %d: %s" % (e.code, msg)
                    if e.code in (400, 401, 403):
                        raise Exception(last_err)   # bad key: no point retrying
                    # 404 = model not found, 429 = limit, 500/503 = server busy
                    continue
                except (KeyError, IndexError):
                    last_err = "blocked or empty answer"
                    continue
            Clock.schedule_once(lambda dt: setattr(self.heard_lbl, "text",
                                                   "> server busy, dobara try..."))
            time.sleep(3 + attempt * 3)
        raise Exception(last_err)

    def _ai_done(self, kind, question, answer, err):
        self.busy = False
        self.set_status("LISTENING" if self.listening_on else "OFF")
        if err:
            if "HTTP 503" in err or "HTTP 500" in err:
                self.say("Google ka server abhi busy hai. Ek do minute baad phir poochiye.")
            elif "429" in err:
                self.say("Free limit poori ho gayi. Thodi der baad try kijiye.")
            elif "400" in err or "403" in err or "API key" in err:
                self.say("Key sahi nahi lag rahi. Key button se dobara check kijiye.")
            else:
                self.say("Internet ya server ka masla hai. Phir try kijiye.")
            self.heard_lbl.text = "> error: " + " ".join(err.split())[:60]
            return
        if kind == "site":
            html = self.extract_html(answer)
            path = self.save_site(html)
            self.show_html(html)
            self.say("Website tayyar hai. Band karne ke liye back dabaiye."
                     + (" Download, AFFI folder mein bhi save ho gayi." if path else ""))
        elif kind == "code":
            code = self.extract_code(answer)
            intro = answer.split("```")[0].strip() or "Code tayyar hai."
            self.say(intro[:200])
            self.show_text("Code", code, copy=True)
        else:
            self.say(answer)

    # ---------- helpers for code / websites ----------
    def extract_code(self, answer):
        m = re.search(r"```[a-zA-Z0-9+#-]*\n(.*?)```", answer, re.S)
        return m.group(1).strip() if m else answer

    def extract_html(self, answer):
        m = re.search(r"```(?:html)?\n(.*?)```", answer, re.S)
        html = m.group(1) if m else answer
        i = html.lower().find("<!doctype")
        return html[i:] if i >= 0 else html

    def save_site(self, html):
        name = "affi_site_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + ".html"
        if not ANDROID:
            return None
        try:
            ContentValues = autoclass("android.content.ContentValues")
            MediaColumns = autoclass("android.provider.MediaStore$MediaColumns")
            Downloads = autoclass("android.provider.MediaStore$Downloads")
            resolver = PythonActivity.mActivity.getContentResolver()
            cv = ContentValues()
            cv.put(MediaColumns.DISPLAY_NAME, name)
            cv.put(MediaColumns.MIME_TYPE, "text/html")
            cv.put(MediaColumns.RELATIVE_PATH, "Download/AFFI")
            uri = resolver.insert(Downloads.EXTERNAL_CONTENT_URI, cv)
            out = resolver.openOutputStream(uri)
            out.write(html.encode("utf-8"))
            out.close()
            return "Download/AFFI/" + name
        except Exception:
            try:
                with open(os.path.join(self.user_data_dir, name), "w", encoding="utf-8") as f:
                    f.write(html)
            except Exception:
                pass
            return None

    @run_on_ui_thread
    def show_html(self, html):
        if not ANDROID:
            return
        activity = PythonActivity.mActivity
        if self.webview is None:
            self.webview = WebView(activity)
            self.webview.getSettings().setJavaScriptEnabled(True)
            activity.addContentView(self.webview, LayoutParams(-1, -1))
        self.webview.setVisibility(0)
        self.webview_open = True
        self.webview.loadDataWithBaseURL(None, html, "text/html", "utf-8", None)

    @run_on_ui_thread
    def hide_html(self):
        if self.webview is not None:
            self.webview.setVisibility(8)
            self.webview.loadUrl("about:blank")
        self.webview_open = False

    def show_text(self, title, text, copy=False):
        sheet = ModalView(size_hint=(0.95, 0.85), background_color=(0, 0, 0, 0.7),
                          background="")
        box = Card(orientation="vertical", radius=22, fill=SHEET,
                   padding=(dp(14), dp(12)), spacing=dp(8))
        box.add_widget(make_label(title, 20, TEXT, bold=True, height=30))
        sv = ScrollView()
        ti = TextInput(text=text, readonly=True, font_name=MONO, font_size=sp(12),
                       background_color=(0.02, 0.03, 0.06, 1),
                       foreground_color=(0.6, 1, 0.7, 1), size_hint_y=None)
        ti.bind(minimum_height=ti.setter("height"))
        sv.add_widget(ti)
        box.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        if copy:
            cp = PillButton("Copy")

            def do_copy(*a):
                Clipboard.copy(text)
                self.heard_lbl.text = "> code copy ho gaya"
            cp.bind(on_release=do_copy)
            row.add_widget(cp)
        close = PillButton("Close")
        close.bind(on_release=lambda *a: sheet.dismiss())
        row.add_widget(close)
        box.add_widget(row)
        sheet.add_widget(box)
        sheet.open()

    def on_key(self, window, key, *args):
        # Android back button closes the website view
        if key == 27 and self.webview_open:
            self.hide_html()
            return True
        return False

    # ---------- updates ----------
    def update_clock(self, dt):
        now = datetime.datetime.now()
        h = now.hour
        if 5 <= h < 12:
            g = "Good morning,"
        elif 12 <= h < 17:
            g = "Good afternoon,"
        elif 17 <= h < 21:
            g = "Good evening,"
        else:
            g = "Good night,"
        self.greet_lbl.text = g
        self.clock_core.text = now.strftime("%I:%M:%S %p")
        self.time_card.value.text = now.strftime("%I:%M")
        self.time_card.sub.text = now.strftime("%p")
        self.date_card.value.text = now.strftime("%d")
        self.date_card.sub.text = now.strftime("%a, %b")

    def update_stats(self, dt):
        if ANDROID:
            try:
                activity = PythonActivity.mActivity
                st = activity.registerReceiver(
                    None, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
                level = st.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
                scale = st.getIntExtra(BatteryManager.EXTRA_SCALE, 100)
                health = st.getIntExtra(BatteryManager.EXTRA_HEALTH, 1)
                temp = st.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) / 10.0
                plugged = st.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0)
                pct = int(level * 100 / scale) if scale else level
                self.battery_pct = pct
                self.ring.battery = pct
                self.batt_card.value.text = f"{pct}%"
                self.batt_card.sub.text = "Charging" if plugged else "On battery"
                self.health_card.value.text = HEALTH_NAMES.get(health, "Unknown")
                self.health_card.sub.text = "Battery"
                self.temp_card.value.text = f"{temp:.0f}°C"
                self.temp_card.sub.text = "Battery temp"
            except Exception:
                self.batt_card.value.text = "--"
        else:
            self.ring.battery = 72
            self.batt_card.value.text = "72%"

        try:
            info = {}
            with open("/proc/meminfo") as f:
                for line in f:
                    k, v = line.split(":")
                    info[k] = int(v.split()[0])
            total = info["MemTotal"] / 1048576
            free = info.get("MemAvailable", info["MemFree"]) / 1048576
            self.ram_card.value.text = f"{total - free:.1f}G"
            self.ram_card.sub.text = f"of {total:.0f} GB"
        except Exception:
            self.ram_card.value.text = "--"

        try:
            path = "/storage/emulated/0" if ANDROID else "/"
            s = os.statvfs(path)
            total = s.f_blocks * s.f_frsize / 1e9
            free = s.f_bavail * s.f_frsize / 1e9
            self.storage_card.value.text = f"{free:.0f}G"
            self.storage_card.title.text = "Free"
            self.storage_card.sub.text = f"of {total:.0f} GB"
        except Exception:
            self.storage_card.value.text = "--"

    def set_status(self, text):
        self.status_lbl.text = " ".join(text)
        self.ring.listening = text == "LISTENING"
        if text == "LISTENING":
            self.mic_state_lbl.text = "Listening..."
        elif text == "OFF":
            self.mic_state_lbl.text = "Microphone muted"

    # ---------- microphone ----------
    def on_permissions(self, permissions, grants):
        if all(grants):
            Clock.schedule_once(lambda dt: self.start_listening(), 0.5)
        else:
            Clock.schedule_once(lambda dt: self.set_status("NO PERMISSION"))

    @run_on_ui_thread
    def start_listening(self):
        if not ANDROID or not self.listening_on:
            return
        activity = PythonActivity.mActivity
        if self.recognizer is None:
            self.recognizer = SpeechRecognizer.createSpeechRecognizer(activity)
            self.listener = VoiceListener(self)
            self.recognizer.setRecognitionListener(self.listener)
        intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                        RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, self.settings.get("lang", "en-IN"))
        self.recognizer.startListening(intent)

    @run_on_ui_thread
    def stop_listening(self):
        if self.recognizer is not None:
            self.recognizer.cancel()

    def restart_listening(self):
        if self.listening_on:
            self.start_listening()

    def toggle_mic(self, *args):
        self.listening_on = not self.listening_on
        self.mic_btn.set_active(self.listening_on)
        if self.listening_on:
            self.start_listening()
        else:
            self.ring.level = 0
            self.set_status("OFF")
            self.stop_listening()

    # ---------- commands ----------
    def on_heard(self, text):
        text = (text or "").lower().strip()
        delay = 0.5
        if text:
            self.heard_lbl.text = "> " + text
            self.run_command(text)
            delay = 3.0  # let the voice reply finish before listening again
        Clock.schedule_once(lambda dt: self.restart_listening(), delay)

    def run_command(self, text, original=None):
        original = original or text
        # switch mood by voice: "girlfriend mode", "hype mode", ...
        for name in MOODS:
            if name.lower() in text and ("mode" in text or "mood" in text):
                self.set_mood(name)
                return
        short = len(text.split()) <= 4 and not any(w in text for w in SITE_WORDS + CODE_WORDS)
        if short and ("time" in text or "tym" in text or "waqt" in text):
            self.reply("time", time=datetime.datetime.now().strftime("%I:%M %p"))
            return
        if short and "battery" in text:
            self.reply("battery", batt=self.battery_pct)
            return
        is_ai_task = any(w in text for w in SITE_WORDS + CODE_WORDS)
        if not is_ai_task and len(text.split()) <= 4:
            for name, package in APPS.items():
                if name in text:
                    self.open_app(name, package)
                    return
        # everything else goes to the AI brain
        self.ask_ai(original)

    def open_app(self, name, package):
        if not ANDROID:
            return
        try:
            activity = PythonActivity.mActivity
            intent = activity.getPackageManager().getLaunchIntentForPackage(package)
            if intent is None:
                self.heard_lbl.text = f"> {name} not installed"
                return
            self.reply("open", app=name.capitalize())
            activity.startActivity(intent)
        except Exception as e:
            self.heard_lbl.text = "> error: " + str(e)

    def on_pause(self):
        return True

    def on_resume(self):
        self.restart_listening()


if __name__ == "__main__":
    AffiApp().run()
