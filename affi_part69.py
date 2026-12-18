# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: STEP-BY-STEP SETUP. Replaces part59's long list with one permission at a time:
#   "Step 3 of 12", what it is for, one big Allow button. When the user comes back from
#   the Android page and it is now allowed, a green tick shows and the next step opens.
#   Runs by itself on EVERY app start (also right after an update) when anything is still
#   missing, showing only the missing ones. Android never lets an app switch these on by
#   itself - the user taps Allow once per step; this makes that as easy as possible.
from affi_base import *  # noqa
from affi_widgets import *  # noqa
from kivy.clock import Clock
from kivy.uix.modalview import ModalView

P69_EN = {
    "Mic": ("Microphone", "So ShutUp can hear your voice."),
    "Notifications": ("Notifications", "For reminders and the 'ShutUp is listening' sign."),
    "Doosri apps ke upar dikhna": ("Show over other apps", "So ShutUp can open from anywhere and lock apps."),
    "Accessibility": ("Accessibility", "Find ShutUp / AFFI in the list and turn it ON, then come back."),
    "Battery: kabhi band na ho": ("Battery: never stop", "So ShutUp keeps working when it is closed."),
    "Auto start / background": ("Auto start", "Turn ON auto start / background activity for ShutUp."),
    "SMS, contacts, call": ("SMS, contacts, calls", "To send messages and make calls by voice."),
    "Location": ("Location", "For weather, prayer times and maps."),
    "Camera aur photos": ("Camera and photos", "To read text from photos and send pictures."),
    "Settings badalna": ("Change settings", "To change brightness and more by voice."),
    "Do Not Disturb": ("Do Not Disturb", "To turn DND on or off by voice."),
    "Usage access (optional)": ("Usage access", "Extra help for App Lock (optional)."),
    "APK install": ("Install apps", "To install downloaded apps for you."),
    "Termux": ("Termux", "To run commands in Termux."),
}
OPTIONAL = ("Usage access (optional)", "Termux", "APK install", "Do Not Disturb", "Settings badalna")


class AppPart69:

    def _p69_ok(self, check):
        try:
            return bool(check())
        except Exception:
            return False

    def _p69_missing(self, include_optional=True):
        out = []
        for st in self._p59_steps():
            if not include_optional and st[0] in OPTIONAL:
                continue
            if st[0] == "Auto start / background" and self.settings.get("p59_oem"):
                continue
            if not self._p69_ok(st[2]):
                out.append(st)
        return out

    # ------------------------------------------------------------ screen
    def open_setup(self, *a):
        self._p69_queue = [s[0] for s in self._p69_missing()]
        self._p69_total = len(self._p69_queue)
        self._p69_skipped = set()
        if not self._p69_queue:
            self.say("Sab permissions pehle se on hain.")
            return
        if getattr(self, "_p69_view", None):
            return self._p69_show()
        view = ModalView(size_hint=(0.94, 0.62), background_color=(0, 0, 0, 0.85), background="",
                         auto_dismiss=False)
        box = Card(orientation="vertical", padding=dp(18), spacing=dp(10))
        self._p69_step = make_label("", 13, MUTED, halign="center", height=24)
        self._p69_title = make_label("", 22, TEXT, bold=True, halign="center", height=44, markup=True)
        self._p69_why = make_label("", 15, TEXT, halign="center")
        self._p69_hint = make_label("", 12, MUTED, halign="center", height=40)
        self._p69_allow = PillButton("Allow", size_hint_y=None, height=dp(58))
        self._p69_allow.bind(on_release=lambda *x: self._p69_tap())
        bar = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(10))
        skip = PillButton("Skip")
        skip.bind(on_release=lambda *x: self._p69_skip())
        later = PillButton("Later")
        later.bind(on_release=lambda *x: self._p69_close())
        bar.add_widget(skip)
        bar.add_widget(later)
        for w in (self._p69_step, self._p69_title, self._p69_why, self._p69_hint, self._p69_allow, bar):
            box.add_widget(w)
        view.add_widget(box)
        self._p69_view = view
        view.open()
        self._p69_show()

    def _p69_current(self):
        steps = {s[0]: s for s in self._p59_steps()}
        while self._p69_queue:
            name = self._p69_queue[0]
            st = steps.get(name)
            if st and not self._p69_ok(st[2]) and name not in self._p69_skipped:
                return st
            self._p69_queue.pop(0)
        return None

    def _p69_show(self, *a):
        if not getattr(self, "_p69_view", None):
            return
        st = self._p69_current()
        if st is None:
            self.settings["setup_done"] = True
            self.save_settings()
            self._p69_title.text = "[color=33dd66]All done![/color]"
            self._p69_why.text = "ShutUp is fully ready."
            self.say("Sab ho gaya! Ab ShutUp poori tarah tayyar hai.")
            Clock.schedule_once(lambda dt: self._p69_close(), 1.5)
            return
        n = self._p69_total - len(self._p69_queue) + 1
        title, why = P69_EN.get(st[0], (st[0], st[1]))
        self._p69_step.text = "Step %d of %d" % (n, self._p69_total)
        self._p69_title.text = title
        self._p69_why.text = why
        hint = ""
        if st[0] == "Auto start / background":
            try:
                from affi_part59 import OEM_HINT
                hint = OEM_HINT.get(self._p59_maker(), "")
            except Exception:
                pass
        self._p69_hint.text = hint or "Tap Allow, then tap Allow / turn ON on the next page and come back."

    def _p69_tap(self):
        st = self._p69_current()
        if not st:
            return self._p69_show()
        self._p69_waiting = st[0]
        try:
            st[3]()
        except Exception:
            pass
        if st[0] == "Auto start / background":      # no way to check this one - count it as done
            self._p69_queue.pop(0)
            Clock.schedule_once(self._p69_show, 1)
        else:
            Clock.schedule_once(self._p69_check, 2.5)   # popup permissions come back without a resume

    def _p69_check(self, *a):
        name = getattr(self, "_p69_waiting", None)
        if not name or not getattr(self, "_p69_view", None):
            return
        st = {s[0]: s for s in self._p59_steps()}.get(name)
        if st and self._p69_ok(st[2]):
            self._p69_waiting = None
            self._p69_title.text = "[color=33dd66]OK[/color]  " + P69_EN.get(name, (name,))[0]
            Clock.schedule_once(self._p69_show, 0.9)

    def _p69_skip(self):
        if self._p69_queue:
            self._p69_skipped.add(self._p69_queue.pop(0))
        self._p69_show()

    def _p69_close(self):
        v = getattr(self, "_p69_view", None)
        self._p69_view = None
        self.settings["setup_seen"] = True
        self.save_settings()
        try:
            autoclass("org.affi.access.AffiBoot").setBg(self._p59_act(), True)
        except Exception:
            pass
        if v:
            v.dismiss()

    # ------------------------------------------------------------ hooks
    def on_start(self):
        self.settings["setup_seen"] = True        # part59 must not open its old list
        self.settings["p37_perms_asked"] = True
        try:
            r = super().on_start()
        except Exception:
            r = None
        # every start (also after an update): if anything is still off, walk through it
        Clock.schedule_once(lambda dt: self._p69_auto(), 3)
        return r

    def _p69_auto(self):
        try:
            if self._p69_missing():
                self.open_setup()
        except Exception:
            pass

    def on_resume(self):
        try:
            r = super().on_resume()
        except Exception:
            r = None
        if getattr(self, "_p69_view", None):
            Clock.schedule_once(self._p69_check, 0.8)
            Clock.schedule_once(self._p69_check, 2.0)
        return r
