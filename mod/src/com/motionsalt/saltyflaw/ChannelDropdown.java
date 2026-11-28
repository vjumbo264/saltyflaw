package com.motionsalt.saltyflaw;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.util.DisplayMetrics;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.PopupWindow;
import android.widget.TextView;

/**
 * F-003: the single "Channel view" dropdown (Normal / Red / Green / Blue / Alpha).
 * A small dark rounded list that opens next to the tapped "Channel view" row of the Grid popup and
 * marks the active entry; picking an entry applies it and closes the list. Built from plain views
 * so it has no dependency on the app's obfuscated UI code.
 */
public final class ChannelDropdown {
    private static final int SURFACE = 0xFF2A2A2A;
    private static final int TEXT = 0xFFEDEDED;
    private static final int ACCENT = 0xFF5B7CFA;
    private static PopupWindow current;

    private ChannelDropdown() {}

    /** Shows the list on the UI thread. {@code onChosen} runs after a pick has been applied. */
    public static void show(final Activity act, final float anchorX, final float anchorY, final Runnable onChosen) {
        act.runOnUiThread(new Runnable() {
            @Override public void run() {
                try {
                    open(act, anchorX, anchorY, onChosen);
                } catch (Throwable t) {
                    Log.w("SaltyFlaw", "channel dropdown failed: " + t);
                }
            }
        });
    }

    private static int dp(Activity a, float v) {
        DisplayMetrics m = a.getResources().getDisplayMetrics();
        return Math.round(v * m.density);
    }

    private static void open(final Activity act, float ax, float ay, final Runnable onChosen) {
        if (current != null) {
            try { current.dismiss(); } catch (Throwable ignored) { }
            current = null;
        }
        final int active = ChannelView.getMode();
        LinearLayout list = new LinearLayout(act);
        list.setOrientation(LinearLayout.VERTICAL);
        list.setPadding(0, dp(act, 6), 0, dp(act, 6));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(SURFACE);
        bg.setCornerRadius(dp(act, 14));
        list.setBackground(bg);

        final PopupWindow[] holder = new PopupWindow[1];
        final int itemH = dp(act, 46);
        final int width = dp(act, 190);
        for (int i = 0; i < ChannelViewMath.COUNT; i++) {
            final int mode = i;
            TextView tv = new TextView(act);
            boolean on = i == active;
            tv.setText(ChannelViewMath.label(i) + (on ? "   \u2713" : ""));
            tv.setTextSize(16f);
            tv.setTextColor(on ? ACCENT : TEXT);
            tv.setTypeface(Typeface.DEFAULT, on ? Typeface.BOLD : Typeface.NORMAL);
            tv.setGravity(Gravity.CENTER_VERTICAL);
            tv.setPadding(dp(act, 18), 0, dp(act, 18), 0);
            tv.setClickable(true);
            tv.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    ChannelView.setMode(mode);
                    if (onChosen != null) onChosen.run();
                    if (holder[0] != null) holder[0].dismiss();
                }
            });
            list.addView(tv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, itemH));
        }

        PopupWindow pw = new PopupWindow(list, width, ViewGroup.LayoutParams.WRAP_CONTENT, true);
        holder[0] = pw;
        pw.setOutsideTouchable(true);
        pw.setElevation(dp(act, 12));
        pw.setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));
        pw.setOnDismissListener(new PopupWindow.OnDismissListener() {
            @Override public void onDismiss() { if (current == holder[0]) current = null; }
        });
        current = pw;

        DisplayMetrics dm = act.getResources().getDisplayMetrics();
        int total = itemH * ChannelViewMath.COUNT + dp(act, 12);
        int margin = dp(act, 8);
        int x = Math.round(ax) - width / 2;
        x = Math.max(margin, Math.min(x, dm.widthPixels - width - margin));
        int y = Math.round(ay) + dp(act, 22); // just below the tapped row
        if (y + total > dm.heightPixels - margin) y = Math.round(ay) - dp(act, 22) - total; // else above it
        y = Math.max(margin, y);
        Log.i("SaltyFlaw", "channel dropdown opening at " + x + "," + y);
        pw.showAtLocation(act.getWindow().getDecorView(), Gravity.TOP | Gravity.START, x, y);
    }
}
