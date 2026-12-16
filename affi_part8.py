# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app.
# This part: tools by voice or typing -
#   To-do list : "todo add doodh lana", "todo list", "todo done 2", "todo clear"
#   WiFi check : "wifi check"
#   App check  : "permissions whatsapp"
#   Phone scan : "security check"
from affi_base import *  # noqa
from affi_widgets import *  # noqa
import json
import os


class AppPart8:

    # ---------------- helpers ----------------
    def _tool_show(self, text, speak=None):
        try:
            self.heard_lbl.text = "> " + text
        except Exception:
            pass
        try:
            self.say(speak or text)
        except Exception:
            pass

    def _todo_path(self):
        return os.path.join(self.user_data_dir, "affi_todo.json")

    def _todo_load(self):
        try:
            with open(self._todo_path()) as f:
                return json.load(f)
        except Exception:
            return []

    def _todo_save(self, items):
        try:
            with open(self._todo_path(), "w") as f:
                json.dump(items, f)
        except Exception:
            pass

    # ---------------- commands ----------------
    def run_command(self, text, original=None):
        t = (text or "").lower().strip()
        try:
            if self._tools_handle(t):
                return
        except Exception as e:
            self._tool_show("Tool error: " + str(e)[:60], "Tool mein error aaya.")
            return
        return super().run_command(text, original)

    def _tools_handle(self, t):
        # ----- to-do list -----
        for w in ("todo add ", "to do add ", "kaam add ", "list mein daalo "):
            if t.startswith(w):
                item = t[len(w):].strip()
                if not item:
                    return False
                items = self._todo_load()
                items.append(item)
                self._todo_save(items)
                self._tool_show("Add ho gaya: %s (%d kaam)" % (item, len(items)),
                                "Theek hai, list mein daal diya.")
                return True
        if t in ("todo", "todo list", "to do list", "kaam dikhao", "meri list", "list dikhao"):
            items = self._todo_load()
            if not items:
                self._tool_show("List khaali hai.")
            else:
                lines = ["%d. %s" % (i + 1, x) for i, x in enumerate(items)]
                self._tool_show("\n".join(lines), "Aapke %d kaam hain. " % len(items) +
                                ", ".join(items[:5]))
            return True
        for w in ("todo done ", "to do done ", "kaam khatam ", "kaam ho gaya "):
            if t.startswith(w):
                rest = t[len(w):].strip()
                items = self._todo_load()
                idx = None
                if rest.isdigit():
                    idx = int(rest) - 1
                else:
                    for i, x in enumerate(items):
                        if rest and rest in x:
                            idx = i
                            break
                if idx is None or idx < 0 or idx >= len(items):
                    self._tool_show("Ye kaam list mein nahi mila.")
                    return True
                done = items.pop(idx)
                self._todo_save(items)
                self._tool_show("Khatam: " + done, "Shabash, ye kaam ho gaya.")
                return True
        if t in ("todo clear", "to do clear", "list saaf karo", "list clear"):
            self._todo_save([])
            self._tool_show("List saaf kar di.")
            return True

        # ----- WiFi check -----
        if "wifi" in t and any(w in t for w in ("check", "security", "safe", "status")):
            self.wifi_check()
            return True

        # ----- one app's permissions -----
        if t.startswith("permissions ") or t.endswith(" ki permissions") \
                or t.endswith(" permissions"):
            name = t.replace("permissions", " ").replace(" ki ", " ").strip()
            self.app_permissions(name)
            return True

        # ----- phone security scan -----
        if t in ("security check", "phone scan", "phone check", "security scan",
                 "phone security"):
            self.security_scan()
            return True
        return False

    # ---------------- WiFi ----------------
    def wifi_check(self):
        if not ANDROID:
            self._tool_show("WiFi check sirf phone par chalta hai.")
            return
        ctx = PythonActivity.mActivity
        wm = ctx.getApplicationContext().getSystemService("wifi")
        if wm is None or not wm.isWifiEnabled():
            self._tool_show("WiFi band hai.")
            return
        info = wm.getConnectionInfo()
        if info is None or info.getNetworkId() == -1:
            self._tool_show("WiFi on hai lekin kisi network se juda nahi.")
            return
        rssi = info.getRssi()
        if rssi >= -55:
            sig = "bohat acha"
        elif rssi >= -70:
            sig = "theek"
        else:
            sig = "kamzor"
        speed = info.getLinkSpeed()
        sec = "pata nahi"
        try:
            st = info.getCurrentSecurityType()   # Android 12+
            sec = {0: "KHULA (password nahi) - khatarnak", 1: "WEP - purana, kamzor",
                   2: "WPA2 - theek", 3: "EAP - office wala", 4: "WPA3 - bohat mehfooz",
                   5: "WPA3 enterprise", 6: "OWE", 7: "WAPI", 8: "WAPI"}.get(st, str(st))
        except Exception:
            pass
        msg = "WiFi: signal %s (%d dBm), speed %d Mbps\nSecurity: %s" % (sig, rssi, speed, sec)
        self._tool_show(msg, "WiFi signal %s hai. Security %s." % (sig, sec.split(" -")[0]))

    # ---------------- permissions ----------------
    RISKY = {
        "CAMERA": "camera", "RECORD_AUDIO": "mic", "ACCESS_FINE_LOCATION": "location",
        "ACCESS_COARSE_LOCATION": "location", "READ_CONTACTS": "contacts",
        "READ_SMS": "SMS", "SEND_SMS": "SMS", "READ_CALL_LOG": "call log",
        "CALL_PHONE": "calls", "READ_EXTERNAL_STORAGE": "files",
        "READ_MEDIA_IMAGES": "photos", "BODY_SENSORS": "body sensors",
    }

    def _granted_risky(self, pm, pkg):
        info = pm.getPackageInfo(pkg, 4096)          # GET_PERMISSIONS
        perms = info.requestedPermissions
        flags = info.requestedPermissionsFlags
        found = []
        if perms is None:
            return found
        for i in range(len(perms)):
            p = str(perms[i]).split(".")[-1]
            granted = flags is not None and (int(flags[i]) & 2) != 0
            if granted and p in self.RISKY and self.RISKY[p] not in found:
                found.append(self.RISKY[p])
        return found

    def app_permissions(self, name):
        if not ANDROID:
            self._tool_show("Ye sirf phone par chalta hai.")
            return
        if not getattr(self, "app_list", None):
            self.app_list = self.load_apps()
        pkg = None
        for label, p in (self.app_list or {}).items():
            if label == name or (name and name in label):
                pkg, name = p, label
                break
        if not pkg:
            self._tool_show("'%s' app nahi mili." % name)
            return
        pm = PythonActivity.mActivity.getPackageManager()
        found = self._granted_risky(pm, pkg)
        if found:
            self._tool_show("%s ke paas: %s" % (name, ", ".join(found)),
                            "%s ke paas %s ki ijazat hai." % (name, ", ".join(found)))
        else:
            self._tool_show("%s ke paas koi khaas ijazat nahi." % name)

    def security_scan(self):
        if not ANDROID:
            self._tool_show("Ye sirf phone par chalta hai.")
            return
        if not getattr(self, "app_list", None):
            self.app_list = self.load_apps()
        pm = PythonActivity.mActivity.getPackageManager()
        heavy = []
        for label, pkg in (self.app_list or {}).items():
            try:
                f = self._granted_risky(pm, pkg)
                if "camera" in f and "mic" in f and "location" in f:
                    heavy.append(label)
            except Exception:
                pass
        if heavy:
            self._tool_show("Camera + mic + location teeno wali apps (%d):\n%s"
                            % (len(heavy), ", ".join(sorted(heavy)[:25])),
                            "%d apps ke paas camera, mic aur location teeno hain. "
                            "List screen par hai." % len(heavy))
        else:
            self._tool_show("Koi app teeno ijazat ke saath nahi mili. Phone theek lag raha hai.")
