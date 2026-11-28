package com.motionsalt.saltyflaw;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.util.Log;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * F-004: "Highlight Parts" modal (see docs/reference/f004-ui-prototype.html). Every character is a
 * token; drag to paint (add) or erase, or switch to Scroll for long text. Select all / Clear / Cancel / OK.
 * Built from plain views so it does not depend on obfuscated app UI code.
 */
public final class HighlightPartsDialog {
    public interface Listener { void onConfirmed(TextSelection selection); }

    private static final int BG = 0xFF0F1013, CARD = 0xFF1E2025, TEXT = 0xFFEDEDED, DIM = 0xFF9AA0AA, ACCENT = 0xFF3B82F6;
    private static Dialog current;

    private HighlightPartsDialog() {}

    public static void show(final Activity act, final String text, final TextSelection initial, final Listener l) {
        act.runOnUiThread(new Runnable() {
            @Override public void run() {
                try { open(act, text, initial, l); }
                catch (Throwable t) { Log.w("SaltyFlaw", "highlight dialog failed: " + t); }
            }
        });
    }

    private static int dp(Context c, float v) { return Math.round(v * c.getResources().getDisplayMetrics().density); }

    /** Token stage: wrapped text with per-character hit rectangles. */
    static final class TokenView extends View {
        final String text; final TextSelection sel;
        final Paint tp = new Paint(Paint.ANTI_ALIAS_FLAG), bp = new Paint(Paint.ANTI_ALIAS_FLAG);
        final List<RectF> rects = new ArrayList<RectF>();
        boolean paintMode = true; boolean painting; boolean addAction = true;
        float downX, downY; Runnable onChange;

        TokenView(Context c, String text, TextSelection sel) {
            super(c); this.text = text; this.sel = sel;
            tp.setTextSize(dp(c, 24)); tp.setColor(TEXT);
            bp.setColor(ACCENT);
        }

        @Override protected void onMeasure(int wSpec, int hSpec) {
            int w = MeasureSpec.getSize(wSpec) - 0;
            int pad = dp(getContext(), 14);
            float lineH = tp.getFontSpacing() + dp(getContext(), 8);
            rects.clear();
            float x = pad, y = pad;
            for (int i = 0; i < text.length(); i++) {
                char ch = text.charAt(i);
                if (ch == '\n') { rects.add(new RectF(x, y, x + dp(getContext(), 10), y + lineH)); x = pad; y += lineH; continue; }
                float cw = tp.measureText(text, i, i + 1);
                if (x + cw > w - pad && x > pad) { x = pad; y += lineH; }
                rects.add(new RectF(x, y, x + cw, y + lineH));
                x += cw;
            }
            setMeasuredDimension(w, (int) (y + lineH + pad));
        }

        @Override protected void onDraw(Canvas c) {
            for (int i = 0; i < rects.size() && i < text.length(); i++) {
                RectF r = rects.get(i);
                if (sel.has(i)) c.drawRoundRect(r, 6, 6, bp);
                if (text.charAt(i) != '\n') c.drawText(text, i, i + 1, r.left, r.top + tp.getFontSpacing() - tp.descent() + dp(getContext(), 2), tp);
            }
        }

