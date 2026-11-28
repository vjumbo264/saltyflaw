package com.motionsalt.saltyflaw;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * F-004: remembers the native selection of text-field values the app creates (patched into the
 * TextFieldValue constructor). Keyed by the field text, bounded, so an unrelated search box cannot
 * disturb the text editor's entry. Never throws.
 */
public final class SelectionTracker {
    private static final int MAX = 12;
    private static final Map<String, long[]> LAST = new LinkedHashMap<String, long[]>(16, 0.75f, true) {
        @Override protected boolean removeEldestEntry(Map.Entry<String, long[]> e) { return size() > MAX; }
    };

    private SelectionTracker() {}

    /** packed = Compose TextRange: start in the high 32 bits, end in the low 32 bits. */
    public static void onValue(Object annotated, long packed) {
        try {
            String text = annotated == null ? null : annotated.toString();
            if (text == null || text.length() == 0) return;
            int s = (int) (packed >>> 32), e = (int) packed;
            SfLog.i("F004 sel " + s + "-" + e + " len=" + text.length());
            if (s == e) return; // a collapsed cursor (e.g. the editor closing) must not erase the last highlight
            synchronized (LAST) { LAST.put(text, new long[] {s, e, System.currentTimeMillis()}); }
        } catch (Throwable t) { /* ignore */ }
    }

    /** Forget the remembered highlight of this text (cursor placed deliberately, layer deselected, ...). */
    public static void clear(String text) {
        try { synchronized (LAST) { LAST.remove(text); } } catch (Throwable t) { /* ignore */ }
    }

    private static final long TTL_MS = 10L * 60L * 1000L; // a forgotten highlight must not scope styling forever

    /** Returns {start,end} (start<end) of the last known highlight of exactly this text, or null. */
    public static int[] range(String text) {
        try {
            if (text == null) return null;
            long[] v;
            synchronized (LAST) { v = LAST.get(text); }
            if (v == null) return null;
            if (System.currentTimeMillis() - v[2] > TTL_MS) { clear(text); return null; }
            int a = Math.min((int) v[0], (int) v[1]), b = Math.max((int) v[0], (int) v[1]);
            a = Math.max(0, a); b = Math.min(text.length(), b);
            return b > a ? new int[] {a, b} : null;
        } catch (Throwable t) { return null; }
    }
}
