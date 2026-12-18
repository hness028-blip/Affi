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
