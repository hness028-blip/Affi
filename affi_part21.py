# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: CLEANER SCREEN
#   - the Mute button at the top is removed (say/type "mute" / "unmute" still works
#     if you ever need it)
#   - the big MIC button at the bottom is moved up into the top bar, where Mute was,
#     so the answer box gets that space
from affi_base import *  # noqa
from affi_widgets import *  # noqa
from kivy.uix.anchorlayout import AnchorLayout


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

            mic.size_hint = (None, None)
            mic.size = (dp(44), dp(44))
            try:
                mic.lbl.font_size = dp(12)
            except Exception:
                pass
            mic.pos_hint = {}
            holder = AnchorLayout(size_hint_x=None, width=dp(52))
            holder.add_widget(mic)
            top.add_widget(holder, index=idx)
            mic.set_active(getattr(self, "listening_on", True))
        except Exception:
            try:
                write_crash("part21 move mic failed")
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
