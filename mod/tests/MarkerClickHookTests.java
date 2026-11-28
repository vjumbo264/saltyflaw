package com.motionsalt.saltyflaw.tests;

import com.motionsalt.saltyflaw.MarkerClickHook;

public final class MarkerClickHookTests {
    private static void check(boolean c, String m) { if (!c) throw new AssertionError("F-002 hook test failed: " + m); }

    /** Stand-in for the app's synthetic lambda: an int field selects which action it performs. */
    public static final class Lambda { public final int sw; public Lambda(int sw) { this.sw = sw; } }
    /** Stand-in for a wrapper lambda that captures another callback. */
    public static final class Wrapper { public final Object inner; public Wrapper(Object inner) { this.inner = inner; } }
    public static final class Wrapper2 { public final Object a = "x"; public final Object b; public Wrapper2(Object b) { this.b = b; } }

    public static void run() {
        final String cls = Lambda.class.getName();
        check(MarkerClickHook.isMarkerClick(new Lambda(1), cls, "sw", 1), "marker lambda recognised");
        check(!MarkerClickHook.isMarkerClick(new Lambda(0), cls, "sw", 1), "other case index ignored");
        check(MarkerClickHook.isMarkerClick(new Wrapper(new Lambda(1)), cls, "sw", 1), "wrapped marker lambda recognised");
        check(MarkerClickHook.isMarkerClick(new Wrapper2(new Wrapper(new Lambda(1))), cls, "sw", 1), "doubly wrapped recognised");
        check(!MarkerClickHook.isMarkerClick(new Wrapper(new Lambda(2)), cls, "sw", 1), "wrapped other case ignored");
        check(!MarkerClickHook.isMarkerClick(null, cls, "sw", 1), "null is safe");
        check(!MarkerClickHook.isMarkerClick("a string", cls, "sw", 1), "unrelated object is safe");
        check(!MarkerClickHook.isMarkerClick(new Lambda(1), cls, "missingField", 1), "missing field is safe (false, no throw)");
        check(!MarkerClickHook.isMarkerClick(new Lambda(1), "no.such.Class", "sw", 1), "other class name ignored");
        System.out.println("F-002 MarkerClickHook tests passed.");
    }
}
