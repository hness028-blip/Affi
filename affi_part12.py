# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: everyday tools
#   "tools dikhao"            -> list of every tool (tap to use)
#   "photo se text"           -> pick a photo, AFFI writes out its text
#   "tasveer banao <idea>"    -> AI picture, saved in Pictures/AFFI
#   "card banao <text>"       -> pretty text card picture (for status / posts)
#   "note <text>", "notes dikhao", "notes clear"
#   "speed test"              -> internet download speed
#   "phone info"              -> model, Android, storage, RAM
#   "convert 5 km to mile"    -> km/mile, kg/pound, c/f, feet/cm, inch/cm, liter/gallon
#   "umar 15-08-1998"         -> exact age
#   "toss", "dice", "random 1 100"
from affi_base import *  # noqa
from affi_widgets import *  # noqa
import random
import threading
import time

IMG_REQ = 5202

CONVERT = {
    ("km", "mile"): 0.621371, ("mile", "km"): 1.609344,
    ("kg", "pound"): 2.204623, ("pound", "kg"): 0.453592,
    ("feet", "cm"): 30.48, ("cm", "feet"): 1 / 30.48,
    ("inch", "cm"): 2.54, ("cm", "inch"): 1 / 2.54,
    ("meter", "feet"): 3.28084, ("feet", "meter"): 0.3048,
    ("liter", "gallon"): 0.264172, ("gallon", "liter"): 3.785412,
    ("gram", "tola"): 1 / 11.6638, ("tola", "gram"): 11.6638,
}
UNIT_ALIASES = {"kms": "km", "kilometer": "km", "miles": "mile", "kgs": "kg", "kilo": "kg",
                "pounds": "pound", "lb": "pound", "lbs": "pound", "foot": "feet", "ft": "feet",
                "inches": "inch", "meters": "meter", "m": "meter", "liters": "liter",
                "litre": "liter", "l": "liter", "gallons": "gallon", "grams": "gram",
                "g": "gram", "tolay": "tola", "c": "c", "celsius": "c", "f": "f",
                "fahrenheit": "f"}

TOOL_LIST = [
    ("PDF Tools", "pdf tools"), ("Photo se text", "photo se text"),
    ("Tasveer banao", "tasveer banao"), ("Text card", "card banao"),
    ("To-do list", "todo list"), ("Notes", "notes dikhao"),
    ("Speed test", "speed test"), ("Phone info", "phone info"),
    ("SIM info", "sim info"), ("Secret codes", "secret codes"),
    ("Packages", "packages"), ("QR scan", "qr scan"),
    ("WiFi check", "wifi check"), ("Security scan", "security check"),
    ("Password banao", "password banao"), ("Toss / Dice", "toss"),
    ("Meri SIMs (CNIC)", "meri sims"),
]


# Urdu-script words the mic may give -> Roman words the tools know
URDU_TOOL_WORDS = [
    ("پی ڈی ایف", "pdf"), ("ٹولز", "tools"), ("ٹول", "tools"), ("اوزار", "tools"),
    ("سم", "sim"), ("سِم", "sim"), ("نوٹس", "notes"), ("نوٹ", "notes"),
    ("اسپیڈ ٹیسٹ", "speed test"), ("سپیڈ ٹیسٹ", "speed test"), ("انٹرنیٹ اسپیڈ", "speed test"),
    ("پاس ورڈ", "password"), ("پاسورڈ", "password"), ("کیو آر", "qr"),
    ("سیکرٹ کوڈ", "secret codes"), ("خفیہ کوڈ", "secret codes"), ("پیکجز", "packages"),
    ("پیکج", "packages"), ("فون انفو", "phone info"), ("ٹاس", "toss"), ("ڈائس", "dice"),
    ("میری سمز", "meri sims"), ("میری سم", "meri sims"), ("تصویر بناؤ", "tasveer banao"),
    ("ویب سائٹ چیک", "website check"), ("وائی فائی", "wifi"),
]
FILLER = ("kholo", "khol do", "khol", "open", "dikhao", "dikha do", "dikha", "karo",
          "kar do", "chalao", "chala do", "please", "plz", "zara", "mujhe", "meri app",
          "ko", "wala", "wali", "check karo", "batao", "show", "start")
