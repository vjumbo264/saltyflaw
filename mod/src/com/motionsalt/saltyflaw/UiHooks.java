package com.motionsalt.saltyflaw;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Rect;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityNodeProvider;
import android.widget.LinearLayout;
import android.widget.PopupWindow;
import android.widget.TextView;

/**
 * View-level glue for F-002 (long-press Mark) and F-003 (channel view next to the grid popup).
 *
 * KeyFlaw's UI is Jetpack Compose with obfuscated code, so instead of patching composables we find
 * the on-screen controls by their visible accessibility labels ("Mark", "Grid & guides...",
 * "Pinch to zoom") through the Compose accessibility node provider, and react to touches in
 * Activity.dispatchTouchEvent (hooked by patches/F-UI). Everything is wrapped in try/catch.
 */
public final class UiHooks {
    private static final String TAG = "SaltyFlaw";
    private static final Handler H = new Handler(Looper.getMainLooper());
    private static final int MAX_ID = 400000;

    private static boolean seen;
    private static Rect markRect;
    private static Rect gridRect;
    private static long lastScan;

    private static boolean armed, swallowing, injecting;
    private static float downX, downY;
    private static long downTime;
    private static Activity act;
    private static boolean gridDown;
    private static PopupWindow panel;
    private static Runnable poll;

    private UiHooks() {}

    /** Foreground activity last seen by the touch hook (null before the first touch). */
    public static Activity lastActivity() { return act; }

    /** Raw screen position of the last ACTION_DOWN, used to place the channel view dropdown at the tapped row. */
    public static float lastDownX() { return downX; }

    public static float lastDownY() { return downY; }

