# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: Gemini Live sometimes SAYS/WRITES the tool call as text, like
#   "<phone_action a=open_app name=Brave> open kar diya", instead of really calling the tool,
#   so nothing opened. Here every such text tag is caught, run for real (open/close app,
#   call, message, ...) and removed from the screen. Live is also told never to do that.
import re
import time

TAG_RE = re.compile(r"<\s*/?\s*(phone_action|affi_tool)\b([^<>]*)>?", re.I)
ARG_RE = re.compile(r"(\w+)\s*[=:]\s*(\"[^\"]*\"|'[^']*'|.*?)(?=\s+\w+\s*[=:]|\s*$)")


def _args(body):
    out = {}
    for k, v in ARG_RE.findall(body.strip().strip("/").strip()):
        v = v.strip().strip(",").strip().strip("\"'").strip()
        if v:
            out[k.lower()] = v
    return out


class AppPart70:

    def _p31_system(self):
        s = super()._p31_system()
        return s + (" IMPORTANT: to do a job on the phone you must really CALL the phone_action or "
                    "affi_tool function. Never write or say tool names, tags or code like "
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
            if args and key not in done:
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
            if kind == "phone_action":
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
