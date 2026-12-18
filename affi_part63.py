# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: EARBUDS / HEADPHONES (any company)
#   * When Bluetooth earbuds/headphones are connected, the stats card on the home screen gets an
#     extra "Earbuds" box with their battery (when the earbuds report it - most do).
#     Tap it -> Earbuds panel: name, battery, Noise cancellation, Bluetooth settings.
#   * Noise cancellation (ANC) has no common Android switch - every company keeps it in its own app.
#     So ShutUp finds the earbuds' own app on the phone by itself (Samsung, Sony, OPPO/OnePlus,
#     realme, Xiaomi, Soundcore, JBL, Nothing, Jabra, Bose, Huawei... or any app whose name matches
#     the earbuds' brand) and opens it on the noise control page; if none is installed it opens the
#     earbuds' page in Bluetooth settings (OPPO/OnePlus/realme phones keep ANC there) and says which
#     app to get from the Play Store.
#   Voice: "earbuds ki battery", "earbuds battery", "noise cancellation on/off", "anc on",
#          "earbuds settings", "earbuds kholo".
import re
import time

from affi_base import *  # noqa
from affi_widgets import *  # noqa
from kivy.clock import Clock
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.modalview import ModalView

# brand word in the device name -> (company app packages to try, Play Store search name)
BRANDS = [
    (r"galaxy|samsung", ["com.samsung.accessory.berrymgr", "com.samsung.accessory.zenithmgr",
                         "com.samsung.accessory.neobeanmgr", "com.samsung.accessory.atticmgr",
                         "com.samsung.accessory.popcornmgr", "com.samsung.accessory.pearlmgr",
                         "com.samsung.android.app.watchmanager"], "Galaxy Wearable"),
    (r"sony|wf-|wh-|linkbuds", ["com.sony.songpal.mdr"], "Sony Headphones Connect"),
    (r"oppo|enco|oneplus|nord buds", ["com.heytap.headset", "com.oneplus.twspods"], "HeyMelody"),
    (r"realme|buds air|buds t", ["com.realme.link"], "realme Link"),
    (r"xiaomi|redmi|mi buds|mi true", ["com.mi.earphone", "com.xiaomi.wearable"], "Xiaomi Earbuds"),
    (r"soundcore|anker|liberty|life ", ["com.oceanwing.soundcore"], "soundcore"),
    (r"jbl", ["com.harman.jblconnectplus", "com.jbl.headphones", "com.harman.ble.jbl"], "JBL Headphones"),
    (r"nothing|ear \(|cmf", ["com.nothing.smartcenter", "com.nothing.cmf.watch"], "Nothing X"),
    (r"jabra", ["com.jabra.moments", "com.gn.android.jabrasoundplus"], "Jabra Sound+"),
    (r"bose", ["com.bose.bosemusic", "com.bose.monet"], "Bose"),
    (r"huawei|freebuds|honor", ["com.huawei.smarthome", "com.huawei.audiomanager"], "Huawei AI Life"),
    (r"vivo|iqoo", ["com.vivo.tws.settings", "com.vivo.audiofx"], "vivo TWS"),
    (r"pixel buds", ["com.google.android.apps.wearables.maestro.companion"], "Pixel Buds"),
    (r"beats|airpods", ["com.apple.android.beats"], "Beats"),
    (r"boat|airdopes", ["com.boat.hearables", "com.boat.boathearables"], "boAt Hearables"),
    (r"audionic", [], "Audionic"),
    (r"lenovo|thinkplus", ["com.lenovo.headset"], "Lenovo"),
    (r"qcy", ["com.qcymall.earphonesetup"], "QCY"),
]
GENERIC = re.compile(r"(buds|headphone|headset|earphone|earbud|audio|sound|hearable|tws|wearable|melody)", re.I)


def _act():
    return autoclass("org.kivy.android.PythonActivity").mActivity


class _Tap(ButtonBehavior, BoxLayout):
    pass


