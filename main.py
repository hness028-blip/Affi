# AFFI - AI Assistant (advanced HUD design)
# Dark navy theme, animated core ring that reacts to your voice,
# battery ring, radar sweep, stat cards, quick app buttons, big mic button.
# AI brain: Google Gemini (free key). Chats, writes code, builds websites.
# The API key is typed inside the app (Key button) and saved only on the phone.
# The code is split into small files (affi_*.py) so it can be
# copied/uploaded from a phone without getting cut off.

try:
    from affi_base import *  # noqa
    from affi_widgets import *  # noqa
    from affi_part1 import AppPart1
    from affi_part2 import AppPart2
    from affi_part3 import AppPart3
    from affi_part4 import AppPart4
    from affi_part5 import AppPart5
    from affi_part6 import AppPart6
    from affi_server import AppServer
except Exception:
    # A file is missing or was cut off while uploading: show which one.
    import traceback as _tb
    _ERR = _tb.format_exc()
    from kivy.app import App
    from kivy.uix.textinput import TextInput

    class AffiApp(App):
        def build(self):
            return TextInput(text="AFFI ki koi file missing ya adhoori hai.\n"
                                  "Is screen ka screenshot bhejein.\n\n" + _ERR,
                             readonly=True, font_size=28,
                             background_color=(0, 0, 0, 1), foreground_color=(1, 1, 1, 1))

    AffiApp().run()
    raise SystemExit


class AffiApp(AppServer, AppPart6, AppPart1, AppPart2, AppPart3, AppPart4, AppPart5, App):
    pass


# ---------------- crash safety ----------------
# Errors inside buttons/timers are shown on screen instead of closing the app,
# and every error is written to Download/AFFI/affi_crash.txt so it can be sent.
import traceback


from kivy.base import ExceptionManager, ExceptionHandler


class ShowErrors(ExceptionHandler):
    def handle_exception(self, inst):
        msg = "".join(traceback.format_exception(type(inst), inst, inst.__traceback__))
        write_crash(msg)
        try:
            app = App.get_running_app()
            app.heard_lbl.text = "> error: " + " ".join(str(inst).split())[:70]
        except Exception:
            pass
        return ExceptionManager.PASS      # keep the app running


ExceptionManager.add_handler(ShowErrors())


if __name__ == "__main__":
    try:
        AffiApp().run()
    except Exception:
        write_crash(traceback.format_exc())
        raise

