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
    private static volatile String st = "off";        // off, connecting, live, error
    public static volatile String error = "";
    private static volatile boolean running = false;
    private static volatile int session = 0;
    private static volatile int level = 0;
    private static double noiseFloor = 300;
    private static long lastVoice = 0;
    public static volatile boolean gate = true;
    public static void setGate(boolean on) { gate = on; }
    private static volatile long lastTalk = 0;
    private static AudioRecord rec;
    private static AudioTrack out;
    private static Thread micThread;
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
        if (pyHere) toolCalls.add(c.toString());
        else sendToolResult(id, name, "AFFI background mein hai - ye tool AFFI screen kholne par chalega");
    }

    public static synchronized void start(String key, String model, String voice,
                                          String systemText, String toolsJson) {
        stop();
        error = "";
        st = "connecting";
        running = true;
        lastTalk = System.currentTimeMillis();
        if (http == null) {
            http = new OkHttpClient.Builder().readTimeout(0, TimeUnit.MILLISECONDS)
                    .pingInterval(20, TimeUnit.SECONDS).build();
        }
        String url = "wss://generativelanguage.googleapis.com/ws/"
                + "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key=" + key;
        final String setup = buildSetup(model, voice, systemText, toolsJson);
        final int sid = ++session;
        ws = http.newWebSocket(new Request.Builder().url(url).build(), new WebSocketListener() {
            @Override public void onOpen(WebSocket s, Response r) { s.send(setup); }
            @Override public void onMessage(WebSocket s, String text) { if (sid == session) handle(text); }
            @Override public void onMessage(WebSocket s, okio.ByteString b) { if (sid == session) handle(b.utf8()); }
            @Override public void onFailure(WebSocket s, Throwable t, Response r) {
                if (sid != session) return;
                error = String.valueOf(t.getMessage());
                if (r != null) error = "http " + r.code() + " " + error;
                st = "error";
                cleanupAudio();
            }
            @Override public void onClosed(WebSocket s, int code, String reason) {
                if (sid != session) return;
                if (running) { error = "closed " + code + " " + reason; st = "error"; }
                cleanupAudio();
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
            setup.put("systemInstruction", new JSONObject().put("parts",
                    new JSONArray().put(new JSONObject().put("text", systemText))));
            if (advanced) {
                JSONObject aad = new JSONObject()
                        .put("startOfSpeechSensitivity", sensitivity >= 1 ? "START_SENSITIVITY_HIGH" : "START_SENSITIVITY_LOW")
                        .put("endOfSpeechSensitivity", sensitivity >= 2 ? "END_SENSITIVITY_HIGH" : "END_SENSITIVITY_LOW")
                        .put("prefixPaddingMs", 120)
                        .put("silenceDurationMs", silenceMs);
                setup.put("realtimeInputConfig", new JSONObject()
                        .put("automaticActivityDetection", aad)
                        .put("activityHandling", "START_OF_ACTIVITY_INTERRUPTS"));
                setup.put("contextWindowCompression", new JSONObject()
                        .put("slidingWindow", new JSONObject()));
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
                startAudio();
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
                    if (d != null && out != null) {
                        byte[] pcm = Base64.decode(d.optString("data"), Base64.DEFAULT);
                        out.write(pcm, 0, pcm.length);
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

    private static void startAudio() {
        try {
            int outBuf = AudioTrack.getMinBufferSize(24000, AudioFormat.CHANNEL_OUT_MONO,
                    AudioFormat.ENCODING_PCM_16BIT);
            out = new AudioTrack(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_ASSISTANT)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build(),
                    new AudioFormat.Builder().setSampleRate(24000)
                            .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                            .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build(),
                    Math.max(outBuf, 24000), AudioTrack.MODE_STREAM, 0);
            out.play();
            int inBuf = Math.max(AudioRecord.getMinBufferSize(16000, AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT), 6400);
            rec = new AudioRecord(MediaRecorder.AudioSource.VOICE_COMMUNICATION, 16000,
                    AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, inBuf);
            try { if (AcousticEchoCanceler.isAvailable()) AcousticEchoCanceler.create(rec.getAudioSessionId()).setEnabled(true); } catch (Exception ignored) { }
            try { if (NoiseSuppressor.isAvailable()) NoiseSuppressor.create(rec.getAudioSessionId()).setEnabled(true); } catch (Exception ignored) { }
            try { if (AutomaticGainControl.isAvailable()) AutomaticGainControl.create(rec.getAudioSessionId()).setEnabled(true); } catch (Exception ignored) { }
            rec.startRecording();
            micThread = new Thread(new Runnable() {
                public void run() {
                    byte[] buf = new byte[1280];                    // 40 ms, faster reaction
                    while (running && rec != null) {
                        int n = rec.read(buf, 0, buf.length);
                        if (n <= 0) continue;
                        long sum = 0;
                        for (int i = 0; i + 1 < n; i += 2) {
                            short v = (short) ((buf[i] & 0xff) | (buf[i + 1] << 8));
                            sum += (long) v * v;
                        }
                        level = (int) Math.sqrt(sum / Math.max(1, n / 2));
                        if (level > 900) lastTalk = System.currentTimeMillis();
                        // noise gate: learn the room's background level, send steady
                        // background noise as silence so Gemini only hears his voice
                        if (level < noiseFloor * 2.5) noiseFloor = noiseFloor * 0.98 + level * 0.02;
                        else noiseFloor = noiseFloor * 0.999 + level * 0.001;
                        if (noiseFloor < 60) noiseFloor = 60;
                        long now = System.currentTimeMillis();
                        if (level > noiseFloor * 2.2 + 250) lastVoice = now;
                        if (gate && now - lastVoice > 600) java.util.Arrays.fill(buf, 0, n, (byte) 0);
                        try {
                            String b64 = Base64.encodeToString(buf, 0, n, Base64.NO_WRAP);
                            JSONObject msg = new JSONObject().put("realtimeInput", new JSONObject()
                                    .put("audio", new JSONObject().put("data", b64)
                                            .put("mimeType", "audio/pcm;rate=16000")));
                            if (ws != null) ws.send(msg.toString());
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
        try { if (rec != null) { rec.stop(); rec.release(); } } catch (Exception ignored) { }
        rec = null;
        try { if (out != null) { out.stop(); out.release(); } } catch (Exception ignored) { }
        out = null;
    }

    public static synchronized void stop() {
        session++;
        running = false;
        try { if (ws != null) ws.close(1000, "bye"); } catch (Exception ignored) { }
        ws = null;
        cleanupAudio();
        st = "off";
    }
}
