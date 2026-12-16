from kivy.app import app
from kivy.uxi Button import Button
translations = {
    'en': 'Hello',
    'hi': 'Namaste'
}

class MyApp(App):
    lang = 'en'
    
    def build(self):
        self.btn = Button(text=translations[self.lang])
        self.btn.bind(on_press=self.toggle_lang)
        return self.btn
        
    def toggle_lang(self, instance):
        self.lang = 'hi' if self.lang == 'en' else 'en'
        self.btn.text = translations[self.lang]

if __name__ == '__main__':
    MyApp().run()
    
