package org.affi.access;

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.AudioTrack;
import android.media.MediaRecorder;
import android.media.audiofx.AcousticEchoCanceler;
import android.media.audiofx.NoiseSuppressor;
import android.media.audiofx.AutomaticGainControl;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import okhttp3.WebSocket;
import okhttp3.WebSocketListener;

/**
 * Gemini Live: a real-time voice conversation, like MYRA.
 * The mic streams to Gemini all the time; Gemini answers with its own natural
 * voice, and you can interrupt it by talking. Phone jobs (open app, call ...)
 * come back as tool calls that Python carries out.
 *
 * Python: start(key, model, voice, systemText, toolsJson), stop(), state(),
 * takeHeard(), takeSaid(), takeToolCall(), sendToolResult(id, name, text), level().
 */
public class AffiLive {
    private static OkHttpClient http;
    private static WebSocket ws;
    private static volatile boolean modelSpoke = false;
    public static boolean modelSpoke() { return modelSpoke; }
    private static volatile boolean greeted = false;     // she speaks first once per call
    private static volatile String st = "off";        // off, connecting, live, error
    public static volatile String error = "";
    private static volatile boolean running = false;
    private static volatile int session = 0;
    private static volatile int level = 0;
    private static double noiseFloor = 100;
    private static long lastVoice = 0;
    public static volatile boolean gate = false;   // off: it silenced his soft voice; Gemini + echo canceller handle noise
    public static void setGate(boolean on) { gate = on; }
    private static volatile long lastTalk = 0;
    private static AudioRecord rec;
    private static AudioTrack out;
    private static Thread micThread, playThread;
    private static final LinkedBlockingQueue<byte[]> playQ = new LinkedBlockingQueue<byte[]>();
    private static final StringBuilder heard = new StringBuilder();
    private static final StringBuilder said = new StringBuilder();
    private static final ConcurrentLinkedQueue<String> toolCalls = new ConcurrentLinkedQueue<String>();

    // real-time tuning (set from Python before start)
    private static volatile int silenceMs = 700;       // how long a pause ends your sentence
    private static volatile int sensitivity = 1;       // 0 low, 1 normal, 2 high
    private static volatile boolean advanced = true;   // fine voice-detection + long calls

    public static void configure(int silence, int sens, boolean adv) {
        silenceMs = Math.max(200, Math.min(3000, silence));
        sensitivity = sens;
        advanced = adv;
    }

    public static String state() { return st; }
    public static int level() { return level; }
    public static long lastTalk() { return lastTalk; }

    public static synchronized String takeHeard() {
        String s = heard.toString(); heard.setLength(0); return s;
    }
    public static synchronized String takeSaid() {
        String s = said.toString(); said.setLength(0); return s;
    }
    private static volatile long pyPoll = 0;           // last time Python asked (app on screen)
    public static String takeToolCall() {
        pyPoll = System.currentTimeMillis();
        String s = toolCalls.poll(); return s == null ? "" : s;
    }

    /** Gemini sometimes sends junk tokens like <ctrl46> for noise: drop them. */
    private static String clean(String t) {
        if (t == null) return "";
        return t.replaceAll("<\\s*/?\\s*ctrl\\d+\\s*>", "").replaceAll("<[a-z_]*\\d*>", "");
    }

    private static void doTool(final JSONObject c) {
        final String id = c.optString("id", "");
        final String name = c.optString("name", "phone_action");
        final boolean pyHere = System.currentTimeMillis() - pyPoll < 1500;
        if ("phone_action".equals(name)) {
            AffiDo.runAsync(c, new AffiDo.Callback() {
                public void done(String r) {
                    if ("PY".equals(r)) {
                        if (pyHere) toolCalls.add(c.toString());
                        else sendToolResult(id, name, "ye kaam sirf AFFI screen par hota hai");
                    } else sendToolResult(id, name, r);
                }
            });
            return;
        }
        if (pyHere) { toolCalls.add(c.toString()); return; }
        // memory must never be lost: "yaad rakho ..." is queued and saved as soon as
        // ShutUp's screen comes back; she confirms it right away
        String cmd = "";
        try { cmd = c.optJSONObject("args").optString("command", "").toLowerCase(); } catch (Exception ignored) { }
        if (cmd.contains("yaad") || cmd.contains("remember") || cmd.contains("bhool")) {
            toolCalls.add(c.toString());
            sendToolResult(id, name, "theek hai, yaad kar liya");
        } else sendToolResult(id, name, "AFFI background mein hai - ye tool AFFI screen kholne par chalega");
    }

