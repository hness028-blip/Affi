# AFFI part 36 - MYRA-style home screen: big ring + big name, small extras,
# bottom bar  Home | Scan | (big MIC = Gemini call) | Memories | Chat
from affi_base import *  # noqa
from affi_widgets import *  # noqa
from kivy.uix.behaviors import ButtonBehavior


class NavItem(ButtonBehavior, BoxLayout):
    def __init__(self, text, active=False, **kw):
        super().__init__(orientation="vertical", **kw)
        col = (*CYAN, 1) if active else MUTED
        self.lbl = make_label(text, 12, col, halign="center")
        self.add_widget(self.lbl)


class AppPart36:

    def build_main(self):
        root = super().build_main()
        try:
            self._p36_reshape(root)
        except Exception as e:
            try:
                write_crash("p36 home: %s" % e)
            except Exception:
                pass
        return root

    def _p36_reshape(self, root):
        # smaller top bar and smaller helper rows -> the ring gets the space
        top = root.children[-1]
        top.height = dp(40)
        ans_box = self.heard_lbl.parent.parent
        ans_box.height = dp(84)
        grid = self.health_card.parent
        grid.height = dp(66)
        # the name inside the ring: BIG
        core = self.ring.parent
        for w in core.walk():
            try:
                if isinstance(w, Label) and "AFFI" in (w.text or "") and w.markup:
                    w.font_size = sp(56)
            except Exception:
                pass
        try:
            self.name_lbl.font_size = sp(28)
        except Exception:
            pass
        # bottom bar
        bottom = self.mic_btn.parent
        bottom.height = dp(96)
        bottom.clear_widgets()
        row = BoxLayout(size_hint=(1, None), height=dp(54), pos_hint={"x": 0, "y": 0})
        items = (("Home", True, lambda: None),
                 ("Scan", False, lambda: self.run_command("scan text")),
                 None,
                 ("Memories", False, lambda: self.run_command("kya yaad hai")),
                 ("Chat", False, lambda: self.open_chat()))
        for it in items:
            if it is None:
                row.add_widget(Widget(size_hint_x=1.3))
                continue
            n = NavItem(it[0], it[1])
            n.bind(on_release=lambda b, f=it[2]: f())
            row.add_widget(n)
        bottom.add_widget(row)
        self.mic_btn.size = (dp(84), dp(84))
        self.mic_btn.pos_hint = {"center_x": 0.5, "y": 0.0}
        bottom.add_widget(self.mic_btn)
