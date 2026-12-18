# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: Gemini Live sometimes SAYS/WRITES the tool call as text, like
#   "<phone_action a=open_app name=Brave> open kar diya", instead of really calling the tool,
#   so nothing opened. Here every such text tag is caught, run for real (open/close app,
#   call, message, ...) and removed from the screen. Live is also told never to do that.
import json
import re
import time

from affi_base import *  # noqa
from kivy.clock import Clock

READ_SCREEN = {
    "name": "read_screen",
    "description": ("YOU CAN SEE HIS SCREEN: sends you a picture of his screen plus all the text that is on his phone screen right now "
                    "(story, post, message, article, comments, any app). Call it whenever he says read this, "
                    "ye kya likha hai, story sunao, screen parho, ispe kya hai, explain this. Then read it out "
                    "or explain it in his language. Never say you can't see the screen."),
    "parameters": {"type": "OBJECT", "properties": {
        "why": {"type": "STRING", "description": "what he wants to know about the screen (optional)"}}},
}

# what he said (Live's transcript of his voice, any script) -> do it in the app itself
SCREEN_RE = re.compile(
    r"\b(screen|scren|story|stori|isko|isay|ise|is pe|ispe|is par|post|message|likha)\b.{0,30}"
    r"(parho|padho|parh|padh|parhna|padhna|sunao|suna do|read|batao|samjhao|kya likha|kya hai)|"
    r"\b(ye|yeh)\b.{0,20}(parho|padho|parh|padh|sunao|suna do|read|kya likha)|"
    r"kya likha|read (this|it|the screen|screen)|"
    r"(स्क्रीन|स्टोरी|इसको|इसे|लिखा).{0,30}(पढ़|पढ|सुना|बता|समझा|लिखा)|(ये|यह).{0,20}(पढ़|पढ|सुना|लिखा)|"
    r"(اسکرین|سکرین|سٹوری|اسٹوری|اسے|لکھا).{0,30}(پڑھ|سنا|بتا|سمجھا|لکھا)|یہ.{0,20}(پڑھ|سنا|لکھا)", re.I)
SEARCH_RE = re.compile(
    r"\b(search|serch|sarch|dhoondo|dhundo|dhoond|dhund|talash|google|gugal|youtube|you tube|yutub)\b|"
    r"सर्च|ढूंढ|ढूँढ|गूगल|यूट्यूब|سرچ|ڈھونڈ|تلاش|گوگل|یوٹیوب", re.I)
SEARCH_FILL = re.compile(
    r"\b(affi|shutup|please|plz|zara|mujhe|mere liye|ke liye|ki|ka|ke|ko|pe|par|per|mein|main|me|"
    r"search|serch|sarch|karo|kar do|kardo|kr do|karna|kijiye|dhoondo|dhundo|dhoond|dhund|talash|"
    r"google|gugal|youtube|you tube|yutub|on|open|kholo|khol do|chalao|lagao|video|videos)\b|"
    r"सर्च|करो|कर दो|ढूंढो|ढूँढो|गूगल|यूट्यूब|पर|पे|में|की|का|के|سرچ|کرو|کر دو|ڈھونڈو|گوگل|یوٹیوب|پر|میں|کی|کا|کے",
    re.I)
# word-by-word cleaning (regex \b fails on Hindi/Urdu letters, so "क्रोम ओपन कर तो" stayed in the search)
FILL_WORDS = set("""
affi shutup please plz zara mujhe mere liye ke ki ka ko pe par per mein main me mai to tou tu o oh ok acha achha
search serch sarch karo kar kr do kardo krdo karna kijiye kariye dhoondo dhundo dhoond dhund talash
google gugal youtube yutub on open opan kholo khol khulo chalao lagao video videos chrome crome krom krome
browser brave firefox app aur phir fir jao jaake ja ke bata batao dikhao dekho
सर्च करो कर दो ढूंढो ढूँढो गूगल यूट्यूब पर पे में की का के को तो ओ ओपन खोलो खोल क्रोम ब्राउज़र ब्राउजर और फिर ज़रा जरा मुझे बताओ दिखाओ
سرچ کرو کر دو ڈھونڈو گوگل یوٹیوب پر پہ میں کی کا کے کو تو او اوپن کھولو کھول کروم براؤزر اور پھر ذرا مجھے بتاؤ دکھاؤ
""".split())


