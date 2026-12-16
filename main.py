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
import urllib.parse
import ast
import operator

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

ACTION_RULES = (
    " PHONE CONTROL: You can control {name}'s phone. When he asks you to do something "
    "on the phone, reply with a short natural confirmation AND add at the very end one "
    "line per action, exactly like: [[DO: {{\"a\": \"call\", \"to\": \"Ammi\"}}]] . "
    "Actions (JSON): "
    "open_app {{a,name}}; call {{a,to}} (to = contact name or number); "
    "sms {{a,to,text}}; whatsapp {{a,to,text}}; "
    "alarm {{a,hour,minute,label}} (24 hour clock); timer {{a,seconds,label}} "
    "(use timer for 'X minute baad yaad dilana'); torch {{a,on}} (true/false); "
    "volume {{a,level}} (up, down, mute, max, or 0-100); "
    "settings {{a,page}} (wifi, bluetooth, internet, display, sound, volume, battery, "
    "location, apps, airplane, data, storage, date, language, security, hotspot, "
    "notifications, main); read_sms {{a,count}}; search {{a,q}}; youtube {{a,q}}; "
    "maps {{a,q}}; home {{a}}; calc {{a,expr}}. "
    "If the message text for sms/whatsapp is missing, ask what to write instead of acting. "
    "Be honest: you cannot close other apps, cannot read WhatsApp/Instagram messages, "
    "cannot switch wifi/bluetooth on or off yourself (open their settings instead). "
    "Current date and time: {now}."
)


SETTINGS_PAGES = {
    "wifi": "android.settings.panel.action.WIFI",
    "internet": "android.settings.panel.action.INTERNET_CONNECTIVITY",
    "volume": "android.settings.panel.action.VOLUME",
    "bluetooth": "android.settings.BLUETOOTH_SETTINGS",
    "display": "android.settings.DISPLAY_SETTINGS",
    "sound": "android.settings.SOUND_SETTINGS",
    "battery": "android.intent.action.POWER_USAGE_SUMMARY",
    "location": "android.settings.LOCATION_SOURCE_SETTINGS",
    "apps": "android.settings.APPLICATION_SETTINGS",
    "airplane": "android.settings.AIRPLANE_MODE_SETTINGS",
    "data": "android.settings.DATA_ROAMING_SETTINGS",
    "storage": "android.settings.INTERNAL_STORAGE_SETTINGS",
    "date": "android.settings.DATE_SETTINGS",
    "language": "android.settings.LOCALE_SETTINGS",
    "security": "android.settings.SECURITY_SETTINGS",
    "hotspot": "android.settings.WIRELESS_SETTINGS",
    "notifications": "android.settings.NOTIFICATION_SETTINGS",
    "main": "android.settings.SETTINGS",
}
CODE_LANGS = ["Python", "HTML", "JavaScript", "Java", "Kotlin", "C++", "PHP", "SQL",
              "Website"]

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


# ---------------- voice lis
