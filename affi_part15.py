# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: MIC BUTTON IN THE NOTIFICATION BAR
# From any app: pull down the notification bar -> tap "Bolo" under AFFI
# -> AFFI comes to the front and starts listening at once.
# (Android does not let a normal app keep the mic open while you are inside
#  other apps, so this one-tap button is the safe way.)
from affi_base import *  # noqa
from affi_widgets import *  # noqa

MIC_EXTRA = "affi_mic"


class AppPart15:

    # ---------- Gemini voice key: easy paste box ----------
    # Type just "voice key" (or "key") -> a box opens -> Paste -> Save
    def run_command(self, text, original=None):
        t = (text or "").lower().strip()
        raw = (original or text or "").strip()
        if t.startswith("voice key") or t.startswith("awaaz key") or t.startswith("gemini key") \
                or t in ("key", "voice", "awaaz"):
            parts = raw.split()
            key = "".join(parts[2:]) if len(parts) > 2 else ""
            if len(key) >= 30:
                self._p15_save_key(key)
            else:
                self._p15_key_box()
            return
        return super().run_command(text, original)

    def _voice_key(self):
        try:
            from affi_part2 import AppPart2
            k = (AppPart2.get_key(self) or "").strip()
        except Exception:
            k = ""
        return k if (len(k) >= 30 and " " not in k and k != "server") else ""

    def _p15_save_key(self, key):
        key = "".join(key.split()).strip("\"'")
        try:
            from affi_part2 import AppPart2
            AppPart2.save_key(self, key)
        except Exception as e:
            self.heard_lbl.text = "> key save nahi hui: " + str(e)[:50]
            return
        self.settings["gemini_voice"] = True
        self._gv_off_until = 0
        self.save_settings()
        self.heard_lbl.text = "> Key save ho gayi (%s...%s). Ab Gemini wali awaaz." % (key[:4], key[-4:])
        self.say("Theek hai, ab main Gemini ki awaaz mein bolungi.")

    def _p15_key_box(self):
        sheet = ModalView(size_hint=(0.92, 0.45), background_color=(0, 0, 0, 0.7),
                          background="")
        box = Card(orientation="vertical", radius=22, fill=SHEET,
                   padding=(dp(14), dp(12)), spacing=dp(8))
        box.add_widget(make_label("Gemini awaaz ki key", 19, TEXT, bold=True, height=30))
        box.add_widget(make_label("Key copy karein, phir Paste dabayein, phir Save.",
                                  13, MUTED, height=26))
        ti = TextInput(hint_text="AIza...", multiline=False, font_size=sp(15),
                       size_hint_y=None, height=dp(48),
                       background_color=(0.02, 0.03, 0.06, 1),
                       foreground_color=TEXT, hint_text_color=MUTED)
        box.add_widget(ti)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        paste = PillButton("Paste")
        paste.bind(on_release=lambda *a: setattr(ti, "text", (Clipboard.paste() or "").strip()))
        save = PillButton("Save")

        def do_save(*a):
            k = "".join(ti.text.split())
            if len(k) < 30:
                ti.text = ""
                ti.hint_text = "Ye key poori nahi - dobara paste karein"
                return
            sheet.dismiss()
            self._p15_save_key(k)
        save.bind(on_release=do_save)
        close = PillButton("Close")
        close.bind(on_release=lambda *a: sheet.dismiss())
        row.add_widget(paste)
        row.add_widget(save)
        row.add_widget(close)
        box.add_widget(row)
        sheet.add_widget(box)
        sheet.open()

    # ---------- the notification with a "Bolo" button ----------
    def affi_notification(self):
        if not ANDROID:
            return
        try:
            ctx = PythonActivity.mActivity
            sdk = autoclass("android.os.Build$VERSION").SDK_INT
            if sdk >= 33:
                try:
                    from android.permissions import request_permissions
                    request_permissions(["android.permission.POST_NOTIFICATIONS"])
                except Exception:
                    pass
            nm = ctx.getSystemService("notification")
            PendingIntent = autoclass("android.app.PendingIntent")
            Builder = autoclass("android.app.Notification$Builder")
            if sdk >= 26:
                ch = autoclass("android.app.NotificationChannel")("affi", "AFFI", 2)
                nm.createNotificationChannel(ch)
                b = Builder(ctx, "affi")
            else:
                b = Builder(ctx)
            icon = ctx.getApplicationInfo().icon
            b.setSmallIcon(icon)
            b.setContentTitle("AFFI tayyar hai")
            b.setContentText("Bolo dabao aur baat karo")
            b.setOngoing(True)
            pm = ctx.getPackageManager()
            flags = 0x04000000 | 0x08000000            # IMMUTABLE | UPDATE_CURRENT

            # tap on the notification: just open AFFI
            it = pm.getLaunchIntentForPackage(ctx.getPackageName())
            it.addFlags(0x20000000 | 0x00020000)       # SINGLE_TOP | REORDER_TO_FRONT
            b.setContentIntent(PendingIntent.getActivity(ctx, 0, it, flags))

            # "Bolo" button: open AFFI and start the mic
            it2 = pm.getLaunchIntentForPackage(ctx.getPackageName())
            it2.addFlags(0x20000000 | 0x00020000)
            it2.putExtra(MIC_EXTRA, True)
            pi2 = PendingIntent.getActivity(ctx, 77, it2, flags)
            act = autoclass("android.app.Notification$Action$Builder")(
                icon, autoclass("java.lang.String")("Bolo"), pi2).build()
            b.addAction(act)
            nm.notify(7, b.build())
        except Exception as e:
            write_crash("notification mic: " + str(e))
            try:
                return super().affi_notification()
            except Exception:
                pass

    # ---------- when AFFI is opened by the "Bolo" button ----------
    def on_start(self):
        try:
            super().on_start()
        except Exception:
            pass
        if not ANDROID:
            return
        try:
            from android import activity
            activity.bind(on_new_intent=self._p15_new_intent)
        except Exception:
            pass
        try:                                   # AFFI was closed and the button opened it
            self._p15_new_intent(PythonActivity.mActivity.getIntent())
        except Exception:
            pass

    def _p15_new_intent(self, intent):
        try:
            if intent is not None and intent.getBooleanExtra(MIC_EXTRA, False):
                intent.removeExtra(MIC_EXTRA)
                Clock.schedule_once(lambda dt: self._p15_mic_now(), 0.8)
        except Exception:
            pass

    def _p15_mic_now(self):
        try:
            if not self.listening_on:
                self.listening_on = True
                try:
                    self.mic_btn.set_active(True)
                except Exception:
                    pass
            self.mic_state_lbl.text = "Boliye, sun rahi hoon..."
            self.stop_listening()
            Clock.schedule_once(lambda dt: self.start_listening(), 0.6)
        except Exception as e:
            write_crash("notification mic start: " + str(e))
          
