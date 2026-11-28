package com.motionsalt.saltyflaw;

import java.lang.reflect.Field;

/**
 * F-002: decides whether a Compose click callback is (or directly wraps) the app's "create marker" lambda.
 * The patch inserts a call to {@link #isMarkerClick} at the top of the app's clickable() factories; when it
 * returns true the factory builds a combined (click + long-press) clickable using MarkerLongClick instead.
 * The lambda class, its switch field and the case index are discovered at patch time (patches/F-002).
 */
public final class MarkerClickHook {
    private static final int MAX_DEPTH = 3;
    private static final int MAX_FIELDS = 12; // wrappers are tiny synthetic lambdas; skip big objects

    private MarkerClickHook() {}

    public static boolean isMarkerClick(Object o, String lambdaClass, String switchField, int caseIndex) {
        try {
            return scan(o, lambdaClass, switchField, caseIndex, 0);
        } catch (Throwable t) {
            return false;
        }
    }

    private static boolean scan(Object o, String cls, String field, int idx, int depth) throws Exception {
        if (o == null || depth > MAX_DEPTH) return false;
        Class<?> c = o.getClass();
        String n = c.getName();
        if (n.equals(cls)) {
            Field f = c.getDeclaredField(field);
            f.setAccessible(true);
            return f.getInt(o) == idx;
        }
        if (n.startsWith("java.") || n.startsWith("android.") || n.startsWith("kotlin.")
                || n.startsWith("androidx.compose.runtime.")) return false;
        Field[] fs = c.getDeclaredFields();
        if (fs.length > MAX_FIELDS) return false;
        for (Field f : fs) {
            if (f.getType().isPrimitive() || java.lang.reflect.Modifier.isStatic(f.getModifiers())) continue;
            f.setAccessible(true);
            if (scan(f.get(o), cls, field, idx, depth + 1)) return true;
        }
        return false;
    }
}
