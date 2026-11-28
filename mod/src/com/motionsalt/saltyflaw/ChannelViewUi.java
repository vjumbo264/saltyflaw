package com.motionsalt.saltyflaw;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.DialogInterface;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.Toast;

import java.lang.reflect.Method;

/**
 * F-003 UI glue: the "Channel view" row that is inserted into the Grid &amp; guides popup (a Jetpack
 * Compose popup), see patches/F-003/apply.py. The row is a normal switch row of the popup: its title and
 * subtitle come from {@link #rowTitle()} / {@link #rowSubtitle()}, and toggling it calls
 * {@link #onRowToggled(Object)} through the generated smali class ChannelRowClick.
 * Switching on opens a small single-choice dialog (Red / Green / Blue / Alpha / Normal); switching off
 * restores Normal. The popup does not recompose by itself, so the row shows the state it had when the popup opened.
 */
public final class ChannelViewUi {
    private static final String TAG = "SaltyFlaw";

    private ChannelViewUi() {}

    public static String rowTitle() { return "Channel view"; }

    public static String rowSubtitle() {
        return "Preview only: " + ChannelViewMath.label(ChannelView.getMode());
    }

    public static boolean rowChecked() { return ChannelView.getMode() != ChannelViewMath.NORMAL; }

    /** Called by the row's switch with the new boolean value (java.lang.Boolean). */
    public static void onRowToggled(Object newValue) {
        try {
            final boolean on = Boolean.TRUE.equals(newValue);
            if (!on) {
                ChannelView.setMode(ChannelViewMath.NORMAL);
                return;
            }
            new Handler(Looper.getMainLooper()).post(new Runnable() {
                @Override public void run() { showChooser(); }
            });
        } catch (Throwable t) {
            Log.w(TAG, "channel row toggle failed: " + t);
        }
    }

    private static void showChooser() {
        final Activity act = currentActivity();
        if (act == null) { Log.w(TAG, "channel chooser: no activity"); return; }
        try {
            String[] labels = new String[ChannelViewMath.COUNT];
            for (int i = 0; i < labels.length; i++) labels[i] = ChannelViewMath.label(i);
            new AlertDialog.Builder(act)
                    .setTitle("Channel view")
                    .setSingleChoiceItems(labels, ChannelView.getMode(), new DialogInterface.OnClickListener() {
                        @Override public void onClick(DialogInterface d, int which) {
                            ChannelView.setMode(which);
                            d.dismiss();
                        }
                    })
                    .show();
        } catch (Throwable t) {
            Log.w(TAG, "channel chooser failed: " + t);
            try { Toast.makeText(act, "Channel view failed: " + t, Toast.LENGTH_LONG).show(); } catch (Throwable ignored) { }
        }
    }

    private static Activity currentActivity() {
        try {
            Object a = Class.forName("com.ryn.keyflaw.orientation.OrientationManager")
                    .getMethod("getCurrentActivity").invoke(null);
            if (a instanceof Activity) return (Activity) a;
        } catch (Throwable ignored) { }
        try {
            Method m = Class.forName("com.ryn.keyflaw.playback.FrameStepManager")
                    .getDeclaredMethod("getEffectiveContext");
            m.setAccessible(true);
            Object c = m.invoke(null);
            while (c instanceof android.content.ContextWrapper) {
                if (c instanceof Activity) return (Activity) c;
                c = ((android.content.ContextWrapper) c).getBaseContext();
            }
        } catch (Throwable ignored) { }
        return null;
    }
}
