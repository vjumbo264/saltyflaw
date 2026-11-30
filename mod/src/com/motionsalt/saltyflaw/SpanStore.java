package com.motionsalt.saltyflaw;

import java.util.HashMap;
import java.util.Map;

/**
 * F-004: per-text span styles. Interim key = the layer's exact text (the original model class is
 * immutable and used by dozens of classes, so spans live in this side table). Persisted in
 * SharedPreferences so they survive restarts; project-file persistence is a later F-004 step.
 */
public final class SpanStore {
    private static final String PREFS = "saltyflaw_spans";
    private static final Map<String, TextSpans> MAP = new HashMap<String, TextSpans>();
    private static volatile boolean any;
    private static boolean loaded;

    private SpanStore() {}

    public static synchronized String keys() {
        StringBuilder b = new StringBuilder();
        for (String k : MAP.keySet()) b.append('[').append(k.replace('\n','~')).append("]").append(k.length()).append(' ');
        return b.toString();
    }

    /** Fast check used on every glyph of every frame. */
    public static boolean isEmpty() { return !any; }

    public static synchronized TextSpans get(String text) {
        if (text == null) return TextSpans.EMPTY;
        TextSpans s = MAP.get(text);
        return s == null ? TextSpans.EMPTY : s;
    }

    public static synchronized void put(android.content.Context ctx, String text, TextSpans spans) {
        if (text == null) return;
        if (spans == null || spans.isEmpty()) MAP.remove(text); else MAP.put(text, spans.clampTo(text.length()));
        any = !MAP.isEmpty();
        save(ctx);
    }

    public static synchronized void load(android.content.Context ctx) {
        if (loaded || ctx == null) return;
        loaded = true;
        try {
            android.content.SharedPreferences p = ctx.getSharedPreferences(PREFS, 0);
            for (Map.Entry<String, ?> e : p.getAll().entrySet()) {
                TextSpans s = TextSpans.fromJson(String.valueOf(e.getValue()));
                if (s != null && !s.isEmpty()) MAP.put(e.getKey(), s);
            }
            any = !MAP.isEmpty();
        } catch (Throwable t) {
            android.util.Log.w("SaltyFlaw", "span load failed: " + t);
        }
    }

    private static void save(android.content.Context ctx) {
        if (ctx == null) return;
        try {
            android.content.SharedPreferences.Editor ed = ctx.getSharedPreferences(PREFS, 0).edit().clear();
            for (Map.Entry<String, TextSpans> e : MAP.entrySet()) ed.putString(e.getKey(), e.getValue().toJson());
            ed.apply();
        } catch (Throwable t) {
            android.util.Log.w("SaltyFlaw", "span save failed: " + t);
        }
    }
}