    // saved so a dropped call can come back by itself (same conversation)
    private static String cKey, cModel, cVoice, cSys, cTools;
    private static volatile String resumeHandle = null;
    private static volatile int retries = 0;
    private static final android.os.Handler bg = new android.os.Handler(android.os.Looper.getMainLooper());

    public static synchronized void start(String key, String model, String voice,
                                          String systemText, String toolsJson) {
        stop();
        cKey = key; cModel = model; cVoice = voice; cSys = systemText; cTools = toolsJson;
        resumeHandle = null;
        retries = 0;
        plainTried = false;
        error = "";
        running = true;
        lastTalk = System.currentTimeMillis();
        connect();
    }

    private static synchronized void connect() {
        if (!running) return;
        st = "connecting";
        if (http == null) {
            http = new OkHttpClient.Builder().readTimeout(0, TimeUnit.MILLISECONDS)
                    .connectTimeout(10, TimeUnit.SECONDS)
                    .pingInterval(15, TimeUnit.SECONDS).build();
        }
        String url = "wss://generativelanguage.googleapis.com/ws/"
                + "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key=" + cKey;
        final String setup = buildSetup(cModel, cVoice, cSys, cTools);
        final int sid = ++session;
        ws = http.newWebSocket(new Request.Builder().url(url).build(), new WebSocketListener() {
            @Override public void onOpen(WebSocket s, Response r) { s.send(setup); }
            @Override public void onMessage(WebSocket s, String text) { if (sid == session) handle(text); }
            @Override public void onMessage(WebSocket s, okio.ByteString b) { if (sid == session) handle(b.utf8()); }
            @Override public void onFailure(WebSocket s, Throwable t, Response r) {
                if (sid != session) return;
                String e = String.valueOf(t.getMessage());
                if (r != null) e = "http " + r.code() + " " + e;
                dropped(e, r != null && (r.code() == 400 || r.code() == 401 || r.code() == 403));
            }
            @Override public void onClosing(WebSocket s, int code, String reason) {
                if (sid != session) return;
                try { s.close(1000, null); } catch (Exception ignored) { }
            }
            @Override public void onClosed(WebSocket s, int code, String reason) {
                if (sid != session) return;
                dropped("closed " + code + " " + reason, code == 1007 || code == 1008);
            }
        });
    }

    /** The call dropped: come back by itself (with the same conversation) unless it's fatal. */
    private static volatile boolean plainTried = false;

    private static void dropped(String why, boolean fatal) {
        if (!running) return;
        ws = null;
        if (fatal && !plainTried) {
            // Gemini refused something (1007/1008): try once more the plain way that
            // always worked (no fine tuning, no resume handle) instead of dying
            plainTried = true;
            fatal = false;
            advanced = false;
            resumeHandle = null;
        }
        if (fatal || retries >= 8) {
            error = why;
            st = "error";
            cleanupAudio();
            return;
        }
        retries++;
        st = "connecting";                    // Python sees a normal "connecting", not an error
        long wait = Math.min(8000, 300L * (1L << Math.min(retries, 5)));
        bg.postDelayed(new Runnable() {
            public void run() { connect(); }
        }, wait);
    }

    /** Gemini says the session will end soon: open a new one now, carry on talking. */
    private static void renew() {
        final WebSocket old = ws;
        session++;                              // old socket's messages are ignored now
        ws = null;
        bg.post(new Runnable() {
            public void run() {
                connect();
                try { if (old != null) old.close(1000, "renew"); } catch (Exception ignored) { }
            }
        });
    }

