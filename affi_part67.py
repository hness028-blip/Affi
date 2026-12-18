# AFFI part 67 - "always on" ear:
#   * noise filter / noise gate OFF for everyone (old setting ignored)
#   * earbuds / hands-free mic is used when connected (phone mic otherwise)
#   * she greets by herself when the call starts (done inside AffiLive.java)
#   * she starts talking herself when it is quiet for a while ("chup band" / "chup raho")
#   * never sleeps in call mode, answers fast
from affi_base import *  # noqa
from kivy.clock import Clock


class AppPart67:

    def on_start(self):
        r = None
        try:
            r = super().on_start()
        except AttributeError:
            pass
        try:
            self.settings["noise_gate"] = False
            self.save_settings()
        except Exception:
            pass
        Clock.schedule_once(lambda dt: self._p67_perm(), 4)
        return r

    def _p67_perm(self):
        if not ANDROID:
            return
        try:
            from android.permissions import request_permissions, check_permission
            p = "android.permission.BLUETOOTH_CONNECT"
            if not check_permission(p):
                request_permissions([p])
        except Exception:
            pass

    # noise gate can never come back on
    def _p39_gate(self, on):
        try:
            return super()._p39_gate(False)
        except Exception:
            return None

    # the old Python greeting is replaced by the one in AffiLive (no double hello)
    def _p64_greet(self):
        return None

    def _p31_open(self):
        L = self._live()
        if L is not None:
            try:
                L.setGate(False)
                L.setChatty(bool(self.settings.get("chatty", True)))
            except Exception:
                pass
        return super()._p31_open()

    def _p31_poll(self):
        L = self._live()
        try:
            if L is not None and self.settings.get("call_mode", True):
                L.keepAwake()                       # call mode: 24 hours awake
        except Exception:
            pass
        r = super()._p31_poll()
        self._p67_direct_open()
        try:
            if L is not None:
                m = str(L.micName())
                name = {"earbuds": "Earbuds mic", "handsfree": "Hands-free mic"}.get(m, "Phone mic")
                if getattr(self, "_p67_mic", "") != name:
                    self._p67_mic = name
                    self.mic_state_lbl.text = "Live - %s - sun rahi hoon" % name
                t = self.heard_lbl.text or ""
                if t.startswith("Suna (Live)"):
                    self.heard_lbl.text = "Suna (%s)" % name + t[len("Suna (Live)"):]
        except Exception:
            pass
        return r

    # Live heard "X open karo / kholo": open it right here ourselves, don't wait for Gemini's tool
    def _p67_direct_open(self):
        try:
            import re as _re
            from affi_part26 import OPEN_WORDS, clean_app_name
            h = str(getattr(self, "_p31_heard", "") or "")
            if not h.strip():
                return
            # only the last sentence that has the open word in it
            parts = [x for x in _re.split(r"[.!?\u061f\u06d4]+", h.lower()) if x.strip()]
            seg = ""
            for x in reversed(parts):
                if any(w in x for w in OPEN_WORDS):
                    seg = x
                    break
            t = " " + " ".join(_re.sub(r"[,\u060c]", " ", seg).split()) + " "
            hit = None
            for w in OPEN_WORDS:
                i = t.rfind(" " + w + " ")
                if i >= 0:
                    hit = t[:i + len(w) + 2]
                    break
            if not hit:
                return
            # the last few words before "open/kholo" are the app name
            words = hit.split()
            name = clean_app_name(" ".join(words[-6:]))
            if not name:
                return
            # same request still growing in the same utterance: already done
            if name == getattr(self, "_p67_last", "") and h.startswith(getattr(self, "_p67_h0", "\x00")):
                return
            self._p67_last, self._p67_h0 = name, h
            if self.open_any_app(name):
                try:
                    self._live().nudge("(System: the app '%s' was opened for him just now. "
                                          "Just say in a few words that it is open.)" % name)
                except Exception:
                    pass
        except Exception as e:
            write_crash("p67 open: %s" % e)

    def run_command(self, text, original=None):
        t = " ".join((original or text or "").lower().strip(" .!?").split())
        if t in ("chup band", "khud bolo", "chatty on"):
            self.settings["chatty"] = True
            self.save_settings()
            try:
                self._live().setChatty(True)
            except Exception:
                pass
            self.say("Theek hai, chup hone par main khud baat karungi.")
            return None
        if t in ("chup raho", "khud mat bolo", "chatty off"):
            self.settings["chatty"] = False
            self.save_settings()
            try:
                self._live().setChatty(False)
            except Exception:
                pass
            self.say("Theek hai, sirf jab aap bolenge tab bolungi.")
            return None
        return super().run_command(text, original)