# what is left after the filler -> the tool's command
TOOL_ALIASES = {
    "pdf": "pdf tools", "pdf tools": "pdf tools", "pdf tool": "pdf tools",
    "tools": "tools dikhao", "tool": "tools dikhao", "saare tools": "tools dikhao",
    "sim": "sim info", "sim info": "sim info", "sim details": "sim info",
    "meri sims": "meri sims", "sims": "meri sims", "meri sim": "sim info",
    "notes": "notes dikhao", "speed test": "speed test", "speed": "speed test",
    "password": "password banao", "qr": "qr scan", "qr scan": "qr scan",
    "secret codes": "secret codes", "codes": "secret codes", "packages": "packages",
    "phone info": "phone info", "toss": "toss", "dice": "dice",
    "wifi": "wifi check", "security": "security check", "todo": "todo list",
}


def tool_alias(t):
    s = " " + t + " "
    for ur, ro in URDU_TOOL_WORDS:
        if ur in s:
            s = s.replace(ur, " " + ro + " ")
    s = " ".join(s.split())
    if any("\u0600" <= ch <= "\u06ff" for ch in s):
        # leftover Urdu words (verbs like کھولو / دکھاؤ) are dropped only
        # when a tool word was found
        rest = " ".join(w for w in s.split() if not any("\u0600" <= c <= "\u06ff" for c in w))
        if rest in TOOL_ALIASES:
            return TOOL_ALIASES[rest]
        return None
    core = " " + s + " "
    for f in sorted(FILLER, key=len, reverse=True):
        core = core.replace(" " + f + " ", " ")
    core = " ".join(core.split())
    if core in TOOL_ALIASES and core != s:
        return TOOL_ALIASES[core]
    if s in TOOL_ALIASES and TOOL_ALIASES[s] != s:
        return TOOL_ALIASES[s]
    return None


