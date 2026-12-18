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

READ_SCREEN = {
    "name": "read_screen",
    "description": ("YOU CAN SEE HIS SCREEN: returns all the text that is on his phone screen right now "
                    "(story, post, message, article, comments, any app). Call it whenever he says read this, "
                    "ye kya likha hai, story sunao, screen parho, ispe kya hai, explain this. Then read it out "
                    "or explain it in his language. Never say you can't see the screen."),
    "parameters": {"type": "OBJECT", "properties": {}},
}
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

    def _p31_tool(self, raw):
        try:
            c = json.loads(raw)
        except Exception:
            return super()._p31_tool(raw)
        if c.get("name") != "read_screen":
            return super()._p31_tool(raw)
        res = self._p70_screen()
        try:
            self._live().sendToolResult(str(c.get("id", "")), "read_screen", res)
        except Exception:
            pass
        return None

    def _p31_system(self):
        s = super()._p31_system()
        return s + (" IMPORTANT: to do a job on the phone you must really CALL the phone_action or "
                    "affi_tool function, and to see his screen call read_screen. Never write or say tool names, tags or code like "
                    "<phone_action ...> as text, and never say an app is open unless you called the tool.")

    def _p31_poll(self):
        r = super()._p31_poll()
        try:
            self._p70_catch()
        except Exception:
            pass
        return r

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
                try:
                    self._live().sendText("(screen) " + self._p70_screen())
                except Exception:
                    pass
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
