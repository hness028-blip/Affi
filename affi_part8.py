# ================= FIX: Roman voice + more Urdu words =================
# Mic hears Urdu, but AFFI's answers are written in Roman Urdu,
# so she speaks them with the en-IN / hi-IN voice (an Urdu voice can't read them).
def _tts_roman_voice(self):
    if self.tts is None:
        return
    for lang, country in (("en", "IN"), ("hi", "IN"), ("en", "US")):
        try:
            if self.tts.setLanguage(Locale(lang, country)) >= 0:
                self.tts_lang = "%s-%s" % (lang, country)
                return
        except Exception:
            pass
    self.tts_lang = "default"


AppPart8.tts_setup_lang = _tts_roman_voice

URDU_WORDS[0:0] = [
    ("اوپن کرو", "open"), ("اوپن کریں", "open"), ("اوپن کر دو", "open"), ("اوپن", "open"),
    ("کھول کر", "kholo"), ("کھولنا", "kholo"), ("چلانا", "chalao"),
    ("کر دو", ""), ("کر دیں", ""), ("کریں", ""), ("کرو", ""), ("دیں", ""), ("دو", ""),
    ("پلیز", "please"), ("ذرا", "zara"), ("میرا", ""), ("میری", ""), ("میرے", ""),
    ("ایپلیکیشن", "app"), ("ایپلی کیشن", "app"), ("اپلیکیشن", "app"),
    ("واٹس ایپ", "whatsapp"), ("وٹس ایپ", "whatsapp"), ("واٹسپ", "whatsapp"),
    ("فیسبک", "facebook"), ("پلے اسٹور", "play store"), ("پلے سٹور", "play store"),
    ("جی میل", "gmail"), ("میپس", "maps"), ("نقشہ", "maps"), ("ٹویٹر", "twitter"),
    ("ایکس", "x"), ("اسپاٹیفائی", "spotify"), ("نیٹ فلکس", "netflix"),
    ("ایمو", "imo"), ("لائیکی", "likee"), ("کیپ کٹ", "capcut"), ("ٹرو کالر", "truecaller"),
    ("ڈائلر", "dialer"), ("کال", "phone"), ("گوگل کروم", "chrome"),
    ("سیلف ٹیسٹ", "self test"), ("ٹو ڈو", "todo"),
]
