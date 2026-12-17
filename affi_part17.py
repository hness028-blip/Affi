# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: WAKE WORD - AFFI only answers when you call her.
#   Say "AFFI ..." first, e.g. "AFFI calculator kholo", "AFFI mausam batao".
#   After she answers, for 20 seconds you can talk without saying "AFFI".
#   Tapping the MIC button or the "Bolo" notification button also wakes her.
#   Other talk in the room (TV, a phone call, people) is ignored.
#   Type or say: "wake word band" (answer everything) / "wake word on"
from affi_base import *  # noqa
from affi_widgets import *  # noqa
import time

WAKE_WORDS = ("affi", "afi", "aafi", "affy", "afee", "aafee", "aphi", "afy",
              "آفی", "افی", "عفی", "عافی", "آفے", "ایفی", "اففی", "आफ़ी", "आफी", "अफ़ी")
AWAKE_SECONDS = 20


def strip_wake(text):
    """Returns (found, rest) - rest is the text after the wake word."""
    t = " " + (text or "").strip() + " "
    low = t.lower()
    best = None
    for w in WAKE_WORDS:
        for sep in (" ", ",", "،", "!", "?", "."):
            i = low.find(" " + w + sep)
            if i >= 0 and (best is None or i < best[0]):
                best = (i, len(w) + 2)
    if best is None:
        return False, text
    i, n = best
    rest = (t[:i] + " " + t[i + n:]).strip(" ,،!?.")
    return True, " ".join(rest.split())


class AppPart17:

    def _wake_on(self):
        return self.settings.get("wake_word", True)

    def _wake_up(self, seconds=AWAKE_SECONDS):
        self._awake_until = time.time() + seconds

    def on_heard(self, text):
        raw = (text or "").strip()
        if not raw or not self._wake_on():
            if raw:
                self._wake_up()
            return super().on_heard(text)
        found, rest = strip_wake(raw)
        awake = time.time() < getattr(self, "_awake_until", 0)
        if found and not rest:
            self._wake_up(10)
            self.heard_lbl.text = "> Ji, boliye..."
            self.say("Ji?")
            Clock.schedule_once(lambda dt: self.restart_listening(), 1.2)
            return
        if found or awake:
            self._wake_up()
            return super().on_heard(rest if found else raw)
        # not for AFFI: ignore quietly and keep listening
        try:
            self.mic_state_lbl.text = "Sun rahi hoon... ('AFFI' bol kar baat karein)"
        except Exception:
            pass
        Clock.schedule_once(lambda dt: self.restart_listening(), 0.3)

    def toggle_mic(self, *args):
        r = super().toggle_mic(*args)
        if getattr(self, "listening_on", False):
            self._wake_up()
        return r

    def _p15_mic_now(self):
        self._wake_up()
        try:
            return super()._p15_mic_now()
        except AttributeError:
            return None

    def run_command(self, text, original=None):
        t = (text or "").lower().strip()
        if t in ("wake word band", "wake word off", "affi word band", "sab suno"):
            self.settings["wake_word"] = False
            self.save_settings()
            self.say("Theek hai, ab main har baat ka jawab dungi.")
            return
        if t in ("wake word on", "wake word chalu", "affi word on"):
            self.settings["wake_word"] = True
            self.save_settings()
            self.say("Theek hai, ab sirf AFFI bolne par jawab dungi.")
            return
        return super().run_command(text, original)

    def send_typed(self):
        self._wake_up()          # typing is always for AFFI
        return super().send_typed()