def _clean_q(h):
    out = []
    for w in h.split():
        t = w.strip(" .,!?۔،\"'()").lower()
        if not t or t in FILL_WORDS or t.endswith("\u094d") or (len(t) == 1 and not t.isdigit()) \
                or (len(t) <= 2 and not t.isascii() and not t.isdigit()):
            continue
        out.append(w.strip(" .,!?۔،"))
    q = " ".join(out)
    q = " ".join(SEARCH_FILL.sub(" ", q).split()) if re.fullmatch(r"[A-Za-z0-9 ]*", q) else q
    return q.strip(" .,!?۔")


try:
    import affi_part31 as _p31
    _fd = _p31.TOOLS[0]["functionDeclarations"]
    if not any(f.get("name") == "read_screen" for f in _fd):
        _fd.append(READ_SCREEN)
except Exception:
    pass

TAG_RE = re.compile(r"<\s*/?\s*(phone_action|affi_tool|read_screen)\b([^<>]*)>?", re.I)
ARG_RE = re.compile(r"(\w+)\s*[=:]\s*(\"[^\"]*\"|'[^']*'|.*?)(?=\s+\w+\s*[=:]|\s*$)")


def _args(body):
    out = {}
    for k, v in ARG_RE.findall(body.strip().strip("/").strip()):
        v = v.strip().strip(",").strip().strip("\"'").strip()
        if v:
            out[k.lower()] = v
    return out


