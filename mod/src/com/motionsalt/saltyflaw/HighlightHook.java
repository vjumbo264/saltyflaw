package com.motionsalt.saltyflaw;

import android.app.Activity;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;

/** F-004: behind the "Highlight parts" row in the Text tab. */
public final class HighlightHook {
    private HighlightHook() {}

    /** Row subtitle, evaluated at composition time. */
    public static String subtitle(String text) {
        try {
            Activity a = UiHooks.lastActivity();
            if (a != null) SpanStore.load(a.getApplicationContext());
            TextSpans s = SpanStore.get(text);
            return s.isEmpty() ? "Scope: whole layer" : "Styled parts: " + s.list().size();
        } catch (Throwable t) {
            return "Scope: whole layer";
        }
    }

    /** Row tapped. */
    public static void open(final String text) {
        try {
            final Activity act = UiHooks.lastActivity();
            if (act == null || text == null) return;
            act.runOnUiThread(new Runnable() { @Override public void run() { show(act, text); } });
        } catch (Throwable t) {
            android.util.Log.w("SaltyFlaw", "highlight open failed: " + t);
        }
    }

    private static void show(final Activity act, final String text) {
        SpanStore.load(act.getApplicationContext());
        HighlightPartsDialog.show(act, text, new TextSelection(text.length()), new HighlightPartsDialog.Listener() {
            @Override public void onConfirmed(final TextSelection sel) {
                if (sel.size() == 0) {   // nothing selected = whole layer: drop part styles
                    SpanStore.put(act.getApplicationContext(), text, TextSpans.EMPTY);
                    return;
                }
                pickColor(act, text, sel);
            }
        });
    }

    private static void pickColor(final Activity act, final String text, final TextSelection sel) {
        try {
            Class<?> helper = Class.forName("com.ryn.keyflaw.style.LayerStyleUiHelper");
            Class<?> listener = Class.forName("com.ryn.keyflaw.style.LayerStyleUiHelper$ColorPickListener");
            Method open = helper.getDeclaredMethod("openColorPickerDialog",
                    android.content.Context.class, String.class, int.class, listener);
            open.setAccessible(true);
            Object proxy = Proxy.newProxyInstance(listener.getClassLoader(), new Class<?>[]{listener},
                    new InvocationHandler() {
                        @Override public Object invoke(Object p, Method m, Object[] a) {
                            if ("onColorSelected".equals(m.getName()) && a != null && a.length == 1) {
                                int c = ((Integer) a[0]).intValue();
                                TextSpans cur = SpanStore.get(text);
                                TextSpans next = sel.applyTo(cur, new TextSpans.Span(0, 0, null, Integer.valueOf(c), null, null));
                                SpanStore.put(act.getApplicationContext(), text, next);
                            }
                            return null;
                        }
                    });
            open.invoke(null, act, "Color of highlighted parts", 0xFFFFD60A, proxy);
        } catch (Throwable t) {
            android.util.Log.w("SaltyFlaw", "span colour picker failed: " + t);
        }
    }
}
