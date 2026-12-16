package org.affi.access;

import android.accessibilityservice.AccessibilityService;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;

import java.util.ArrayList;
import java.util.List;

/**
 * AFFI's helper that can press buttons and type inside other apps.
 * The user must turn it on: Settings > Accessibility > AFFI.
 * Python sends steps like "wait:2000\ntype:ls\nenter\nclick:Send\nback".
 */
public class AffiAccess extends AccessibilityService {

    public static AffiAccess instance;
    public static String lastResult = "";
    private final Handler handler = new Handler(Looper.getMainLooper());

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        instance = this;
    }

    @Override
    public boolean onUnbind(android.content.Intent intent) {
        instance = null;
        return super.onUnbind(intent);
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) { }

    @Override
    public void onInterrupt() { }

    // ---------------- called from Python ----------------
    public static boolean isOn() {
        return instance != null;
    }

    /** Run steps one after another (works even while AFFI is in the background). */
    public static boolean run(String steps) {
        if (instance == null) return false;
        String[] list = steps.split("\n");
        instance.runFrom(list, 0);
        return true;
    }

    private void runFrom(final String[] list, final int i) {
        if (i >= list.length) return;
        String s = list[i].trim();
        long wait = 400;
        try {
            if (s.startsWith("wait:")) {
                wait = Long.parseLong(s.substring(5).trim());
            } else if (s.startsWith("click:")) {
                lastResult = clickText(s.substring(6).trim()) ? "ok" : "not found";
            } else if (s.startsWith("type:")) {
                lastResult = typeText(s.substring(5)) ? "ok" : "no text box";
            } else if (s.equals("enter")) {
                pressEnter();
            } else if (s.equals("back")) {
                performGlobalAction(GLOBAL_ACTION_BACK);
            } else if (s.equals("home")) {
                performGlobalAction(GLOBAL_ACTION_HOME);
            } else if (s.equals("recents")) {
                performGlobalAction(GLOBAL_ACTION_RECENTS);
            } else if (s.equals("notifications")) {
                performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS);
            } else if (s.equals("quicksettings")) {
                performGlobalAction(GLOBAL_ACTION_QUICK_SETTINGS);
            } else if (s.equals("lock") && Build.VERSION.SDK_INT >= 28) {
                performGlobalAction(GLOBAL_ACTION_LOCK_SCREEN);
            } else if (s.equals("screenshot") && Build.VERSION.SDK_INT >= 28) {
                performGlobalAction(GLOBAL_ACTION_TAKE_SCREENSHOT);
            } else if (s.equals("scrolldown")) {
                scroll(true);
            } else if (s.equals("scrollup")) {
                scroll(false);
            }
        } catch (Exception e) {
            lastResult = "error: " + e.getMessage();
        }
        handler.postDelayed(new Runnable() {
            @Override
            public void run() { runFrom(list, i + 1); }
        }, wait);
    }

    /** Text written on the screen right now (to read it out). */
    public static String screenText() {
        if (instance == null) return "";
        AccessibilityNodeInfo root = instance.getRootInActiveWindow();
        if (root == null) return "";
        StringBuilder sb = new StringBuilder();
        collect(root, sb, 0);
        String t = sb.toString().trim();
        return t.length() > 3000 ? t.substring(0, 3000) : t;
    }

    private static void collect(AccessibilityNodeInfo n, StringBuilder sb, int depth) {
        if (n == null || depth > 40 || sb.length() > 3000) return;
        CharSequence t = n.getText();
        if (t == null) t = n.getContentDescription();
        if (t != null && t.length() > 0) sb.append(t).append("\n");
        for (int i = 0; i < n.getChildCount(); i++) collect(n.getChild(i), sb, depth + 1);
    }

    // ---------------- actions ----------------
    private boolean clickText(String text) {
        AccessibilityNodeInfo root = getRootInActiveWindow();
        if (root == null) return false;
        List<AccessibilityNodeInfo> found = root.findAccessibilityNodeInfosByText(text);
        if (found == null || found.isEmpty()) {
            found = new ArrayList<>();
            findByDesc(root, text.toLowerCase(), found, 0);
        }
        for (AccessibilityNodeInfo n : found) {
            AccessibilityNodeInfo c = n;
            while (c != null && !c.isClickable()) c = c.getParent();
            if (c != null && c.performAction(AccessibilityNodeInfo.ACTION_CLICK)) return true;
        }
        return false;
    }

    private void findByDesc(AccessibilityNodeInfo n, String want, List<AccessibilityNodeInfo> out, int depth) {
        if (n == null || depth > 40) return;
        CharSequence d = n.getContentDescription();
        if (d != null && d.toString().toLowerCase().contains(want)) out.add(n);
        for (int i = 0; i < n.getChildCount(); i++) findByDesc(n.getChild(i), want, out, depth + 1);
    }

    private AccessibilityNodeInfo findEditable(AccessibilityNodeInfo n, int depth) {
        if (n == null || depth > 40) return null;
        if (n.isEditable()) return n;
        for (int i = 0; i < n.getChildCount(); i++) {
            AccessibilityNodeInfo r = findEditable(n.getChild(i), depth + 1);
            if (r != null) return r;
        }
        return null;
    }

    private AccessibilityNodeInfo inputBox() {
        AccessibilityNodeInfo root = getRootInActiveWindow();
        if (root == null) return null;
        AccessibilityNodeInfo box = root.findFocus(AccessibilityNodeInfo.FOCUS_INPUT);
        if (box == null || !box.isEditable()) box = findEditable(root, 0);
        return box;
    }

    private boolean typeText(String text) {
        AccessibilityNodeInfo box = inputBox();
        if (box == null) return false;
        box.performAction(AccessibilityNodeInfo.ACTION_FOCUS);
        String full = text;
        Bundle b = new Bundle();
        b.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, full);
        return box.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, b);
    }

    private void pressEnter() {
        AccessibilityNodeInfo box = inputBox();
        if (box != null && Build.VERSION.SDK_INT >= 30) {
            if (box.performAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_IME_ENTER.getId())) return;
        }
        // no Enter key: try a Send / Search / Go button instead
        for (String w : new String[]{"Send", "Search", "Go", "Enter", "OK"}) {
            if (clickText(w)) return;
        }
    }

    private void scroll(boolean down) {
        AccessibilityNodeInfo root = getRootInActiveWindow();
        AccessibilityNodeInfo s = findScrollable(root, 0);
        if (s != null) s.performAction(down ? AccessibilityNodeInfo.ACTION_SCROLL_FORWARD
                                            : AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD);
    }

    private AccessibilityNodeInfo findScrollable(AccessibilityNodeInfo n, int depth) {
        if (n == null || depth > 40) return null;
        if (n.isScrollable()) return n;
        for (int i = 0; i < n.getChildCount(); i++) {
            AccessibilityNodeInfo r = findScrollable(n.getChild(i), depth + 1);
            if (r != null) return r;
        }
        return null;
    }
}
