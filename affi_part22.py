# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: MIC GUARD (fixes "mic error 5: client error")
#   Error 5 came because many parts of the app asked the mic to start again
#   at almost the same time (after speaking, after an answer, after an error,
#   after the wake word ...). Android refuses a second start while the mic is
#   already listening and gives error 5 / 8, and AFFI then got stuck.
#   Now:
#     - only ONE mic start can be waiting at a time (extra restarts are merged)
#     - the mic is never started again while it is already listening
#     - "stop now" is only sent while the mic is really listening
#     - error 5 / 8: the mic is quietly rebuilt and started again; the error
#       is only shown if it keeps happening many times in a row
from affi_base import *  # noqa
from affi_widgets import *  # noqa
import time

RESTART_DELAY = 0.35        # merge restart requests that come close together
MAX_LISTEN_SECONDS = 15     # a mic start older than this is treated as finished
QUIET_RETRIES = 4           # error 5/8 this many times in a row before showing it


class AppPart22:

    # ----- is the mic listening right now? -----
    def _p22_mark_off(self):
        self._p22_on = False

    def _p22_is_on(self):
        if not getattr(self, "_p22_on", False):
            return False
        if time.time() - getattr(self, "_p22_started", 0) > MAX_LISTEN_SECONDS:
            self._p22_on = False
            return False
        return True

    # ----- start: never twice -----
    def start_listening(self):
        if not getattr(self, "listening_on", False):
            return None
        if self._p22_is_on():
            return None                         # already listening: nothing to do
        ev = getattr(self, "_p22_ev", None)
        if ev is not None:
            ev.cancel()
            self._p22_ev = None
        self._p22_on = True
        self._p22_started = time.time()
        return super().start_listening()

    def stop_listening(self):
        self._p22_mark_off()
        return super().stop_listening()

    # ----- restart: many requests become one -----
    def restart_listening(self):
        ev = getattr(self, "_p22_ev", None)
        if ev is not None:
            ev.cancel()
        self._p22_ev = Clock.schedule_once(lambda dt: self._p22_restart_now(),
                                           RESTART_DELAY)

    def _p22_restart_now(self):
        self._p22_ev = None
        if self._p22_is_on():
            return
        try:
            super().restart_listening()
        except Exception:
            pass

    # ----- the mic finished (words, partial words or an error) -----
    def _p19_partial(self, text):
        self._p22_fails = 0                     # mic works fine
        return super()._p19_partial(text)

    def _p19_stop_now(self):
        if not self._p22_is_on():
            return None                         # not listening: stop would give error 5
        return super()._p19_stop_now()

    def _p19_results(self, text):
        self._p22_mark_off()
        self._p22_fails = 0
        return super()._p19_results(text)

    def _p19_error(self, code):
        self._p22_mark_off()
        return super()._p19_error(code)

    def on_heard(self, text):
        self._p22_mark_off()
        return super().on_heard(text)

    @run_on_ui_thread
    def _p22_rebuild(self):
        try:
            if self.recognizer is not None:
                self.recognizer.cancel()
                self.recognizer.destroy()
        except Exception:
            pass
        self.recognizer = None

    def on_mic_error(self, code):
        self._p22_mark_off()
        if code in (5, 8):
            self._p22_fails = getattr(self, "_p22_fails", 0) + 1
            self._p22_rebuild()
            if self._p22_fails <= QUIET_RETRIES:
                try:
                    self.mic_state_lbl.text = "Listening..."
                except Exception:
                    pass
                Clock.schedule_once(lambda dt: self.restart_listening(), 0.8)
                return None
            # still failing: show it once, then wait a bit longer and try again
            self._p22_fails = 0
            try:
                self.mic_state_lbl.text = "Mic phans gaya tha - dobara shuru kar rahi hoon"
                self.heard_lbl.text = "> mic error %d - mic dobara bana diya" % code
            except Exception:
                pass
            Clock.schedule_once(lambda dt: self.restart_listening(), 3.0)
            return None
        return super().on_mic_error(code)
