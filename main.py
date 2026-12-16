
    
    from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

translations = {
    "en": {
        "welcome": "Welcome to Affi",
        "btn":: "Switch to Hindi"
    },
    "hi": {
        "welcome": "Affi mein Khush Amdeed",
        "btn": "English mein Badlein"
    }
}

class MyApp(App):
    def build(self):
        self.current_lang = "en"
        self.layout = BoxLayout(orientation='vertical')

        self.label = Label(text=translations[self.current_lang]["welcome"])
        self.btn = Button(text=translations[self.current_lang]["btn"])
        self.btn.bind(on_release=self.toggle_lang)

        self.mic_btn = Button(text='Mic')
        self.mic_btn.bind(on_release=self.start_listening)

        self.layout.add_widget(self.label)
        self.layout.add_widget(self.btn)
        self.layout.add_widget(self.mic_btn)
        return self.layout

    def toggle_lang(self, instance):
        if self.current_lang == "en":
            self.current_lang = "hi"
        else:
            self.current_lang = "en"

        self.label.text = translations[self.current_lang]["welcome"]
        10-25%. Some users still report getting ads on YouTube despite paying for Premium.

There isn't a single official statement acknowledging a widespread issue, but reports suggest ad-blockers or browser extensions might be conflicting. The most effective solution is often disabling those blockers or using a different browser.

