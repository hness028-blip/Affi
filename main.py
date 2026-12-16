# AFFI - AI Assistant
try:
    from affi_base import *  # noqa
    from affi_widgets import *  # noqa
    from affi_part1 import AppPart1
    from affi_part2 import AppPart2
    from affi_part3 import AppPart3
    from affi_part4 import AppPart4
    from affi_part5 import AppPart5
    from affi_part6 import AppPart6
    from affi_part7 import AppPart7
    from affi_part8 import AppPart8
    from affi_server import AppServer
except Exception:
    import traceback as _tb
    _ERR = _tb.format_exc()
    from kivy.app import App
    from kivy.uix.textinput import TextInput

    class AffiApp(App):
        def build(self):
            return TextInput(text="AFFI ki koi file missing ya adhoori hai.\n"
                                  "Is screen ka screenshot bhejein.\n\n" + _ERR,
                             readonly=True, font_size=28,
                             background_color=(0, 0, 0, 1),
                             foreground_color=(1, 1, 1, 1))
    AffiApp().run()
    raise SystemExit


class AffiApp(AppServer, AppPart8, AppPart7, AppPart6, AppPart1, AppPart2, AppPart3, AppPart4, AppPart5, App):
    pass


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
        return ExceptionManager.PASS


ExceptionManager.add_handler(ShowErrors())

if __name__ == "__main__":
    try:
        AffiApp().run()
    except Exception:
        write_crash(traceback.format_exc())
        raise