        int hit(float x, float y) {
            int best = -1; float bd = Float.MAX_VALUE;
            for (int i = 0; i < rects.size(); i++) {
                RectF r = rects.get(i);
                if (y < r.top || y > r.bottom) continue;
                float d = x < r.left ? r.left - x : (x > r.right ? x - r.right : 0);
                if (d < bd) { bd = d; best = i; }
            }
            return best;
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (!paintMode) return false; // let the ScrollView scroll
            int i = hit(e.getX(), e.getY());
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    getParent().requestDisallowInterceptTouchEvent(true);
                    painting = true;
                    addAction = i < 0 || !sel.has(i); // tap on a selected char starts erasing
                    if (i >= 0) { sel.paint(i, addAction); changed(); }
                    return true;
                case MotionEvent.ACTION_MOVE:
                    if (painting && i >= 0) { sel.paint(i, addAction); changed(); }
                    return true;
                default:
                    painting = false; return true;
            }
        }
        private void changed() { invalidate(); if (onChange != null) onChange.run(); }
    }

    private static TextView button(Activity a, String label, boolean primary) {
        TextView b = new TextView(a);
        b.setText(label); b.setTextSize(15f); b.setGravity(Gravity.CENTER);
        b.setTextColor(primary ? Color.WHITE : TEXT);
        b.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        GradientDrawable g = new GradientDrawable();
        g.setColor(primary ? ACCENT : CARD); g.setCornerRadius(dp(a, 12));
        b.setBackground(g); b.setClickable(true);
        b.setPadding(dp(a, 14), dp(a, 12), dp(a, 14), dp(a, 12));
        return b;
    }

    private static void open(final Activity act, String text, TextSelection initial, final Listener l) {
        if (current != null) { try { current.dismiss(); } catch (Throwable ignored) { } current = null; }
        final TextSelection work = (initial != null && initial.textLength() == text.length()) ? initial.copy() : new TextSelection(text.length());
        final Dialog d = new Dialog(act, android.R.style.Theme_DeviceDefault_NoActionBar);
        d.requestWindowFeature(Window.FEATURE_NO_TITLE);

        LinearLayout root = new LinearLayout(act);
        root.setOrientation(LinearLayout.VERTICAL); root.setBackgroundColor(BG);
        root.setPadding(dp(act, 14), dp(act, 36), dp(act, 14), dp(act, 14));

        // header: title + counter
        LinearLayout head = new LinearLayout(act); head.setOrientation(LinearLayout.HORIZONTAL); head.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = new TextView(act); title.setText("Highlight parts"); title.setTextColor(TEXT); title.setTextSize(18f); title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        final TextView counter = new TextView(act); counter.setTextColor(DIM); counter.setTextSize(13f); counter.setGravity(Gravity.END);
        head.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        head.addView(counter, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        root.addView(head);

        // mode toggle: Paint / Scroll
        LinearLayout modes = new LinearLayout(act); modes.setOrientation(LinearLayout.HORIZONTAL);
        final TextView paintBtn = button(act, "Paint / Erase", true), scrollBtn = button(act, "Scroll", false);
        LinearLayout.LayoutParams mp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        mp.setMargins(0, dp(act, 10), dp(act, 8), dp(act, 10));
        modes.addView(paintBtn, mp);
        LinearLayout.LayoutParams mp2 = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        mp2.setMargins(0, dp(act, 10), 0, dp(act, 10));
        modes.addView(scrollBtn, mp2);
        root.addView(modes);

        // stage
        final TokenView tv = new TokenView(act, text, work);
        ScrollView sv = new ScrollView(act);
        GradientDrawable sbg = new GradientDrawable(); sbg.setColor(CARD); sbg.setCornerRadius(dp(act, 14));
        sv.setBackground(sbg);
        sv.addView(tv, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        final Runnable refresh = new Runnable() { @Override public void run() {
            int n = work.size(), p = work.partCount();
            counter.setText(n == 0 ? "Nothing selected = whole layer" : (work.isPartial() ? n + " chars, " + p + (p == 1 ? " part" : " parts") : "All selected = whole layer"));
        } };
        tv.onChange = refresh; refresh.run();

        final View.OnClickListener setMode = new View.OnClickListener() { @Override public void onClick(View v) {
            boolean paint = v == paintBtn; tv.paintMode = paint;
            ((GradientDrawable) paintBtn.getBackground()).setColor(paint ? ACCENT : CARD);
            ((GradientDrawable) scrollBtn.getBackground()).setColor(paint ? CARD : ACCENT);
            paintBtn.setTextColor(paint ? Color.WHITE : TEXT); scrollBtn.setTextColor(paint ? TEXT : Color.WHITE);
        } };
        paintBtn.setOnClickListener(setMode); scrollBtn.setOnClickListener(setMode);

        // bottom: Select all / Clear / Cancel / OK
        LinearLayout row1 = new LinearLayout(act); row1.setOrientation(LinearLayout.HORIZONTAL);
        TextView all = button(act, "Select all", false), clr = button(act, "Clear", false);
        TextView cancel = button(act, "Cancel", false), ok = button(act, "OK", true);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f); bp.setMargins(0, dp(act, 10), dp(act, 8), 0);
        LinearLayout.LayoutParams bp2 = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f); bp2.setMargins(0, dp(act, 10), 0, 0);
        row1.addView(all, bp); row1.addView(clr, bp2);
        LinearLayout row2 = new LinearLayout(act); row2.setOrientation(LinearLayout.HORIZONTAL);
        row2.addView(cancel, bp); row2.addView(ok, bp2);
        root.addView(row1); root.addView(row2);

        all.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { work.selectAll(); tv.invalidate(); refresh.run(); } });
        clr.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { work.clear(); tv.invalidate(); refresh.run(); } });
        cancel.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) { d.dismiss(); } });
        ok.setOnClickListener(new View.OnClickListener() { @Override public void onClick(View v) {
            d.dismiss(); if (l != null) l.onConfirmed(work);
        } });

        d.setContentView(root);
        Window w = d.getWindow();
        if (w != null) {
            w.setBackgroundDrawable(new ColorDrawable(BG));
            w.setLayout(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT);
        }
        current = d;
        d.show();
    }
}