    private static String buildSetup(String model, String voice, String systemText, String toolsJson) {
        try {
            JSONObject gen = new JSONObject();
            gen.put("responseModalities", new JSONArray().put("AUDIO"));
            gen.put("speechConfig", new JSONObject().put("voiceConfig", new JSONObject()
                    .put("prebuiltVoiceConfig", new JSONObject().put("voiceName", voice))));
            JSONObject setup = new JSONObject();
            setup.put("model", model.startsWith("models/") ? model : "models/" + model);
            setup.put("generationConfig", gen);
            String sys = systemText + " He talks slowly and mixes Urdu, Punjabi and English: "
                    + "wait for him to finish, understand the meaning even if words are unclear, and "
                    + "ask him to repeat only when you really could not understand. Do phone jobs "
                    + "at once with the tools, no confirmation questions. LANGUAGE: whoever talks to you, in ANY "
                    + "language in the world, switch to that exact language immediately and answer in it, "
                    + "and switch again whenever the speaker changes language. SPEED: answer the moment he stops, "
                    + "in 1-2 short sentences only, no long explanations unless he asks for detail.";
            setup.put("systemInstruction", new JSONObject().put("parts",
                    new JSONArray().put(new JSONObject().put("text", sys))));
            if (advanced) {
                // he speaks slowly: catch soft starts, don't cut him in a short pause (~0.8 s)
                JSONObject aad = new JSONObject()
                        .put("startOfSpeechSensitivity", sensitivity >= 1 ? "START_SENSITIVITY_HIGH" : "START_SENSITIVITY_LOW")
                        .put("endOfSpeechSensitivity", sensitivity >= 2 ? "END_SENSITIVITY_HIGH" : "END_SENSITIVITY_LOW")
                        .put("prefixPaddingMs", 120)
                        .put("silenceDurationMs", silenceMs);  // same as when it heard him well (12-17)
                setup.put("realtimeInputConfig", new JSONObject()
                        .put("automaticActivityDetection", aad)
                        .put("activityHandling", "START_OF_ACTIVITY_INTERRUPTS"));
                setup.put("contextWindowCompression", new JSONObject()
                        .put("slidingWindow", new JSONObject()));
            }
            if (advanced) {
                JSONObject res = new JSONObject();
                if (resumeHandle != null) res.put("handle", resumeHandle);
                setup.put("sessionResumption", res);
            }
            setup.put("inputAudioTranscription", new JSONObject());
            setup.put("outputAudioTranscription", new JSONObject());
            if (toolsJson != null && toolsJson.length() > 2) setup.put("tools", new JSONArray(toolsJson));
            return new JSONObject().put("setup", setup).toString();
        } catch (Exception e) {
            return "{}";
        }
    }

