package com.motionsalt.saltyflaw;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;

/**
 * F-002 glue: long-press on the marker button opens KeyFlaw's EXISTING color picker
 * (com.ryn.keyflaw.style.LayerStyleUiHelper.openColorPickerDialog) and stores the result as the
 * active marker color. Everything is reflective so this class has no compile-time dependency on
 * the original app, and any failure is swallowed (the button then just keeps working as before).
 */
public final class MarkerColorUi {
    private static final String PREFS = "saltyflaw";
    private static final String KEY = "marker_active_color";
    /** Shown in the picker when nothing was chosen yet (a plain blue). */
    private static final int PICKER_START = 0xFF2196F3;

    private MarkerColorUi() {}

    /** Called from the smali stub when the marker button is long-pressed. */
    public static void onLongPress() {
        try {
            final Object ctx = effectiveContext();
            if (ctx == null) return;
            installStore(ctx);
            Class<?> ctxClass = Class.forName("android.content.Context");
            Class<?> helper = Class.forName("com.ryn.keyflaw.style.LayerStyleUiHelper");
            Class<?> listener = Class.forName("com.ryn.keyflaw.style.LayerStyleUiHelper$ColorPickListener");
            Method open = helper.getDeclaredMethod("openColorPickerDialog",
                    ctxClass, String.class, int.class, listener);
            open.setAccessible(true);
            Object proxy = Proxy.newProxyInstance(listener.getClassLoader(), new Class<?>[]{listener},
                    new InvocationHandler() {
                        @Override public Object invoke(Object p, Method m, Object[] a) {
                            if ("onColorSelected".equals(m.getName()) && a != null && a.length == 1) {
                                MarkerColors.setActiveColor(((Integer) a[0]).intValue());
                            }
                            return null;
                        }
                    });
            int cur = MarkerColors.getActiveColor();
            open.invoke(null, ctx, "Marker color", cur == MarkerColors.NO_COLOR ? PICKER_START : cur, proxy);
        } catch (Throwable t) {
            android_log("long-press color picker failed: " + t);
        }
    }

    /** Make sure the stored color is loaded before the first marker is created. */
    public static void ensureStore() {
        try {
            Object ctx = effectiveContext();
            if (ctx != null) installStore(ctx);
        } catch (Throwable ignored) {
        }
    }

    private static Object effectiveContext() throws Exception {
        try {
            Class<?> c = Class.forName("com.ryn.keyflaw.playback.FrameStepManager");
            Object ctx = c.getMethod("getEffectiveContext").invoke(null);
            if (ctx != null) return ctx;
        } catch (Throwable ignored) {
        }
        Class<?> at = Class.forName("android.app.ActivityThread");
        return at.getMethod("currentApplication").invoke(null);
    }

    private static boolean storeInstalled = false;

    private static synchronized void installStore(final Object ctx) throws Exception {
        if (storeInstalled) return;
        storeInstalled = true;
        final Class<?> spClass = Class.forName("android.content.SharedPreferences");
        final Class<?> edClass = Class.forName("android.content.SharedPreferences$Editor");
        final Object sp = ctx.getClass().getMethod("getSharedPreferences", String.class, int.class)
                .invoke(ctx, PREFS, 0);
        MarkerColors.setStore(new MarkerColors.Store() {
            @Override public int load() {
                try {
                    return ((Integer) spClass.getMethod("getInt", String.class, int.class)
                            .invoke(sp, KEY, 0)).intValue();
                } catch (Throwable t) { return 0; }
            }
            @Override public void save(int argb) {
                try {
                    Object ed = spClass.getMethod("edit").invoke(sp);
                    edClass.getMethod("putInt", String.class, int.class).invoke(ed, KEY, argb);
                    edClass.getMethod("apply").invoke(ed);
                } catch (Throwable ignored) { }
            }
        });
    }

    private static void android_log(String msg) {
        try {
            Class.forName("android.util.Log").getMethod("w", String.class, String.class)
                    .invoke(null, "SaltyFlaw", msg);
        } catch (Throwable ignored) { }
    }
}
