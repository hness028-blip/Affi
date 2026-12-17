# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: SHE REMEMBERS THE CONVERSATION
#   Every thing he says and every thing AFFI answers (also quick jobs like
#   "YouTube kholo", tools, timers) is written to a log on the phone
#   (affi_log.json, last 300 lines). The last 40 lines go to Gemini with every
#   question, so she knows what was being talked about before - even after the
#   app was closed or the phone restarted.
#   "pichli baat" / "kya baat ho rahi thi" -> she tells what you talked about.
#   "baat bhool jao" -> clears this log (saved facts from "yaad rakho" stay).
from affi_base import *  # noqa
from affi_widgets import *  # noqa
import datetime
import json
import os
import time

LOG_FILE = "affi_log.json"
LOG_KEEP = 300
LOG_SEND = 40


def _app():
    try:
        return App.get_running_app()
    except Exception:
        return None


def recent_talk():
    a = _app()
    log = getattr(a, "_p28_log", None) or []
    if not log:
        return ""
    lines = []
    for e in log[-LOG_SEND:]:
        t = datetime.datetime.fromtimestamp(e.get("t", 0)).strftime("%d %b %H:%M")
        who = "He" if e.get("w") == "u" else "AFFI"
        lines.append("[%s] %s: %s" % (t, who, e.get("x", "")[:200]))
    return (" RECENT CONVERSATION (oldest first, use it to understand what he means "
            "and to continue the same topic): " + " | ".join(lines))


class _LiveRules(str):
    """ACTION_RULES that also carry the recent conversation every time."""
    def format(self, *a, **kw):
        return str.format(self, *a, **kw) + recent_talk()


def _wrap_rules():
    # done at app start, after every part has added its own rules
    try:
        import affi_part2 as _p2
        if not isinstance(_p2.ACTION_RULES, _LiveRules):
            _p2.ACTION_RULES = _LiveRules(_p2.ACTION_RULES)
    except Exception:
        pass


class AppPart28:

    def on_start(self):
        self._p28_log = self.load_json(LOG_FILE, [])
        _wrap_rules()
        try:
            return super().on_start()
        except Exception:
            pass

    def _p28_add(self, who, text):
        text = " ".join(str(text or "").split())
        if not text:
            return
        log = getattr(self, "_p28_log", None)
        if log is None:
            log = self._p28_log = self.load_json(LOG_FILE, [])
        if log and log[-1].get("w") == who and log[-1].get("x") == text:
            return
        log.append({"t": int(time.time()), "w": who, "x": text[:400]})
        if len(log) > LOG_KEEP:
            del log[:-LOG_KEEP]
        self.save_json(LOG_FILE, log)

    def on_heard(self, text):
        r = super().on_heard(text)
        try:
            if self._is_awake():
                self._p28_add("u", text)
        except Exception:
            self._p28_add("u", text)
        return r

    def say(self, text):
        self._p28_add("a", text)
        return super().say(text)

    def run_command(self, text, original=None):
        raw = (original or text or "")
        t = " ".join(raw.lower().strip(" .!?").split())
        if t in ("baat bhool jao", "baatein bhool jao", "log saaf karo", "clear chat"):
            self._p28_log = []
            self.save_json(LOG_FILE, [])
            self.say("Theek hai, pichli baatein bhool gayi. Yaad rakhi hui cheezein abhi bhi yaad hain.")
            return None
        if t in ("pichli baat", "kya baat ho rahi thi", "pehle kya baat ho rahi thi",
                 "hum kya baat kar rahe the", "پچھلی بات"):
            log = [e for e in getattr(self, "_p28_log", []) if e.get("w") == "u"][-5:]
            if not log:
                self.say("Abhi tak koi pichli baat yaad nahi.")
            else:
                self.say("Aap ne aakhri baar ye baatein ki thin: " +
                         ", ".join(e["x"][:60] for e in log))
            return None
        return super().run_command(text, original)