    private static void handle(String text) {
        try {
            JSONObject m = new JSONObject(text);
            if (m.has("setupComplete")) {
                st = "live";
                retries = 0;
                if (rec == null || out == null) startAudio();   // a reconnect keeps the same audio
                if (!greeted) {
                    greeted = true;
                    sendText("(The call was just switched on. Speak first, right now: say ONE short warm sentence "
                            + "in Roman Urdu, like 'Haan ji, kya haal hai? Boliye, main sun rahi hoon.' "
                            + "Then wait quietly for him.)");
                    // newer Live models ignore clientContent text: if she is still silent, ask the other way
                    final String hi = "Say ONE short warm sentence now in Roman Urdu, like: Haan ji, kya haal hai? "
                            + "Boliye, main sun rahi hoon.";
                    bg.postDelayed(new Runnable() { public void run() {
                        try {
                            if (!modelSpoke && ws != null && "live".equals(st))
                                ws.send(new JSONObject().put("realtimeInput", new JSONObject().put("text", hi)).toString());
                        } catch (Exception ignored) { }
                    } }, 3500);
                }
                return;
            }
            JSONObject ru = m.optJSONObject("sessionResumptionUpdate");
            if (ru != null) {
                if (ru.optBoolean("resumable", true) && ru.optString("newHandle", "").length() > 0)
                    resumeHandle = ru.optString("newHandle");
                return;
            }
            if (m.has("goAway")) {
                renew();
                return;
            }
            if (m.has("toolCall")) {
                JSONArray calls = m.getJSONObject("toolCall").optJSONArray("functionCalls");
                if (calls != null) for (int i = 0; i < calls.length(); i++) doTool(calls.getJSONObject(i));
                return;
            }
            JSONObject sc = m.optJSONObject("serverContent");
            if (sc == null) return;
            if (sc.optBoolean("interrupted")) {
                playQ.clear();
                if (out != null) { try { out.pause(); out.flush(); out.play(); } catch (Exception ignored) { } }
            }
            JSONObject it = sc.optJSONObject("inputTranscription");
            if (it != null) synchronized (AffiLive.class) { heard.append(clean(it.optString("text"))); }
            JSONObject ot = sc.optJSONObject("outputTranscription");
            if (ot != null) synchronized (AffiLive.class) { said.append(clean(ot.optString("text"))); }
            JSONObject turn = sc.optJSONObject("modelTurn");
            if (turn != null) {
                JSONArray parts = turn.optJSONArray("parts");
                if (parts != null) for (int i = 0; i < parts.length(); i++) {
                    JSONObject d = parts.getJSONObject(i).optJSONObject("inlineData");
                    if (d != null) {
                        // never write on the network thread: the player thread plays it
                        modelSpoke = true;
                        playQ.offer(Base64.decode(d.optString("data"), Base64.DEFAULT));
                        lastTalk = System.currentTimeMillis();
                    }
                }
            }
        } catch (Exception e) {
            error = "msg: " + e.getMessage();
        }
    }

    public static void sendToolResult(String id, String name, String result) {
        try {
            JSONObject resp = new JSONObject().put("id", id).put("name", name)
                    .put("response", new JSONObject().put("result", result));
            JSONObject msg = new JSONObject().put("toolResponse", new JSONObject()
                    .put("functionResponses", new JSONArray().put(resp)));
            if (ws != null) ws.send(msg.toString());
        } catch (Exception ignored) { }
    }

    /** A picture (JPEG, base64) of his screen, so Gemini can see it; then a question about it. */
    public static void sendImage(String b64, String text) {
        try {
            if (ws == null) return;
            JSONObject img = new JSONObject().put("realtimeInput", new JSONObject()
                    .put("video", new JSONObject().put("data", b64).put("mimeType", "image/jpeg")));
            ws.send(img.toString());
            if (text != null && text.length() > 0) sendText(text);
        } catch (Exception ignored) { }
    }

    /** Text typed in the app, sent into the same live conversation. */
    public static void sendText(String text) {
        try {
            JSONObject turn = new JSONObject().put("role", "user").put("parts",
                    new JSONArray().put(new JSONObject().put("text", text)));
            JSONObject msg = new JSONObject().put("clientContent", new JSONObject()
                    .put("turns", new JSONArray().put(turn)).put("turnComplete", true));
            if (ws != null) ws.send(msg.toString());
        } catch (Exception ignored) { }
    }

    // ---- MYRA-style ear: phone call audio mode, live mic check, echo guard ----
    private static android.media.AudioManager am;
    private static int oldMode = -1;
    private static volatile long lastPlay = 0;          // last time her voice went to the speaker
    public static volatile String micNote = "";
    public static String micNote() { return micNote; }
    private static final int[] SOURCES = {
            MediaRecorder.AudioSource.VOICE_COMMUNICATION,
            MediaRecorder.AudioSource.MIC,
            MediaRecorder.AudioSource.VOICE_RECOGNITION };
    private static int srcIdx = 0;

    private static android.content.Context ctx() {
        try {
            return (android.content.Context) Class.forName("android.app.ActivityThread")
                    .getMethod("currentApplication").invoke(null);
        } catch (Exception e) { return null; }
    }