class AppPart12:

    def run_command(self, text, original=None):
        raw = (original or text or "").strip()
        t = (text or "").lower().strip()
        canon = tool_alias(t)
        if canon and canon != t:
            # "pdf tools kholo", "ٹولز دکھاؤ" ... -> the tool's own command
            return self.run_command(canon, canon)
        try:
            if self._p12_handle(t, raw):
                return
        except Exception as e:
            self._t12("Tool error: " + str(e)[:70], "Tool mein masla aaya.")
            return
        return super().run_command(text, original)

    def _t12(self, text, speak=None):
        def ui(dt):
            try:
                self.heard_lbl.text = "> " + text
            except Exception:
                pass
            try:
                self.say(speak or text)
            except Exception:
                pass
        Clock.schedule_once(ui)

    def _p12_handle(self, t, raw):
        if t in ("tools", "tools dikhao", "all tools", "saare tools", "tool list", "menu"):
            self.tools_menu()
            return True
        if t in ("photo se text", "text nikalo", "snap text", "photo text", "image to text",
                 "tasveer se text", "scan text"):
            self._img_pick("ocr")
            return True
        for w in ("tasveer banao", "tasveer bana do", "image banao", "picture banao",
                  "photo banao", "image create", "draw "):
            if t.startswith(w):
                idea = raw[len(w):].strip(" :")
                if not idea:
                    self._ask_text("Kis cheez ki tasveer?", "jaise: pahaar par chand raat",
                                   lambda s: self.image_create(s))
                else:
                    self.image_create(idea)
                return True
        for w in ("card banao", "text card", "card bana do", "status card"):
            if t.startswith(w):
                words = raw[len(w):].strip(" :")
                if not words:
                    self._ask_text("Card par kya likhna hai?", "apni baat likhein",
                                   lambda s: self.text_card(s))
                else:
                    self.text_card(words)
                return True
        if t.startswith("note "):
            note = raw[5:].strip()
            notes = self.load_json("affi_notes.json", [])
            notes.append({"t": time.strftime("%d %b %H:%M"), "n": note})
            self.save_json("affi_notes.json", notes)
            self._t12("Note save: " + note, "Note save ho gaya.")
            return True
        if t in ("notes", "notes dikhao", "meri notes", "my notes"):
            notes = self.load_json("affi_notes.json", [])
            if not notes:
                self._t12("Koi note nahi. Likhein: note doodh lana hai")
            else:
                self.show_text("Notes", "\n\n".join("%d) [%s] %s" % (i + 1, x["t"], x["n"])
                                                     for i, x in enumerate(notes)), copy=True)
            return True
        if t in ("notes clear", "notes saaf karo", "notes delete"):
            self.save_json("affi_notes.json", [])
            self._t12("Saari notes mita di.")
            return True
        if t in ("speed test", "internet speed", "net speed", "speed check"):
            self._t12("Speed test ho raha hai, 10 second...")
            threading.Thread(target=self.speed_test, daemon=True).start()
            return True
        if t in ("phone info", "device info", "mobile info", "phone details"):
            self.phone_info()
            return True
        if t.startswith("convert "):
            self.convert(t[8:])
            return True
        for w in ("umar ", "age ", "meri umar "):
            if t.startswith(w):
                self.age_calc(t[len(w):])
                return True
        if t in ("toss", "coin", "sikka", "coin toss", "toss karo"):
            r = random.choice(["Head", "Tail"])
            self._t12("Toss: " + r, r + " aaya!")
            return True
        if t in ("dice", "dice roll", "paasa", "ludo dice"):
            r = random.randint(1, 6)
            self._t12("Dice: %d" % r, "%d aaya!" % r)
            return True
        if t.startswith("random"):
            nums = [int(x) for x in re.findall(r"\d+", t)]
            a, b = (nums[0], nums[1]) if len(nums) >= 2 else (1, nums[0] if nums else 100)
            r = random.randint(min(a, b), max(a, b))
            self._t12("Random (%d-%d): %d" % (min(a, b), max(a, b), r), str(r))
            return True
        return False

    # ---------------- tools menu ----------------
    def tools_menu(self):
        sheet = ModalView(size_hint=(0.95, 0.88), background_color=(0, 0, 0, 0.7),
                          background="")
        box = Card(orientation="vertical", radius=22, fill=SHEET,
                   padding=(dp(14), dp(12)), spacing=dp(8))
        box.add_widget(make_label("AFFI Tools", 22, TEXT, bold=True, height=34))
        box.add_widget(make_label("Built by Aftab", 13, MUTED, height=22))
        sv = ScrollView()
        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for label, cmd in TOOL_LIST:
            b = PillButton(label, size_hint_y=None, height=dp(54))

            def go(_b, cmd=cmd):
                sheet.dismiss()
                Clock.schedule_once(lambda dt: self.run_command(cmd), 0.2)
            b.bind(on_release=go)
            grid.add_widget(b)
        sv.add_widget(grid)
        box.add_widget(sv)
        close = PillButton("Close", size_hint_y=None, height=dp(50))
        close.bind(on_release=lambda *a: sheet.dismiss())
        box.add_widget(close)
        sheet.add_widget(box)
        sheet.open()

    def _ask_text(self, title, hint, on_ok):
        sheet = ModalView(size_hint=(0.92, 0.4), background_color=(0, 0, 0, 0.7),
                          background="")
        box = Card(orientation="vertical", radius=22, fill=SHEET,
                   padding=(dp(14), dp(12)), spacing=dp(8))
        box.add_widget(make_label(title, 19, TEXT, bold=True, height=30))
        ti = TextInput(hint_text=hint, font_size=sp(16),
                       background_color=(0.02, 0.03, 0.06, 1),
                       foreground_color=TEXT, hint_text_color=MUTED)
        box.add_widget(ti)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        ok = PillButton("Banao")

        def do(*a):
            s = ti.text.strip()
            sheet.dismiss()
            if s:
                on_ok(s)
        ok.bind(on_release=do)
        cancel = PillButton("Close")
        cancel.bind(on_release=lambda *a: sheet.dismiss())
        row.add_widget(ok)
        row.add_widget(cancel)
        box.add_widget(row)
        sheet.add_widget(box)
        sheet.open()

    # ---------------- photo -> text (uses AFFI's AI) ----------------
    def _img_pick(self, why):
        if not ANDROID:
            self._t12("Ye sirf phone par chalta hai.")
            return
        self._img_why = why
        try:
            from android import activity
            if not getattr(self, "_img12_bound", False):
                activity.bind(on_activity_result=self._img12_result)
                self._img12_bound = True
            it = Intent(Intent.ACTION_GET_CONTENT)
            it.setType("image/*")
            it.addCategory(Intent.CATEGORY_OPENABLE)
            PythonActivity.mActivity.startActivityForResult(it, IMG_REQ)
            self._t12("Photo chuniye...", "Photo chuniye.")
        except Exception as e:
            self._t12("Gallery nahi khuli: " + str(e)[:60])

    def _img12_result(self, request_code, result_code, data):
        if request_code != IMG_REQ or result_code != -1 or data is None:
            return
        try:
            path = self._save_picture(data.getData())
        except Exception as e:
            self._t12("Photo nahi lagi: " + str(e)[:60])
            return

        def go(dt):
            self.pending_image = path
            self.ask_ai("Is tasveer mein jo bhi likha hai woh bilkul waisa hi likh do, "
                        "usi zabaan mein. Sirf likha hua text do, aur kuch nahi.")
        Clock.schedule_once(go, 0.3)

    # ---------------- AI picture (free Pollinations service, no key) ----------------
    def image_create(self, idea):
        self._t12("Tasveer ban rahi hai, 20-30 second...", "Tasveer bana rahi hoon.")
        threading.Thread(target=self._image_worker, args=(idea,), daemon=True).start()

    def _image_worker(self, idea):
        try:
            url = ("https://image.pollinations.ai/prompt/%s?width=1024&height=1024&nologo=true"
                   % urllib.parse.quote(idea))
            try:
                import certifi
                ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:
                ctx = ssl.create_default_context()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 AFFI"})
            with urllib.request.urlopen(req, timeout=90, context=ctx) as r:
                data = r.read()
            if len(data) < 2000:
                raise Exception("tasveer nahi aayi")
            uri = self._save_bytes_picture(data, "AFFI_art")
            self._t12("Tasveer ban gayi - Pictures/AFFI mein.", "Tasveer ban gayi, gallery dekhein.")
            self._view_image(uri)
        except Exception as e:
            self._t12("Tasveer nahi bani: " + str(e)[:60], "Tasveer nahi ban saki.")
        finally:
            self._detach12()

    def _save_bytes_picture(self, data, base):
        ContentValues = autoclass("android.content.ContentValues")
        MediaColumns = autoclass("android.provider.MediaStore$MediaColumns")
        Media = autoclass("android.provider.MediaStore$Images$Media")
        res = PythonActivity.mActivity.getContentResolver()
        cv = ContentValues()
        cv.put(MediaColumns.DISPLAY_NAME, "%s_%s.jpg" % (base, time.strftime("%Y%m%d_%H%M%S")))
        cv.put(MediaColumns.MIME_TYPE, "image/jpeg")
        cv.put(MediaColumns.RELATIVE_PATH, "Pictures/AFFI")
        uri = res.insert(Media.EXTERNAL_CONTENT_URI, cv)
        out = res.openOutputStream(uri)
        out.write(data)
        out.close()
        return uri

    def _view_image(self, uri):
        def go(dt):
            try:
                it = Intent(Intent.ACTION_VIEW)
                it.setDataAndType(uri, "image/*")
                it.addFlags(1 | 0x10000000)
                PythonActivity.mActivity.startActivity(it)
            except Exception:
                pass
        Clock.schedule_once(go, 1.0)

    # ---------------- text card ----------------
    def text_card(self, words):
        if not ANDROID:
            self._t12("Ye sirf phone par chalta hai.")
            return
        Bitmap = autoclass("android.graphics.Bitmap")
        Config = autoclass("android.graphics.Bitmap$Config")
        Canvas = autoclass("android.graphics.Canvas")
        Paint = autoclass("android.graphics.Paint")
        LinearGradient = autoclass("android.graphics.LinearGradient")
        TileMode = autoclass("android.graphics.Shader$TileMode")
        Typeface = autoclass("android.graphics.Typeface")
        CompressFormat = autoclass("android.graphics.Bitmap$CompressFormat")
        Color_ = autoclass("android.graphics.Color")
        W = H = 1080
        bmp = Bitmap.createBitmap(W, H, Config.ARGB_8888)
        c = Canvas(bmp)
        styles = [("#0F2027", "#2C5364"), ("#41295A", "#2F0743"), ("#0B486B", "#F56217"),
                  ("#000000", "#0F9B0F"), ("#8E2DE2", "#4A00E0"), ("#CB356B", "#BD3F32")]
        a, b = random.choice(styles)
        bg = Paint()
        bg.setShader(LinearGradient(0.0, 0.0, float(W), float(H), Color_.parseColor(a),
                                    Color_.parseColor(b), TileMode.CLAMP))
        c.drawRect(0.0, 0.0, float(W), float(H), bg)
        p = Paint(1)                                  # anti-alias
        p.setColor(-1)
        p.setTypeface(Typeface.create(Typeface.DEFAULT, 1))
        size = 84 if len(words) < 60 else (64 if len(words) < 140 else 48)
        p.setTextSize(float(size))
        p.setTextAlign(autoclass("android.graphics.Paint$Align").CENTER)
        lines, cur = [], ""
        for w in words.split():
            test = (cur + " " + w).strip()
            if p.measureText(test) > W - 160 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            lines.append(cur)
        lines = lines[:12]
        step = size * 1.35
        y = H / 2.0 - (len(lines) - 1) * step / 2.0 + size / 3.0
        for ln in lines:
            c.drawText(ln, W / 2.0, y, p)
            y += step
        small = Paint(1)
        small.setColor(Color_.parseColor("#CCFFFFFF"))
        small.setTextSize(30.0)
        small.setTextAlign(autoclass("android.graphics.Paint$Align").CENTER)
        c.drawText("AFFI  -  built by Aftab", W / 2.0, H - 60.0, small)
        ContentValues = autoclass("android.content.ContentValues")
        MediaColumns = autoclass("android.provider.MediaStore$MediaColumns")
        Media = autoclass("android.provider.MediaStore$Images$Media")
        res = PythonActivity.mActivity.getContentResolver()
        cv = ContentValues()
        cv.put(MediaColumns.DISPLAY_NAME, "AFFI_card_%s.jpg" % time.strftime("%Y%m%d_%H%M%S"))
        cv.put(MediaColumns.MIME_TYPE, "image/jpeg")
        cv.put(MediaColumns.RELATIVE_PATH, "Pictures/AFFI")
        uri = res.insert(Media.EXTERNAL_CONTENT_URI, cv)
        out = res.openOutputStream(uri)
        bmp.compress(CompressFormat.JPEG, 92, out)
        out.close()
        bmp.recycle()
        self._t12("Card ban gaya - Pictures/AFFI mein.", "Card ban gaya.")
        self._view_image(uri)

    # ---------------- speed test ----------------
    def speed_test(self):
        try:
            try:
                import certifi
                ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:
                ctx = ssl.create_default_context()
            t0 = time.time()
            req = urllib.request.Request("https://speed.cloudflare.com/__down?bytes=0",
                                         headers={"User-Agent": "AFFI"})
            urllib.request.urlopen(req, timeout=10, context=ctx).read()
            ping = (time.time() - t0) * 1000
            req = urllib.request.Request("https://speed.cloudflare.com/__down?bytes=25000000",
                                         headers={"User-Agent": "AFFI"})
            got = 0
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                while time.time() - t0 < 10:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    got += len(chunk)
            secs = max(0.1, time.time() - t0)
            mbps = got * 8 / secs / 1e6
            verdict = "bohat tez" if mbps > 30 else ("acha" if mbps > 8 else
                                                     ("theek" if mbps > 2 else "slow"))
            self._t12("Speed: %.1f Mbps (%s)\nPing: %d ms" % (mbps, verdict, ping),
                      "Internet speed %.0f MB per second, %s." % (mbps, verdict))
        except Exception as e:
            self._t12("Speed test nahi hua: " + str(e)[:60], "Internet ka masla hai.")
        finally:
            self._detach12()

    # ---------------- phone info ----------------
    def phone_info(self):
        if not ANDROID:
            self._t12("Ye sirf phone par chalta hai.")
            return
        Build = autoclass("android.os.Build")
        Version = autoclass("android.os.Build$VERSION")
        StatFs = autoclass("android.os.StatFs")
        Env = autoclass("android.os.Environment")
        lines = ["Phone: %s %s" % (Build.MANUFACTURER, Build.MODEL),
                 "Android: %s (SDK %d)" % (Version.RELEASE, Version.SDK_INT)]
        try:
            st = StatFs(Env.getDataDirectory().getPath())
            free = st.getAvailableBytes() / 1e9
            total = st.getTotalBytes() / 1e9
            lines.append("Storage: %.1f GB khaali / %.0f GB" % (free, total))
        except Exception:
            pass
        try:
            am = PythonActivity.mActivity.getSystemService("activity")
            mi = autoclass("android.app.ActivityManager$MemoryInfo")()
            am.getMemoryInfo(mi)
            lines.append("RAM: %.1f GB khaali / %.1f GB" % (mi.availMem / 1e9, mi.totalMem / 1e9))
        except Exception:
            pass
        try:
            lines.append("Battery: %s%%" % self.battery_pct)
        except Exception:
            pass
        msg = "\n".join(lines)
        self._t12(msg, lines[0] + ". " + (lines[2] if len(lines) > 2 else ""))

    # ---------------- converter ----------------
    def convert(self, q):
        m = re.match(r"\s*([\d.]+)\s*([a-z]+)\s*(?:to|se|mein|me|in)\s*([a-z]+)", q)
        if not m:
            self._t12("Aise likhein: convert 5 km to mile")
            return
        val = float(m.group(1))
        a = UNIT_ALIASES.get(m.group(2), m.group(2))
        b = UNIT_ALIASES.get(m.group(3), m.group(3))
        if (a, b) == ("c", "f"):
            out = val * 9 / 5 + 32
        elif (a, b) == ("f", "c"):
            out = (val - 32) * 5 / 9
        elif (a, b) in CONVERT:
            out = val * CONVERT[(a, b)]
        else:
            self._t12("Ye unit abhi nahi aata: %s se %s" % (a, b))
            return
        s = "%s %s = %s %s" % (fmt_num(val), a, fmt_num(round(out, 3)), b)
        self._t12(s, s)

    # ---------------- age ----------------
    def age_calc(self, q):
        nums = [int(x) for x in re.findall(r"\d+", q)]
        if len(nums) < 3:
            self._t12("Aise likhein: umar 15-08-1998")
            return
        d, mth, y = nums[0], nums[1], nums[2]
        if y < 100:
            y += 1900 if y > 30 else 2000
        born = datetime.date(y, mth, d)
        today = datetime.date.today()
        years = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        last = born.replace(year=born.year + years)
        days = (today - last).days
        try:
            nxt = born.replace(year=today.year)
        except ValueError:
            nxt = datetime.date(today.year, 3, 1)
        if nxt < today:
            nxt = nxt.replace(year=today.year + 1)
        left = (nxt - today).days
        self._t12("Umar: %d saal %d din\nAgli salgirah: %d din baad" % (years, days, left),
                  "Aap ki umar %d saal hai. Salgirah %d din baad." % (years, left))

    def _detach12(self):
        try:
            from jnius import detach
            detach()
        except Exception:
            pass