class AppPart70:

    def _p70_screen(self):
        try:
            A = autoclass("org.affi.access.AffiAccess")
            if not A.isOn():
                return ("Accessibility is OFF, so the screen can't be read. Tell him: open Settings > "
                        "Accessibility > ShutUp and turn it on.")
            T = autoclass("org.affi.access.AffiText")
            if T.blocked():
                return "This is a banking/password app - its screen is private, don't read it."
            txt = str(T.allText() or "") or str(A.screenText() or "")
            return ("SCREEN TEXT:\n" + txt[:6000]) if txt.strip() else "The screen has no readable text right now."
        except Exception as e:
            return "could not read the screen: %s" % e

    def _p70_see(self, question):
        """Picture of the screen + its text go to Gemini so she really SEES it."""
        L = self._live()
        if time.time() - getattr(self, "_p70_seen_at", 0) < 4:
            return                                   # already sent one just now
        self._p70_seen_at = time.time()
        txt = self._p70_screen()
        try:
            S = autoclass("org.affi.access.AffiShot")
            S.take()
        except Exception as e:
            S = None
            self._p70_note("screen picture: %s" % e)
        t0 = time.time()

        def wait(dt):
            st = str(S.state()) if S is not None else "error"
            if st == "busy" and time.time() - t0 < 3:
                return Clock.schedule_once(wait, 0.15)
            msg = question + "\n" + txt
            if st == "ok":
                try:
                    L.sendImage(str(S.b64()), "[The picture just sent is his phone screen right now. " + msg + "]")
                    return
                except Exception as e:
                    self._p70_note("screen picture send: %s" % e)
            elif S is not None:
                self._p70_note("screen picture: " + str(S.error()))
            self._p70_send(L, "[" + msg + "]")
        Clock.schedule_once(wait, 0.2)

    def _p70_note(self, t):
        try:
            self.heard_lbl.text = "> " + t
        except Exception:
            pass

    def _p31_tool(self, raw):
        try:
            c = json.loads(raw)
        except Exception:
            return super()._p31_tool(raw)
        if c.get("name") != "read_screen":
            return super()._p31_tool(raw)
        try:
            self._live().sendToolResult(str(c.get("id", "")), "read_screen",
                                        "A picture of his screen and its text are being sent to you now - "
                                        "look at it and answer him.")
        except Exception:
            pass
        Clock.schedule_once(lambda dt: self._p70_see("Look at it and answer what he asked, in his language."), 0.1)
        return None

    def _p31_system(self):
        s = super()._p31_system()
        return s + (" IMPORTANT: to do a job on the phone you must really CALL the phone_action or "
                    "affi_tool function, and to see his screen call read_screen. Never write or say tool names, tags or code like "
                    "<phone_action ...> as text, and never say an app is open unless you called the tool."
                    " IF YOU DID NOT UNDERSTAND what he said, or heard only part of it, never stay quiet and never "
                    "guess: ask him right away in his language, like 'Maaf kijiye, kya bola? Dobara boliye', then "
                    "keep listening. THINK LIKE A REAL HUMAN FRIEND: understand what he means, not only his exact "
                    "words; use the earlier talk and his screen to fill gaps; if something is unclear ask one short "
                    "question; be warm, natural and honest, admit when you are not sure, and keep the talk going.")

    def _p31_poll(self):
        r = super()._p31_poll()
        try:
            self._p70_catch()
        except Exception:
            pass
        try:
            self._p70_heard_check()
        except Exception:
            pass
        try:
            self._p70_missed()
        except Exception:
            pass
        return r

    # ---- his finished sentence: screen / search done by the app itself ----
    def _p70_heard_check(self):
        h = (getattr(self, "_p31_heard", "") or "").strip()
        now = time.time()
        if h != getattr(self, "_p70_h", ""):
            self._p70_h, self._p70_h_at = h, now
            return
        if not h or getattr(self, "_p70_h_done", "") == h or now - getattr(self, "_p70_h_at", now) < 0.9:
            return
        self._p70_h_done = h
        L = self._live()
        if SCREEN_RE.search(h):
            Clock.schedule_once(lambda dt: self._p70_see(
                "He asked about his screen: describe/read what you see (story, picture, post, text) "
                "or answer his question about it, in his language, now. Do not call read_screen again."))
            return
        if SEARCH_RE.search(h):
            q = _clean_q(h)
            if len(q) >= 2:
                yt = bool(re.search(r"youtube|you tube|yutub|यूट्यूब|یوٹیوب|video", h, re.I))
                self._p70_run("phone_action", {"a": "youtube" if yt else "search", "q": q})
                self._p70_send(L, "[%s search for '%s' is already open on his phone. Do NOT call a tool for it, "
                                  "just tell him in one short line.]" % ("YouTube" if yt else "Google", q))

    def _p70_send(self, L, text):
        try:
            if L is not None:
                L.sendText(text)
        except Exception:
            pass

    # ---- he talked but nothing was understood: she asks him to repeat ----
    def _p70_missed(self):
        L = self._live()
        if L is None or str(L.state()) != "live":
            return
        now = time.time()
        lvl = int(L.level())
        if lvl > 900:
            self._p70_loud = getattr(self, "_p70_loud", 0) + 1
            self._p70_loud_at = now
            if self._p70_loud == 4:                       # ~0.8 s of real talking started
                self._p70_mark = (getattr(self, "_p31_heard", ""), getattr(self, "_p31_said", ""))
            return
        loud, at = getattr(self, "_p70_loud", 0), getattr(self, "_p70_loud_at", 0)
        if loud < 4 or now - at < 3.5:
            if loud and loud < 4 and now - at > 1:
                self._p70_loud = 0
            return
        self._p70_loud = 0
        mark = getattr(self, "_p70_mark", ("", ""))
        if (getattr(self, "_p31_heard", ""), getattr(self, "_p31_said", "")) == mark \
                and now - getattr(self, "_p70_ask_at", 0) > 15:
            self._p70_ask_at = now
            self._p70_send(L, "[He just spoke but you did not catch it. Ask him in his language, short and "
                              "friendly, to say it again (e.g. 'Kya bola? Dobara boliye'), then listen.]")

    def _p70_catch(self):
        said = getattr(self, "_p31_said", "") or ""
        if "<" not in said:
            return
        done = getattr(self, "_p70_done", None)
        if done is None:
            done = self._p70_done = {}
        now = time.time()
        for k in [k for k, t in done.items() if now - t > 20]:
            del done[k]
        changed = False
        for m in list(TAG_RE.finditer(said)):
            kind, body = m.group(1).lower(), m.group(2) or ""
            args = _args(body)
            key = kind + "|" + repr(sorted(args.items()))
            if (args or kind == "read_screen") and key not in done:
                done[key] = now
                self._p70_run(kind, args)
            changed = True
        if changed:
            clean = " ".join(TAG_RE.sub(" ", said).split())
            self._p31_said = clean
            try:
                self.heard_lbl.text = "Suna (Live): %s\n> %s" % (
                    (getattr(self, "_p31_heard", "") or "").strip(), clean)
            except Exception:
                pass

    def _p70_run(self, kind, args):
        spoken = self.__dict__.get("say")
        self.say = lambda *a, **k: None          # Live already talks; no second voice
        try:
            if kind == "read_screen":
                Clock.schedule_once(lambda dt: self._p70_see("Look at it and answer what he asked, in his language."))
            elif kind == "phone_action":
                self.do_action(args)
            else:
                cmd = args.get("command") or args.get("cmd") or " ".join(args.values())
                self.run_command(cmd, cmd)
        except Exception:
            pass
        finally:
            if spoken is not None:
                self.say = spoken
            else:
                try:
                    del self.say
                except Exception:
                    pass