    /** Like a phone call: hardware echo canceller on, her voice on the loudspeaker. */
    private static void callAudioOn() {
        try {
            android.content.Context c = ctx();
            if (c == null) return;
            am = (android.media.AudioManager) c.getSystemService(android.content.Context.AUDIO_SERVICE);
            if (oldMode == -1) oldMode = am.getMode();
            am.setMode(android.media.AudioManager.MODE_IN_COMMUNICATION);
            boolean done = false;
            if (android.os.Build.VERSION.SDK_INT >= 31) {
                try {
                    for (android.media.AudioDeviceInfo d : am.getAvailableCommunicationDevices()) {
                        int t = d.getType();
                        // earbuds/headset first, else the loudspeaker (never the earpiece)
                        if (t == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_SCO
                                || t == android.media.AudioDeviceInfo.TYPE_WIRED_HEADSET
                                || t == android.media.AudioDeviceInfo.TYPE_BLE_HEADSET) {
                            done = am.setCommunicationDevice(d); break;
                        }
                    }
                    if (!done) for (android.media.AudioDeviceInfo d : am.getAvailableCommunicationDevices()) {
                        if (d.getType() == android.media.AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) {
                            done = am.setCommunicationDevice(d); break;
                        }
                    }
                } catch (Throwable ignored) { }
            }
            if (!done) am.setSpeakerphoneOn(!am.isWiredHeadsetOn() && !am.isBluetoothA2dpOn());
        } catch (Throwable ignored) { }
    }

    private static void callAudioOff() {
        try {
            if (am == null) return;
            if (android.os.Build.VERSION.SDK_INT >= 31) {
                try { am.clearCommunicationDevice(); } catch (Throwable ignored) { }
            }
            am.setSpeakerphoneOn(false);
            am.setMode(oldMode == -1 ? android.media.AudioManager.MODE_NORMAL : oldMode);
        } catch (Throwable ignored) { }
        oldMode = -1;
    }

    /** The old phone-mic listeners must let go of the mic, or Live only hears silence. */
    private static void freeMic() {
        try { AffiEar.setListening(false); } catch (Throwable ignored) { }
        try { AffiRec.stop(); } catch (Throwable ignored) { }
    }

    private static AudioRecord openMic(int idx) {
        int inBuf = Math.max(AudioRecord.getMinBufferSize(16000, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT), 6400);
        for (int k = 0; k < SOURCES.length; k++) {
            int i = (idx + k) % SOURCES.length;
            try {
                AudioRecord r = new AudioRecord(SOURCES[i], 16000,
                        AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, inBuf);
                if (r.getState() != AudioRecord.STATE_INITIALIZED) { r.release(); continue; }
                if (SOURCES[i] == MediaRecorder.AudioSource.VOICE_COMMUNICATION) {
                    try { if (AcousticEchoCanceler.isAvailable()) AcousticEchoCanceler.create(r.getAudioSessionId()).setEnabled(true); } catch (Exception ignored) { }
                    try { if (NoiseSuppressor.isAvailable()) NoiseSuppressor.create(r.getAudioSessionId()).setEnabled(true); } catch (Exception ignored) { }
                }
                r.startRecording();
                if (r.getRecordingState() != AudioRecord.RECORDSTATE_RECORDING) { r.release(); continue; }
                srcIdx = i;
                return r;
            } catch (Exception ignored) { }
        }
        return null;
    }