class AppPart63:

    # ------------------------------------------------------------ find the earbuds
    def earbuds_info(self):
        """{"name", "battery" (int or None), "mac"} or None when no Bluetooth audio is connected."""
        if not ANDROID:
            return None
        name = ""
        try:
            AM = autoclass("android.media.AudioManager")
            am = _act().getSystemService("audio")
            for d in am.getDevices(AM.GET_DEVICES_OUTPUTS):
                if d.getType() in (7, 8, 26, 27):        # BT SCO, BT A2DP, BLE headset, BLE speaker
                    name = str(d.getProductName() or "")
                    break
        except Exception:
            pass
        if not name:
            return None
        info = {"name": name, "battery": None, "mac": ""}
        self._p63_err = ""
        try:
            BA = autoclass("android.bluetooth.BluetoothAdapter")
            ad = BA.getDefaultAdapter()
            devs = list(ad.getBondedDevices().toArray()) if ad is not None else []
            # connected ones first, then the ones whose name matches the audio device
            def rank(dv):
                dn = str(dv.getName() or "")
                r = 0
                if dn and (dn == name or dn in name or name in dn):
                    r -= 2
                if self._p63_call(dv, "isConnected") is True:
                    r -= 1
                return r
            devs.sort(key=rank)
            good = [d for d in devs if rank(d) < 0] or devs
            for dv in good[:6]:
                info["mac"] = info["mac"] or str(dv.getAddress() or "")
                lv = self._p63_level(dv)
                if lv is not None:
                    info["battery"] = lv
                    info["mac"] = str(dv.getAddress() or "")
                    break
        except Exception as e:
            self._p63_err = str(e)[:80]
        if info["battery"] is None:
            for k, lv in getattr(self, "_p63_bcast", {}).items():
                if k and (k == name or k in name or name in k):
                    info["battery"] = lv
                    break
        return info

    def _p63_call(self, dv, meth, *args):
        try:
            m = dv.getClass().getMethod(meth)
            return m.invoke(dv)
        except Exception:
            pass
        try:
            m = dv.getClass().getDeclaredMethod(meth)
            m.setAccessible(True)
            return m.invoke(dv)
        except Exception:
            return None

    def _p63_level(self, dv):
        """Battery % of a bonded device: standard value, then the earbuds' own (left/right/case) values."""
        try:
            v = self._p63_call(dv, "getBatteryLevel")
            if v is not None:
                lv = int(str(v))
                if 0 <= lv <= 100:
                    return lv
        except Exception:
            pass
        try:
            Integer = autoclass("java.lang.Integer")
            m = dv.getClass().getMethod("getMetadata", Integer.TYPE)
            vals = []
            for key in (10, 11):                       # untethered left / right bud
                r = m.invoke(dv, Integer(key))
                if r is not None:
                    t = "".join(chr(b & 0xFF) for b in r).strip()
                    if t.isdigit() and 0 < int(t) <= 100:
                        vals.append(int(t))
            if vals:
                return min(vals)
        except Exception:
            pass
        return None

    def _p63_listen(self):
        """Some earbuds only send their battery as a broadcast - catch it."""
        if not ANDROID or getattr(self, "_p63_rx", None):
            return
        try:
            from android.broadcast import BroadcastReceiver
            self._p63_bcast = {}

            def got(ctx, intent):
                try:
                    lv = intent.getIntExtra("android.bluetooth.device.extra.BATTERY_LEVEL", -1)
                    dv = intent.getParcelableExtra("android.bluetooth.device.extra.DEVICE")
                    if dv is not None and 0 <= lv <= 100:
                        self._p63_bcast[str(dv.getName() or "")] = lv
                except Exception:
                    pass
            self._p63_rx = BroadcastReceiver(got, actions=["android.bluetooth.device.action.BATTERY_LEVEL_CHANGED"])
            self._p63_rx.start()
            # headset vendor events (many earbuds send "+IPHONEACCEV" / "+XEVENT=BATTERY")
            def vend(ctx, intent):
                try:
                    args = intent.getExtras().get("android.bluetooth.headset.extra.VENDOR_SPECIFIC_HEADSET_EVENT_ARGS")
                    cmd = str(intent.getStringExtra("android.bluetooth.headset.extra.VENDOR_SPECIFIC_HEADSET_EVENT_CMD") or "")
                    dv = intent.getParcelableExtra("android.bluetooth.device.extra.DEVICE")
                    a = [str(x) for x in (args or [])]
                    lv = None
                    if "IPHONEACCEV" in cmd and len(a) >= 3:
                        for i in range(1, len(a) - 1, 2):
                            if a[i] == "1":
                                lv = (int(a[i + 1]) + 1) * 10
                    elif "XEVENT" in cmd and a and a[0].upper().startswith("BATTERY"):
                        lv = int(a[1])
                    if lv is not None and dv is not None and 0 <= lv <= 100:
                        self._p63_bcast[str(dv.getName() or "")] = min(lv, 100)
                except Exception:
                    pass
            cats = ["android.bluetooth.headset.intent.category.companyid.%d" % c
                    for c in (76, 911, 85, 117, 10, 6, 15, 224, 1117)]
            self._p63_rx2 = BroadcastReceiver(
                vend, actions=["android.bluetooth.headset.action.VENDOR_SPECIFIC_HEADSET_EVENT"], categories=cats)
            self._p63_rx2.start()
        except Exception:
            self._p63_rx = None

    # ------------------------------------------------------------ home stats box
    def on_start(self):
        r = super().on_start()
        Clock.schedule_once(lambda dt: self._p63_dedupe(), 4)
        Clock.schedule_once(lambda dt: self._p63_listen(), 3)
        Clock.schedule_interval(lambda dt: self._p63_tick(), 10)
        Clock.schedule_once(lambda dt: self._p63_tick(), 6)
        return r

    def _p63_dedupe(self):
        """The ring showed LISTENING twice (spaced line + small line): hide the small one when it repeats."""
        try:
            lbl = self.status_lbl
            fix = lambda inst, val: setattr(inst, "opacity", 0 if "LISTENING" in (val or "") else 1)
            lbl.bind(text=fix)
            fix(lbl, lbl.text)
        except Exception:
            pass

    def _p63_tick(self):
        try:
            stats = self._p41_stats[0].parent.parent
        except Exception:
            return
        info = None
        try:
            info = self.earbuds_info()
        except Exception:
            info = None
        box = getattr(self, "_p63_box", None)
        self._p63_top(info)
        if not info:
            if box is not None and box.parent is not None:
                stats.remove_widget(box)
            return
        if box is None:
            box = _Tap(orientation="vertical")
            box.add_widget(make_label("Earbuds", 10, MUTED, halign="center", font=MONO))
            self._p63_val = make_label("--", 15, TEXT, bold=True, halign="center")
            box.add_widget(self._p63_val)
            box.bind(on_release=lambda *a: self.earbuds_panel())
            self._p63_box = box
        if box.parent is None:
            stats.add_widget(box, index=0)
        self._p63_val.text = ("%d%%" % info["battery"]) if info["battery"] is not None else "ON"

    def _p63_top(self, info):
        """Big earbuds battery pill at the top, next to ShutUp, while earbuds are connected."""
        try:
            top = self.set_btn.parent
        except Exception:
            return
        pill = getattr(self, "_p63_pill", None)
        if not info:
            if pill is not None and pill.parent is not None:
                pill.parent.remove_widget(pill)
            return
        if pill is None:
            pill = PillButton("Buds --", size_hint_x=None, width=dp(118))
            pill.bind(on_release=lambda *a: self.earbuds_panel())
            self._p63_pill = pill
        if pill.parent is None:
            top.add_widget(pill)
        lv = info.get("battery")
        txt = ("Buds %d%%" % lv) if lv is not None else "Buds ON"
        try:
            pill.children[0].text = txt
            col = (0.2, 0.9, 0.45, 1) if (lv is None or lv > 40) else ((1, 0.8, 0.2, 1) if lv > 15 else (1, 0.3, 0.3, 1))
            pill.children[0].color = col
            pill.border_color.rgba = col
        except Exception:
            pass

    # ------------------------------------------------------------ company app / ANC
    def _p63_launch(self, pkg):
        try:
            pm = _act().getPackageManager()
            it = pm.getLaunchIntentForPackage(pkg)
            if it is None:
                return False
            it.addFlags(0x10000000)
            _act().startActivity(it)
            return True
        except Exception:
            return False

    def _p63_brand_app(self, name):
        low = name.lower()
        store = ""
        for rx, pkgs, nm in BRANDS:
            if re.search(rx, low):
                store = nm
                for p in pkgs:
                    if self._p63_launch(p):
                        return True, nm
                break
        # any installed app whose name has the brand word or looks like an earbuds app
        try:
            Intent = autoclass("android.content.Intent")
            pm = _act().getPackageManager()
            q = Intent(Intent.ACTION_MAIN)
            q.addCategory(Intent.CATEGORY_LAUNCHER)
            words = [w for w in re.findall(r"[a-z]{3,}", low) if w not in ("buds", "pro", "air", "the", "ear")]
            for ri in pm.queryIntentActivities(q, 0).toArray():
                label = str(ri.loadLabel(pm) or "").lower()
                pkg = str(ri.activityInfo.packageName)
                if (words and any(w in label for w in words)) or GENERIC.search(label):
                    if pkg != str(_act().getPackageName()) and self._p63_launch(pkg):
                        return True, label
        except Exception:
            pass
        return False, store

    def _p63_bt_settings(self):
        try:
            Intent = autoclass("android.content.Intent")
            it = Intent("android.settings.BLUETOOTH_SETTINGS")
            it.addFlags(0x10000000)
            _act().startActivity(it)
            return True
        except Exception:
            return False

    def earbuds_anc(self, want=None):
        info = self.earbuds_info()
        if not info:
            return self.say("Koi earbuds connect nahi hain. Pehle Bluetooth se connect karein.")
        ok, app = self._p63_brand_app(info["name"])
        what = {True: "on", False: "off"}.get(want, "on ya off")
        if ok:
            return self.say("%s ki app khol di, wahan Noise control mein noise cancellation %s kar dein."
                            % (info["name"], what))
        self._p63_bt_settings()
        msg = ("%s ka page Bluetooth settings mein khol diya: earbuds ke naam ke saath setting ka nishan dabayein, "
               "wahan noise cancellation %s kar dein." % (info["name"], what))
        if app:
            msg += " Agar wahan na ho to Play Store se '%s' app le lein, phir ShutUp khud usay kholegi." % app
        self.say(msg)

    def earbuds_battery(self):
        info = self.earbuds_info()
        if not info:
            return self.say("Koi earbuds connect nahi hain.")
        if info["battery"] is None:
            return self.say("%s connect hain, lekin yeh apni battery phone ko nahi batate. Unki apni app mein "
                            "dekh sakte hain - 'earbuds settings' bolein." % info["name"])
        self.say("%s ki battery %d percent hai." % (info["name"], info["battery"]))

    def earbuds_panel(self):
        try:
            Clock.schedule_once(lambda dt: self._p63_panel_safe(), 0)
        except Exception:
            pass

    def _p63_panel_safe(self):
        try:
            self._p63_panel()
        except Exception as e:
            try:
                self.say("Earbuds panel error: %s" % str(e)[:120])
            except Exception:
                pass

    def _p63_panel(self):
        info = self.earbuds_info()
        if not info:
            return self.say("Koi earbuds connect nahi hain.")
        v = ModalView(size_hint=(0.9, None), height=dp(330), background_color=(0, 0, 0, 0.7), background="")
        box = Card(orientation="vertical", radius=20, padding=dp(16), spacing=dp(10))
        box.add_widget(make_label(info["name"], 19, TEXT, bold=True, halign="center", height=32))
        box.add_widget(make_label(("Battery: %d%%" % info["battery"]) if info["battery"] is not None
                                  else "Battery: phone ko nahi mil rahi" + ((" (%s)" % self._p63_err) if getattr(self, "_p63_err", "") else ""), 15, CYAN, halign="center",
                                  height=28))
        for title, fn in (("Noise cancellation", lambda: self.earbuds_anc()),
                          ("Earbuds ki app / settings", lambda: self.earbuds_anc()),
                          ("Bluetooth settings", self._p63_bt_settings)):
            b = PillButton(title, size_hint_y=None, height=dp(50))
            b.bind(on_release=lambda w, f=fn: (v.dismiss(), f()))
            box.add_widget(b)
        v.add_widget(box)
        v.open()

    # ------------------------------------------------------------ voice
    def run_command(self, text, original=None):
        t = " ".join((text or "").lower().strip(" .!?،").split())
        bud = re.search(r"\b(earbuds?|earbud|ear buds|airbuds|airpods|buds|headphones?|headset|handsfree|hands free)\b", t)
        anc = re.search(r"\b(noise cancel\w*|noise cancellation|anc|noise control|shor band|noise)\b", t)
        if anc and (bud or "cancel" in t or t.startswith("anc")):
            want = None
            if re.search(r"\b(on|chalu|laga|lagao|kar do)\b", t) and not re.search(r"\b(off|band)\b", t):
                want = True
            elif re.search(r"\b(off|band|hatao)\b", t):
                want = False
            self.earbuds_anc(want)
            return None
        if bud and re.search(r"\b(battery|charge|charging|kitni)\b", t):
            self.earbuds_battery()
            return None
        if bud and re.search(r"\b(settings?|kholo|panel|app|dikhao)\b", t):
            self.earbuds_panel()
            return None
        return super().run_command(text, original)
