# -*- coding: utf-8 -*-
# AFFI - part 68: MORE ENGLISH ON SCREEN (adds to the table in affi_part60).
#   Settings headings/rows, tool names and the newest buttons/messages are shown in English.
#   Spoken commands in Urdu / Roman Urdu are not touched.
MORE = {
    # ---- settings ----
    "AAP AUR YAADEIN": "YOU AND MEMORIES", "AWAAZ AUR BAAT-CHEET": "VOICE AND CONVERSATION",
    "DIKHAWA": "APPEARANCE", "TOOLS AUR SYSTEM": "TOOLS AND SYSTEM", "SETUP": "SETUP",
    "OWNER (sirf aap)": "OWNER (only you)", "Aapka naam": "Your name", "AFFI ki awaaz": "ShutUp's voice",
    "App khulte hi mic on": "Mic on when the app opens", "Bolne ki speed": "Speaking speed",
    "Chat history mitao": "Clear chat history", "Floating bubble": "Floating bubble",
    "Gemini kaan (behtar sunna)": "Gemini ear (better listening)", "Har baar naya rang": "New color every time",
    "Jawab bol kar sunaye": "Speak the answers", "Live call (Gemini real-time)": "Live call (Gemini real-time)",
    "Mood (andaaz)": "Mood (style)", "Ruk kar intezar": "Pause wait", "Ruk kar intezar (pause)": "Pause wait",
    "Saare tools": "All tools", "Screen band par bhi sunna": "Listen even with the screen off",
    "Self test (sab check)": "Self test (check everything)", "Setup / Permissions (ek ek tap)": "Setup / Permissions (one tap each)",
    "Sirf 'AFFI' bolne par jawab": "Answer only when I say 'AFFI'", "Sunne ki zabaan": "Listening language",
    "Termux: install/output screen par dikhao": "Termux: show install/output on screen", "Theme / rang": "Theme / color",
    "Update check": "Check for update", "Yaadein": "Memories", "Admin password (ek dafa)": "Admin password (one time)",
    "Agla Allow": "Next Allow", "Chunao": "Choose", "Photo chuniye...": "Choose a photo...",
    "Sab ko update bhejo": "Send update to everyone", "Update bhejo": "Send update", "Update karein": "Update now",
    "Update zaroori hai": "Update required", "Claude AI password": "Claude AI password",
    # ---- tool names ----
    "Kharcha": "Expenses", "Kharcha book": "Expense book", "Udhaar": "Loans (lent / owed)", "Countdown": "Countdown",
    "Daily report": "Daily report", "Daily": "Daily", "Daily tools": "Daily tools", "Shopping list": "Shopping list",
    "Money Calc": "Money Calc", "EMI calc": "EMI calculator", "Discount calc": "Discount calculator",
    "Zakat calc": "Zakat calculator", "Currency rate": "Currency rate", "Hijri date": "Hijri date",
    "Tasbih": "Tasbih counter", "Ulta text": "Reverse text", "Toss / Dice": "Coin toss / Dice",
    "Random number": "Random number", "Unit convert": "Unit converter", "Secret codes": "Secret codes",
    "Phone info": "Phone info", "SIM info": "SIM info", "WiFi check": "WiFi check", "Speed test": "Speed test",
    "Security scan": "Security scan", "To-do list": "To-do list", "Reminders": "Reminders",
    "Background mic": "Background mic", "Noise filter": "Noise filter", "Text card": "Text card",
    "Termux setup": "Termux setup", "Code Runner": "Code Runner", "Auto language": "Auto language",
    "Back": "Back", "Tools": "Tools", "Notes": "Notes", "Users": "Users",
    # ---- newest buttons / messages ----
    "Chat mein bhejo": "Send in chat", "Time?": "Time?", "Weather": "Weather", "Joke": "Joke",
    "Say hello": "Say hello", "Open YouTube": "Open YouTube", "Open WhatsApp": "Open WhatsApp",
    "Open Chrome": "Open Chrome", "List": "List",
    "Upar likh kar button dabayein.": "Type above, then tap a button.",
    "Bolo: 'kharcha 500 khana' / 'Ali ko 2000 udhaar diya' / 'list mein doodh daalo'":
        "Say: 'kharcha 500 khana' / 'Ali ko 2000 udhaar diya' / 'list mein doodh daalo'",
    "Amount (jaise 500000)": "Amount (e.g. 500000)", "Percent / yearly rate (jaise 12)": "Percent / yearly rate (e.g. 12)",
    "Number (months / log / sale price)": "Number (months / people / sale price)",
    "Tasveer ban gayi - Pictures/AFFI mein.": "Picture ready - saved in Pictures/AFFI.",
    "Tasveer ban rahi hai, 20-30 second...": "Making the picture, 20-30 seconds...",
    "DP ban gayi - neeche 'Chat mein bhejo' dabayein": "DP ready - tap 'Send in chat' below",
    "Tasveer ban gayi": "Picture ready",
}
try:
    import affi_part60 as _p60
    for _k, _v in MORE.items():
        _p60.EN_MAP.setdefault(_k, _v)
    try:
        for _k, _v in MORE.items():
            _p60._LOWER.setdefault(_k.lower(), _v)
    except Exception:
        pass
except Exception:
    pass
