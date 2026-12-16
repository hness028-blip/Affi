from kivy.app import App
from kivy.uix.button import Button

class MyApp(App):
    def build(self):
        return Button(text="Hello")
from kivy.app import App
from kivy.uix.button import Button

translations = {
    'en': 'Hello',
    'hi': 'namaste'
}

class MyApp(App):
    lang = 'en'  # Toggle between 'en' and 'hi'

    def build(self):
        return Button(text=translations.get(self.lang, 'Hello'))

MyApp().run()

MyApp().run()
