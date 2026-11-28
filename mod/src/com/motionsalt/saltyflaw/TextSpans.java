package com.motionsalt.saltyflaw;

import java.util.ArrayList;
import java.util.List;

/**
 * F-004: immutable per-range text style spans for one text layer.
 * Ranges are [start,end) in UTF-16 indices of the layer text. A null style field means
 * "inherit the layer-level value", so a layer with no spans renders exactly as before.
 * Own code only; no KeyFlaw code is referenced here.
 */
public final class TextSpans {
    /** One styled range. Null fields inherit from the layer. */
    public static final class Span {
        public final int start, end;
        public final String family;   // font family
        public final Integer color;   // ARGB
        public final Float size;      // font size
        public final Integer weight;  // font weight

        public Span(int start, int end, String family, Integer color, Float size, Integer weight) {
            this.start = start; this.end = end; this.family = family;
            this.color = color; this.size = size; this.weight = weight;
        }
        boolean hasStyle() { return family != null || color != null || size != null || weight != null; }
        boolean sameStyle(Span o) {
            return eq(family, o.family) && eq(color, o.color) && eq(size, o.size) && eq(weight, o.weight);
        }
        Span with(int s, int e) { return new Span(s, e, family, color, size, weight); }
        /** this style overridden by every non-null field of o, on range [s,e). */
        Span overlay(Span o, int s, int e) {
            return new Span(s, e, o.family != null ? o.family : family, o.color != null ? o.color : color,
                    o.size != null ? o.size : size, o.weight != null ? o.weight : weight);
        }
        @Override public boolean equals(Object x) {
            return x instanceof Span && ((Span) x).start == start && ((Span) x).end == end && sameStyle((Span) x);
        }
        @Override public int hashCode() { return start * 31 + end; }
        @Override public String toString() { return "[" + start + "," + end + ")" + family + "/" + color + "/" + size + "/" + weight; }
    }

    private static boolean eq(Object a, Object b) { return a == null ? b == null : a.equals(b); }

    public static final TextSpans EMPTY = new TextSpans(new ArrayList<Span>());
    private final List<Span> spans; // sorted, non-overlapping, non-empty, merged

    private TextSpans(List<Span> s) { this.spans = s; }
    public List<Span> list() { return new ArrayList<Span>(spans); }
    public boolean isEmpty() { return spans.isEmpty(); }

    /** Style of the character at index i (all-null style if unstyled). */
    public Span styleAt(int i) {
        for (Span s : spans) if (i >= s.start && i < s.end) return s;
        return new Span(i, i + 1, null, null, null, null);
    }

    /** Apply the non-null fields of 'style' to [start,end). Empty or inverted range changes nothing. */
    public TextSpans apply(int start, int end, Span style) {
        if (end <= start || !style.hasStyle()) return this;
        List<Span> out = new ArrayList<Span>();
        int cur = start;
        for (Span s : spans) {
            if (s.end <= start || s.start >= end) { out.add(s); continue; }
            if (s.start < start) out.add(s.with(s.start, start));
            if (s.start > cur) out.add(style.overlay(new Span(0, 0, null, null, null, null), cur, s.start));
            int a = Math.max(s.start, start), b = Math.min(s.end, end);
            out.add(s.overlay(style, a, b));
            cur = b;
            if (s.end > end) out.add(s.with(end, s.end));
        }
        if (cur < end) out.add(style.overlay(new Span(0, 0, null, null, null, null), cur, end));
        return normalize(out);
    }

    /**
     * Text edit: replace removeLen chars at pos with insertLen chars. Inserted text joins a span only when
     * inserted strictly inside it, or when it replaces a removed range lying inside it; insertion at a span
     * boundary is unstyled.
     */
    public TextSpans replace(int pos, int removeLen, int insertLen) {
        if (removeLen < 0 || insertLen < 0 || (removeLen == 0 && insertLen == 0)) return this;
        int p = pos, r = removeLen, n = insertLen, delta = n - r;
        List<Span> out = new ArrayList<Span>();
        for (Span s : spans) {
            boolean includes = r > 0 ? (s.start <= p && p + r <= s.end) : (s.start < p && p < s.end);
            int ns, ne;
            if (includes) { ns = s.start; ne = s.end + delta; }
            else {
                ns = s.start < p ? s.start : (s.start >= p + r ? s.start + delta : p + n);
                ne = s.end <= p ? s.end : (s.end >= p + r ? s.end + delta : p);
            }
            if (ne > ns) out.add(s.with(ns, ne));
        }
        return normalize(out);
    }

    /** Remove [start,end) styling entirely (used when clearing styles). */
    public TextSpans clear(int start, int end) {
        List<Span> out = new ArrayList<Span>();
        for (Span s : spans) {
            if (s.end <= start || s.start >= end) { out.add(s); continue; }
            if (s.start < start) out.add(s.with(s.start, start));
            if (s.end > end) out.add(s.with(end, s.end));
        }
        return normalize(out);
    }

