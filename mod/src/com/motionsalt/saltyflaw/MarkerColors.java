package com.motionsalt.saltyflaw;

import java.util.Map;
import java.util.TreeMap;

/**
 * F-002: per-marker colors, kept beside (not inside) KeyFlaw's marker model so the original
 * marker class never has to change. Pure Java, no Android types, fully JVM-testable.
 *
 * Colors are keyed by marker time (ms). A marker with no entry keeps the app's original
 * (blue) theme color, so projects saved by KeyFlaw or older SaltyFlaw builds look unchanged.
 */
public final class MarkerColors {
    /** 0 means "not chosen": use the original theme color. */
    public static final int NO_COLOR = 0;

    /** Persists the active color across restarts. Set by {@link MarkerColorUi}. */
    public interface Store {
        int load();
        void save(int argb);
    }

    private static final Map<Long, Integer> COLORS = new TreeMap<>();
    private static int active = NO_COLOR;
    private static boolean activeLoaded = false;
    private static Store store;

    private MarkerColors() {}

    public static synchronized void setStore(Store s) {
        store = s;
        activeLoaded = false;
    }

    public static synchronized int getActiveColor() {
        if (!activeLoaded) {
            activeLoaded = true;
            if (store != null) {
                try { active = store.load(); } catch (Throwable ignored) { }
            }
        }
        return active;
    }

    /** Choose the color used by every marker created from now on (0 = back to default). */
    public static synchronized void setActiveColor(int argb) {
        active = argb == NO_COLOR ? NO_COLOR : (argb | 0xFF000000);
        activeLoaded = true;
        if (store != null) {
            try { store.save(active); } catch (Throwable ignored) { }
        }
    }

    /** Hook: a marker was just created at {@code timeMs}. */
    public static synchronized void onMarkerCreated(long timeMs) {
        int c = getActiveColor();
        if (c == NO_COLOR) {
            COLORS.remove(timeMs);
        } else {
            COLORS.put(timeMs, c);
        }
    }

    /** ARGB int for a marker, or NO_COLOR if it uses the default. */
    public static synchronized int colorOf(long timeMs) {
        Integer c = COLORS.get(timeMs);
        return c == null ? NO_COLOR : c;
    }

    /** Converts an ARGB int to Jetpack Compose's packed sRGB Color long. */
    public static long toComposeColor(int argb) {
        return (((long) argb) & 0xFFFFFFFFL) << 32;
    }

    /**
     * Hook used by the timeline draw code: the marker's Compose color, or {@code defaultComposeColor}
     * (the original theme color) when the marker has no custom color.
     */
    public static long colorFor(long timeMs, long defaultComposeColor) {
        int c = colorOf(timeMs);
        return c == NO_COLOR ? defaultComposeColor : toComposeColor(c);
    }

    /**
     * F-002B hook for the playhead line and the marker bubble: the Compose color of the custom-colored
     * marker the playhead is on (nearest within {@code toleranceMs}), or {@code defaultComposeColor}
     * when the playhead is not on a colored marker. Line and bubble must both call this with the
     * same arguments so they always match.
     */
    public static synchronized long playheadColorFor(long playheadMs, long toleranceMs, long defaultComposeColor) {
        long bestDist = Long.MAX_VALUE;
        int best = NO_COLOR;
        for (Map.Entry<Long, Integer> e : COLORS.entrySet()) {
            long d = Math.abs(e.getKey() - playheadMs);
            if (d <= toleranceMs && d < bestDist) {
                bestDist = d;
                best = e.getValue();
            }
        }
        return best == NO_COLOR ? defaultComposeColor : toComposeColor(best);
    }

    /** True when dark content (text/icon) is more readable on this ARGB color than white. */
    public static boolean prefersDarkContent(int argb) {
        double r = ((argb >> 16) & 0xFF) / 255.0, g = ((argb >> 8) & 0xFF) / 255.0, b = (argb & 0xFF) / 255.0;
        return (0.2126 * r + 0.7152 * g + 0.0722 * b) > 0.6;
    }

    public static synchronized void clear() {
        COLORS.clear();
    }

    /** "time:argb;time:argb" or null when there are no custom colors (keeps old file format). */
    public static synchronized String serialize() {
        if (COLORS.isEmpty()) return null;
        StringBuilder sb = new StringBuilder();
        for (Map.Entry<Long, Integer> e : COLORS.entrySet()) {
            if (sb.length() > 0) sb.append(';');
            sb.append(e.getKey()).append(':').append(e.getValue());
        }
        return sb.toString();
    }

    /** Replaces all colors from saved text. null, empty or malformed text means "no colors". */
    public static synchronized void deserialize(String s) {
        COLORS.clear();
        if (s == null || s.isEmpty()) return;
        for (String part : s.split(";")) {
            int i = part.indexOf(':');
            if (i <= 0) continue;
            try {
                long t = Long.parseLong(part.substring(0, i));
                int c = Integer.parseInt(part.substring(i + 1));
                if (c != NO_COLOR) COLORS.put(t, c);
            } catch (NumberFormatException ignored) {
            }
        }
    }
}