    /** Called first thing in Activity.dispatchTouchEvent. Returns true when the event is consumed. */
    public static boolean dispatch(Activity a, MotionEvent e) {
        try {
            if (injecting) return false;
            if (!seen) { seen = true; Log.i(TAG, "dispatchTouchEvent hook active"); }
            act = a;
            final int action = e.getActionMasked();
            if (swallowing) {
                if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) swallowing = false;
                return true;
            }
            if (action == MotionEvent.ACTION_DOWN) {
                armed = false;
                gridDown = false;
                downX = e.getRawX();
                downY = e.getRawY();
                downTime = e.getDownTime();
                ensureRects(a);
                if (markRect != null && markRect.contains((int) downX, (int) downY)) {
                    armed = true;
                    H.postDelayed(FIRE, ViewConfiguration.getLongPressTimeout());
                } else if (gridRect != null && gridRect.contains((int) downX, (int) downY)) {
                    gridDown = true;
                }
            } else if (action == MotionEvent.ACTION_MOVE) {
                if (armed) {
                    float s = ViewConfiguration.get(a).getScaledTouchSlop();
                    if (Math.abs(e.getRawX() - downX) > s || Math.abs(e.getRawY() - downY) > s) cancelArm();
                }
            } else if (action == MotionEvent.ACTION_UP) {
                cancelArm();
                if (gridDown) {
                    gridDown = false;
                    H.postDelayed(CHECK_GRID, 450);
                }
            } else if (action == MotionEvent.ACTION_CANCEL) {
                cancelArm();
                gridDown = false;
            }
        } catch (Throwable t) {
            Log.w(TAG, "dispatch failed: " + t);
        }
        return false;
    }

    private static void cancelArm() {
        armed = false;
        H.removeCallbacks(FIRE);
    }

    private static final Runnable FIRE = new Runnable() {
        @Override public void run() {
            try {
                if (!armed || act == null) return;
                armed = false;
                swallowing = true;
                MotionEvent c = MotionEvent.obtain(downTime, SystemClock.uptimeMillis(),
                        MotionEvent.ACTION_CANCEL, downX, downY, 0);
                injecting = true;
                try { act.getWindow().getDecorView().dispatchTouchEvent(c); } finally { injecting = false; c.recycle(); }
                Log.i(TAG, "Mark long-press -> color picker");
                MarkerColorUi.onLongPress();
            } catch (Throwable t) {
                Log.w(TAG, "long-press failed: " + t);
            }
        }
    };

    private static final Runnable CHECK_GRID = new Runnable() {
        @Override public void run() {
            try {
                if (act == null) return;
                Rect pz = findByText(act, "Pinch to zoom", true);
                if (pz != null) showPanel(act);
            } catch (Throwable t) {
                Log.w(TAG, "grid check failed: " + t);
            }
        }
    };

    // ------------------------------------------------------------ channel panel

    private static void showPanel(final Activity a) {
        if (panel != null && panel.isShowing()) return;
        final float d = a.getResources().getDisplayMetrics().density;
        final LinearLayout box = new LinearLayout(a);
        box.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xF0222226);
        bg.setCornerRadius(12 * d);
        box.setBackground(bg);
        box.setPadding((int) (12 * d), (int) (8 * d), (int) (12 * d), (int) (8 * d));
        TextView title = new TextView(a);
        title.setText("Channel view");
        title.setTextColor(0xFF9AA0A6);
        title.setTextSize(12);
        box.addView(title);
        final TextView[] rows = new TextView[ChannelViewMath.COUNT];
        for (int i = 0; i < ChannelViewMath.COUNT; i++) {
            final int m = i;
            TextView t = new TextView(a);
            t.setTextSize(16);
            t.setPadding(0, (int) (8 * d), (int) (24 * d), (int) (8 * d));
            t.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    ChannelView.setMode(m);
                    refreshRows(rows);
                }
            });
            rows[i] = t;
            box.addView(t);
        }
        refreshRows(rows);
        panel = new PopupWindow(box, ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT, false);
        panel.setTouchable(true);
        panel.setOutsideTouchable(false);
        box.measure(View.MeasureSpec.UNSPECIFIED, View.MeasureSpec.UNSPECIFIED);
        int top = gridRect != null ? gridRect.top : a.getResources().getDisplayMetrics().heightPixels / 2;
        int y = Math.max(0, top - box.getMeasuredHeight() - (int) (6 * d));
        panel.showAtLocation(a.getWindow().getDecorView(), Gravity.TOP | Gravity.START, (int) (12 * d), y);
        poll = new Runnable() {
            @Override public void run() {
                try {
                    if (panel == null || !panel.isShowing()) return;
                    if (findByText(act, "Pinch to zoom", true) == null) { panel.dismiss(); return; }
                } catch (Throwable t) { Log.w(TAG, "panel poll: " + t); }
                H.postDelayed(this, 400);
            }
        };
        H.postDelayed(poll, 600);
    }

    private static void refreshRows(TextView[] rows) {
        int cur = ChannelView.getMode();
        for (int i = 0; i < rows.length; i++) {
            rows[i].setText((i == cur ? "●  " : "○  ") + ChannelViewMath.label(i));
            rows[i].setTextColor(i == cur ? 0xFF4F7CFF : Color.WHITE);
        }
    }

    // ------------------------------------------------------------ accessibility lookup

    private static void ensureRects(Activity a) {
        long now = SystemClock.uptimeMillis();
        if (markRect != null && gridRect != null) return;
        if (now - lastScan < 1500) return;
        lastScan = now;
        Rect m = findByDesc(a, "Mark", false);
        Rect g = findByDesc(a, "Grid & guides", true);
        Log.i(TAG, "scan mark=" + m + " grid=" + g + " provider=" + (composeProvider(a.getWindow().getDecorView()) != null));
        if (m != null) markRect = m;
        if (g != null) gridRect = g;
    }

    private static AccessibilityNodeProvider composeProvider(View v) {
        if (v.getClass().getName().contains("AndroidComposeView")) {
            AccessibilityNodeProvider p = v.getAccessibilityNodeProvider();
            if (p != null) return p;
        }
        if (v instanceof ViewGroup) {
            ViewGroup g = (ViewGroup) v;
            for (int i = 0; i < g.getChildCount(); i++) {
                AccessibilityNodeProvider p = composeProvider(g.getChildAt(i));
                if (p != null) return p;
            }
        }
        return null;
    }

    private static Rect findByDesc(Activity a, String want, boolean prefix) {
        return scan(a, want, prefix, true);
    }

    private static Rect findByText(Activity a, String want, boolean prefix) {
        return scan(a, want, prefix, false);
    }

    private static Rect scan(Activity a, String want, boolean prefix, boolean desc) {
        try {
            AccessibilityNodeProvider p = composeProvider(a.getWindow().getDecorView());
            if (p == null) return null;
            Rect r = new Rect();
            for (int id = 0; id < MAX_ID; id++) {
                AccessibilityNodeInfo n = p.createAccessibilityNodeInfo(id);
                if (n == null) continue;
                CharSequence s = desc ? n.getContentDescription() : n.getText();
                boolean hit = s != null && (prefix ? s.toString().startsWith(want) : s.toString().equals(want));
                if (hit) {
                    n.getBoundsInScreen(r);
                    n.recycle();
                    if (r.width() > 0 && r.height() > 0) return new Rect(r);
                } else {
                    n.recycle();
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "scan failed: " + t);
        }
        return null;
    }
}