    private static void startAudio() {
        try {
            freeMic();          // normal audio mode, like the version that heard him well (12-17)
            int outBuf = AudioTrack.getMinBufferSize(24000, AudioFormat.CHANNEL_OUT_MONO,
                    AudioFormat.ENCODING_PCM_16BIT);
            out = new AudioTrack(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ASSISTANT)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build(),
                    new AudioFormat.Builder().setSampleRate(24000)
                            .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                            .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build(),
                    Math.max(outBuf * 4, 48000), AudioTrack.MODE_STREAM, 0);   // ~0.5 s: no gaps
            out.play();
            playQ.clear();
            playThread = new Thread(new Runnable() {
                public void run() {
                    while (running) {
                        try {
                            byte[] pcm = playQ.poll(200, TimeUnit.MILLISECONDS);
                            AudioTrack o = out;
                            if (pcm != null && o != null) {
                                lastPlay = System.currentTimeMillis();
                                o.write(pcm, 0, pcm.length);
                                lastPlay = System.currentTimeMillis();
                            }
                        } catch (Exception ignored) { }
                    }
                }
            });
            playThread.start();
            rec = openMic(0);
            if (rec == null) { error = "audio: mic nahi khula - koi aur app mic use kar rahi hai"; st = "error"; return; }
            micThread = new Thread(new Runnable() {
                public void run() {
                    byte[] buf = new byte[1280];                    // 40 ms, faster reaction
                    long micStart = System.currentTimeMillis();
                    int peak = 0, swaps = 0;
                    while (running && rec != null) {
                        AudioRecord r0 = rec;
                        int n = r0 == null ? -1 : r0.read(buf, 0, buf.length);
                        if (n <= 0) {
                            try { Thread.sleep(20); } catch (Exception ignored) { }
                            continue;
                        }
                        long sum = 0;
                        for (int i = 0; i + 1 < n; i += 2) {
                            short v = (short) ((buf[i] & 0xff) | (buf[i + 1] << 8));
                            sum += (long) v * v;
                        }
                        level = (int) Math.sqrt(sum / Math.max(1, n / 2));
                        if (level > 900) lastTalk = System.currentTimeMillis();
                        if (level > peak) peak = level;
                        // a mic that gives pure silence for 3 s is blocked (Oppo/other app):
                        // switch to the next mic source by itself
                        if (System.currentTimeMillis() - micStart > 3000) {
                            if (peak < 8 && swaps < SOURCES.length * 2) {
                                swaps++;
                                freeMic();
                                AudioRecord old = rec;
                                try { old.stop(); old.release(); } catch (Exception ignored) { }
                                rec = openMic(srcIdx + 1);
                                micNote = swaps >= SOURCES.length
                                        ? "Mic se awaaz nahi aa rahi - koi aur app mic le rahi hai, use band karein"
                                        : "";
                                if (rec == null) { error = "audio: mic band hai"; st = "error"; return; }
                            } else if (peak >= 8) micNote = "";
                            micStart = System.currentTimeMillis();
                            peak = 0;
                        }
                        // noise gate: learn the room's background level, send steady
                        // background noise as silence so Gemini only hears his voice
                        if (level < noiseFloor * 2.5) noiseFloor = noiseFloor * 0.98 + level * 0.02;
                        else noiseFloor = noiseFloor * 0.999 + level * 0.001;
                        if (noiseFloor < 60) noiseFloor = 60;
                        long now = System.currentTimeMillis();
                        if (level > noiseFloor * 1.6 + 120) lastVoice = now;
                        if (gate && now - lastVoice > 600) java.util.Arrays.fill(buf, 0, n, (byte) 0);
                        // echo guard: while her voice plays, don't send it back to her
                        // (she would hear herself and never answer him); loud talk still interrupts
                        // (echo guard removed: it silenced his voice while she was talking)
                        try {
                            String b64 = Base64.encodeToString(buf, 0, n, Base64.NO_WRAP);
                            JSONObject msg = new JSONObject().put("realtimeInput", new JSONObject()
                                    .put("audio", new JSONObject().put("data", b64)
                                            .put("mimeType", "audio/pcm;rate=16000")));
                            // audio only after Gemini accepted the setup on THIS socket
                            // (audio sent before setup = 1007 "content type not supported")
                            WebSocket w = ws;
                            if (w != null && "live".equals(st)) w.send(msg.toString());
                        } catch (Exception ignored) { }
                    }
                }
            });
            micThread.start();
        } catch (Exception e) {
            error = "audio: " + e.getMessage();
            st = "error";
        }
    }

    private static void cleanupAudio() {
        running = false;
        callAudioOff();
        try { if (rec != null) { rec.stop(); rec.release(); } } catch (Exception ignored) { }
        rec = null;
        try { if (out != null) { out.stop(); out.release(); } } catch (Exception ignored) { }
        out = null;
    }

    public static synchronized void stop() {
        session++;
        running = false;
        bg.removeCallbacksAndMessages(null);
        playQ.clear();
        greeted = false;
        modelSpoke = false;
        try { if (ws != null) ws.close(1000, "bye"); } catch (Exception ignored) { }
        ws = null;
        cleanupAudio();
        st = "off";
    }
}
