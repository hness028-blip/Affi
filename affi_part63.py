# AFFI - part of the AFFI assistant app. Do not run this file directly;
# main.py starts the app (it loads this file by itself).
# This part: MONEY CALC tool (replaces the earbuds tool)
#   Screen with 3 boxes (Amount, Percent / rate, Number) and buttons:
#     EMI (loan monthly payment: amount, yearly % rate, months)
#     Percent (X% of amount, amount + X%, amount - X%)
#     Profit (cost = Amount, selling price = Number -> profit and profit %)
#     Split (bill = Amount, people = Number, optional tip % = Percent)
#   Voice: "money calc", "emi nikalo", "bill split", "percent nikalo".
#   Pure Python, no permissions - cannot crash the app (every step is guarded).
import re

from affi_base import *  # noqa
from affi_widgets import *  # noqa
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput

try:
    import affi_part12 as _p12
    _t = ("Money Calc", "money calc")
    if _t not in _p12.TOOL_LIST:
        _p12.TOOL_LIST.append(_t)
except Exception:
    pass


def _num(txt, default=None):
    try:
        return float(re.sub(r"[^0-9.]", "", txt or "") or "nan")
    except Exception:
        return default


def _fmt(x):
    try:
        return "{:,.2f}".format(x).rstrip("0").rstrip(".")
    except Exception:
        return str(x)


class AppPart63:

    def on_start(self):
        r = super().on_start()
        from kivy.clock import Clock
        Clock.schedule_once(lambda dt: self._p63_dedupe(), 4)
        return r

    def _p63_dedupe(self):
        """The ring showed LISTENING twice: hide the small status line while it repeats the big one."""
        try:
            lbl = self.status_lbl
            fix = lambda inst, val: setattr(inst, "opacity", 0 if "LISTENING" in (val or "") else 1)
            lbl.bind(text=fix)
            fix(lbl, lbl.text)
        except Exception:
            pass

    def money_calc(self):
        try:
            v = ModalView(size_hint=(0.94, None), height=dp(560), background_color=(0, 0, 0, 0.75),
                          background="")
            box = Card(orientation="vertical", radius=22, fill=SHEET, padding=dp(14), spacing=dp(8))
            box.add_widget(make_label("Money Calc", 20, TEXT, bold=True, halign="center", height=34))
            fields = []
            for hint in ("Amount (jaise 500000)", "Percent / yearly rate (jaise 12)",
                         "Number (months / log / sale price)"):
                t = TextInput(hint_text=hint, multiline=False, input_filter="float", font_size=sp(17),
                              size_hint_y=None, height=dp(48), write_tab=False)
                fields.append(t)
                box.add_widget(t)
            res = make_label("Upar likh kar button dabayein.", 16, CYAN, halign="center")
            res.size_hint_y = 1

            def val(i):
                return _num(fields[i].text)

            def show(txt):
                res.text = txt

            def emi(*a):
                p, r, n = val(0), val(1), val(2)
                if not p or r is None or not n:
                    return show("EMI: Amount, yearly rate % aur months likhein.")
                m = r / 12.0 / 100.0
                e = p / n if m == 0 else p * m * (1 + m) ** n / ((1 + m) ** n - 1)
                show("Mahana kisht: %s\nKul wapsi: %s\nSood: %s" % (_fmt(e), _fmt(e * n), _fmt(e * n - p)))

            def pct(*a):
                p, r = val(0), val(1)
                if p is None or r is None:
                    return show("Percent: Amount aur Percent likhein.")
                show("%s%% of %s = %s\nAmount + %s%% = %s\nAmount - %s%% = %s" % (
                    _fmt(r), _fmt(p), _fmt(p * r / 100), _fmt(r), _fmt(p * (1 + r / 100)),
                    _fmt(r), _fmt(p * (1 - r / 100))))

            def profit(*a):
                c, s = val(0), val(2)
                if not c or s is None:
                    return show("Profit: Amount = kharid, Number = bechne ki qeemat.")
                d = s - c
                show("%s: %s\nPercent: %s%%" % ("Munafa" if d >= 0 else "Nuqsaan", _fmt(abs(d)),
                                                _fmt(abs(d) / c * 100)))

            def split(*a):
                b, n, tip = val(0), val(2), val(1) or 0
                if not b or not n:
                    return show("Split: Amount = bill, Number = kitne log, Percent = tip (optional).")
                tot = b * (1 + tip / 100.0)
                show("Kul bill: %s\nHar ek ka hissa: %s" % (_fmt(tot), _fmt(tot / n)))

            row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
            for name, fn in (("EMI", emi), ("Percent", pct), ("Profit", profit), ("Split", split)):
                b = PillButton(name)
                b.bind(on_release=fn)
                row.add_widget(b)
            box.add_widget(row)
            box.add_widget(res)
            close = PillButton("Close", size_hint_y=None, height=dp(48))
            close.bind(on_release=lambda *a: v.dismiss())
            box.add_widget(close)
            v.add_widget(box)
            v.open()
        except Exception as e:
            try:
                self.say("Money Calc error: %s" % str(e)[:100])
            except Exception:
                pass

    def run_command(self, text, original=None):
        t = " ".join((text or "").lower().strip(" .!?").split())
        if t in ("money calc", "money calculator", "emi", "emi nikalo", "emi calculator", "bill split",
                 "bill baanto", "percent nikalo", "profit nikalo", "paisa calculator"):
            self.money_calc()
            return None
        return super().run_command(text, original)