    private static TextSpans normalize(List<Span> in) {
        List<Span> out = new ArrayList<Span>();
        for (Span s : in) {
            if (s.end <= s.start || !s.hasStyle()) continue;
            Span last = out.isEmpty() ? null : out.get(out.size() - 1);
            if (last != null && last.end == s.start && last.sameStyle(s)) out.set(out.size() - 1, last.with(last.start, s.end));
            else out.add(s);
        }
        return new TextSpans(out);
    }

    /** Drop/trim spans that fall outside a text of the given length (defensive after load). */
    public TextSpans clampTo(int length) {
        List<Span> out = new ArrayList<Span>();
        for (Span s : spans) {
            int a = Math.max(0, s.start), b = Math.min(length, s.end);
            if (b > a) out.add(s.with(a, b));
        }
        return normalize(out);
    }

    // ---- serialization: JSON array, e.g. [{"s":0,"e":5,"f":"Roboto","c":-256,"z":12.5,"w":700}] ----
    public String toJson() {
        if (spans.isEmpty()) return "";
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < spans.size(); i++) {
            Span s = spans.get(i);
            if (i > 0) sb.append(',');
            sb.append("{\"s\":").append(s.start).append(",\"e\":").append(s.end);
            if (s.family != null) sb.append(",\"f\":\"").append(esc(s.family)).append('"');
            if (s.color != null) sb.append(",\"c\":").append(s.color);
            if (s.size != null) sb.append(",\"z\":").append(s.size);
            if (s.weight != null) sb.append(",\"w\":").append(s.weight);
            sb.append('}');
        }
        return sb.append(']').toString();
    }

    /** Missing, blank or malformed input yields EMPTY: old projects keep old behaviour, never a crash. */
    public static TextSpans fromJson(String json) {
        if (json == null) return EMPTY;
        try {
            Parser p = new Parser(json.trim());
            if (p.done()) return EMPTY;
            p.expect('[');
            List<Span> out = new ArrayList<Span>();
            p.ws();
            if (p.peek() != ']') {
                do {
                    p.ws(); p.expect('{');
                    int s = 0, e = 0; String f = null; Integer c = null; Float z = null; Integer w = null;
                    p.ws();
                    if (p.peek() != '}') {
                        do {
                            p.ws(); String k = p.string(); p.ws(); p.expect(':'); p.ws();
                            if (k.equals("f")) f = p.string();
                            else {
                                String num = p.number();
                                if (k.equals("s")) s = Integer.parseInt(num);
                                else if (k.equals("e")) e = Integer.parseInt(num);
                                else if (k.equals("c")) c = Integer.valueOf(num);
                                else if (k.equals("z")) z = Float.valueOf(num);
                                else if (k.equals("w")) w = Integer.valueOf(num);
                            }
                            p.ws();
                        } while (p.accept(','));
                    }
                    p.expect('}');
                    out.add(new Span(s, e, f, c, z, w));
                    p.ws();
                } while (p.accept(','));
            }
            p.expect(']');
            // sort and rebuild through apply so overlaps/garbage are normalised
            java.util.Collections.sort(out, new java.util.Comparator<Span>() {
                public int compare(Span a, Span b) { return a.start != b.start ? a.start - b.start : a.end - b.end; }
            });
            TextSpans res = EMPTY;
            for (Span s : out) res = res.apply(s.start, s.end, s);
            return res;
        } catch (RuntimeException ex) {
            return EMPTY;
        }
    }

    private static String esc(String s) {
        StringBuilder b = new StringBuilder();
        for (char ch : s.toCharArray()) {
            if (ch == '"' || ch == '\\') b.append('\\').append(ch);
            else if (ch < 0x20) b.append(String.format("\\u%04x", (int) ch));
            else b.append(ch);
        }
        return b.toString();
    }

    private static final class Parser {
        final String t; int i = 0;
        Parser(String t) { this.t = t; }
        boolean done() { return i >= t.length(); }
        char peek() { if (i >= t.length()) throw new IllegalStateException("eof"); return t.charAt(i); }
        void ws() { while (i < t.length() && Character.isWhitespace(t.charAt(i))) i++; }
        void expect(char c) { if (peek() != c) throw new IllegalStateException("expected " + c); i++; }
        boolean accept(char c) { ws(); if (i < t.length() && t.charAt(i) == c) { i++; return true; } return false; }
        String number() {
            int st = i;
            while (i < t.length() && "+-0123456789.eE".indexOf(t.charAt(i)) >= 0) i++;
            if (st == i) throw new IllegalStateException("number");
            return t.substring(st, i);
        }
        String string() {
            expect('"');
            StringBuilder b = new StringBuilder();
            while (true) {
                char c = peek(); i++;
                if (c == '"') break;
                if (c == '\\') {
                    char d = peek(); i++;
                    if (d == 'u') { b.append((char) Integer.parseInt(t.substring(i, i + 4), 16)); i += 4; }
                    else b.append(d);
                } else b.append(c);
            }
            return b.toString();
        }
    }
}
