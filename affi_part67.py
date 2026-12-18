# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: DP (profile picture) MAKER + SEND
#   "dp banao <idea>", "profile picture banao shair wali", "avatar banao ..." (typed, voice, or Live call)
#   -> makes a square AI picture, saves it to Pictures/AFFI, and opens the Share sheet so he can send it
#      straight into any chat (WhatsApp, Instagram, Messages ...) or set it as a DP.
import json
import re
import ssl
import threading
import time
import urllib.parse
import urllib.request

from affi_base import *  # noqa
from affi_widgets import *  # noqa
from kivy.clock import Clock

DP_RE = re.compile(r"\b(dp|display picture|profile pic|profile picture|profile photo|avatar|pfp)\b")
DP_DO = re.compile(r"\b(banao|bana do|bana dena|bana de|bnao|create|generate|design|chahiye|chahie|make)\b")

MAKE_DP = {
    "name": "make_dp",
    "description": ("YOU CAN make a profile picture (DP / avatar) and send it into a chat: this draws an AI picture, "
                    "saves it and opens his Share sheet so he can send it to any chat. Use when he asks for a DP, "
                    "profile picture or avatar. idea = the look/style/name, in English if possible."),
    "parameters": {"type": "OBJECT", "properties": {
        "idea": {"type": "STRING", "description": "what the DP should look like"}}, "required": ["idea"]},
}
try:
    import affi_part31 as _p31
    _fd = _p31.TOOLS[0]["functionDeclarations"]
    if not any(f.get("name") == "make_dp" for f in _fd):
        _fd.append(MAKE_DP)
except Exception:
    pass


def _dp_idea(text):
    low = str(text or "").lower()
    if not (DP_RE.search(low) and DP_DO.search(low)) or re.search(r"(website|code|pdf|check)", low):
        return None
    idea = re.sub(r"(?i)\b(affi|shutup|mujhe|mere liye|ek|ik|ki|ka|ke liye|please|plz|zara|kar do)\b", " ", str(text))
    idea = DP_RE.sub(" ", idea)
    idea = DP_DO.sub(" ", idea)
    return " ".join(idea.split()).strip(" ,.:;!?") or "cool stylish"


class AppPart67:

    def make_dp(self, idea):
        try:
            self.say("DP bana rahi hoon, 20-30 second lagenge.")
        except Exception:
            pass
        threading.Thread(target=self._p67_worker, args=(idea,), daemon=True).start()

    def _p67_worker(self, idea):
        try:
            prompt = ("profile picture, avatar, centered portrait, square, high quality, stylish, %s" % idea)
            url = ("https://image.pollinations.ai/prompt/%s?width=1024&height=1024&nologo=true"
                   % urllib.parse.quote(prompt))
            try:
                import certifi
                ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:
                ctx = ssl.create_default_context()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 AFFI"})
            with urllib.request.urlopen(req, timeout=90, context=ctx) as r:
                data = r.read()
            if len(data) < 2000:
                raise Exception("tasveer nahi aayi")
            uri = self._save_bytes_picture(data, "AFFI_dp")
            Clock.schedule_once(lambda dt: self._p67_share(uri), 0.3)
        except Exception as e:
            msg = "DP nahi bani: " + str(e)[:60]
            Clock.schedule_once(lambda dt: self.say(msg), 0)

    def _p67_share(self, uri):
        try:
            self.say("DP ban gayi. App chunein, wahan chat mein bhej dein.")
            from jnius import cast
            Intent = autoclass("android.content.Intent")
            it = Intent(Intent.ACTION_SEND)
            it.setType("image/jpeg")
            it.putExtra(Intent.EXTRA_STREAM, cast("android.os.Parcelable", uri))
            it.addFlags(1)
            ch = Intent.createChooser(it, "DP bhejein")
            ch.addFlags(0x10000000)
            autoclass("org.kivy.android.PythonActivity").mActivity.startActivity(ch)
        except Exception as e:
            try:
                self.say("DP gallery mein save hai (Pictures/AFFI). Share nahi khuli: %s" % str(e)[:50])
            except Exception:
                pass

    def _p31_tool(self, raw):
        try:
            c = json.loads(raw)
        except Exception:
            return super()._p31_tool(raw)
        if c.get("name") != "make_dp":
            return super()._p31_tool(raw)
        idea = str((c.get("args") or {}).get("idea", "")).strip() or "cool stylish"
        Clock.schedule_once(lambda dt: self.make_dp(idea))
        try:
            self._live().sendToolResult(str(c.get("id", "")), "make_dp",
                                        "DP ban rahi hai, phir share sheet khulegi jahan se chat mein bhej sakte hain")
        except Exception:
            pass
        return None

    def _p31_system(self):
        return super()._p31_system() + (" DP: you CAN make a profile picture and send it into a chat. When he asks for a "
                                        "DP/profile picture/avatar, call make_dp (never say you can't).")

    def ask_ai(self, text, force_kind=None, source="main"):
        idea = _dp_idea(text) if source == "main" and force_kind is None else None
        if idea:
            self.make_dp(idea)
            return None
        return super().ask_ai(text, force_kind, source)

    def run_command(self, text, original=None):
        idea = _dp_idea(text)
        if idea:
            self.make_dp(idea)
            return None
        return super().run_command(text, original)
