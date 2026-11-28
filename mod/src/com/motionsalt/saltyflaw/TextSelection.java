package com.motionsalt.saltyflaw;

import java.util.ArrayList;
import java.util.List;
import java.util.TreeSet;

/**
 * F-004: the user's highlighted parts of one text layer (non-contiguous allowed), as in the
 * Highlight Parts prototype (docs/reference/f004-ui-prototype.html). Own code only.
 * Scope rule: nothing selected, or everything selected = "whole layer" (controls behave as before).
 */
public final class TextSelection {
    private final TreeSet<Integer> idx = new TreeSet<Integer>();
    private int length;

    public TextSelection(int textLength) { this.length = Math.max(0, textLength); }

    public int textLength() { return length; }
    public int size() { return idx.size(); }
    public boolean has(int i) { return idx.contains(i); }

    /** Paint (add) or erase (remove) one character index; out-of-range is ignored. */
    public void paint(int i, boolean add) {
        if (i < 0 || i >= length) return;
        if (add) idx.add(i); else idx.remove(i);
    }
    /** Paint/erase an inclusive-exclusive range, e.g. a finger drag. */
    public void paintRange(int from, int to, boolean add) {
        int a = Math.min(from, to), b = Math.max(from, to);
        for (int i = a; i < b; i++) paint(i, add);
    }
    public void selectAll() { idx.clear(); for (int i = 0; i < length; i++) idx.add(i); }
    public void clear() { idx.clear(); }
    public TextSelection copy() { TextSelection c = new TextSelection(length); c.idx.addAll(idx); return c; }

    /** True when a strict part of the text is selected (scope = "N parts"). */
    public boolean isPartial() { return !idx.isEmpty() && idx.size() < length; }

    /** Number of contiguous selected runs. */
    public int partCount() { return runs().size(); }

    /** Contiguous selected runs as [start,end) pairs. Whole layer (none/all) returns the full text as one run. */
    public List<int[]> scopeRuns() {
        List<int[]> out = new ArrayList<int[]>();
        if (!isPartial()) { if (length > 0) out.add(new int[]{0, length}); return out; }
        return runs();
    }

    private List<int[]> runs() {
        List<int[]> out = new ArrayList<int[]>();
        int start = -1, prev = -2;
        for (int i : idx) {
            if (i != prev + 1) { if (start >= 0) out.add(new int[]{start, prev + 1}); start = i; }
            prev = i;
        }
        if (start >= 0) out.add(new int[]{start, prev + 1});
        return out;
    }

    /** Apply a style (non-null fields) to the current scope. Partial = only the parts; otherwise whole layer. */
    public TextSpans applyTo(TextSpans spans, TextSpans.Span style) {
        TextSpans r = spans;
        for (int[] run : scopeRuns()) r = r.apply(run[0], run[1], style);
        return r;
    }

    /** Remove styling from the current scope (Clear). */
    public TextSpans clearStyleIn(TextSpans spans) {
        TextSpans r = spans;
        for (int[] run : scopeRuns()) r = r.clear(run[0], run[1]);
        return r;
    }

    /** Keep selection sane after a text edit (same arithmetic as TextSpans.replace). */
    public TextSelection afterEdit(int pos, int removeLen, int insertLen) {
        TextSelection n = new TextSelection(length - removeLen + insertLen);
        for (int i : idx) {
            if (i < pos) n.paint(i, true);
            else if (i >= pos + removeLen) n.paint(i - removeLen + insertLen, true);
        }
        return n;
    }
}
