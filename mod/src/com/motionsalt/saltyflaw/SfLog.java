package com.motionsalt.saltyflaw;

/** Tiny diagnostics helper: logs under tag SaltyFlaw, never throws (stubs in JVM tests are swallowed). */
final class SfLog {
    private SfLog() {}
    static void i(String m) { try { android.util.Log.i("SaltyFlaw", m); } catch (Throwable t) { /* ignore */ } }
}
