package com.motionsalt.saltyflaw.tests;

import com.motionsalt.saltyflaw.SaltyFlawBranding;

public final class RunTests {
    private static void assertTrue(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError("Test failed: " + msg);
        }
    }

    private static void assertEquals(Object expected, Object actual, String msg) {
        if (expected == null ? actual != null : !expected.equals(actual)) {
            throw new AssertionError(msg + " expected=" + expected + " actual=" + actual);
        }
    }

    public static void main(String[] args) {
        assertEquals("com.motionsalt.saltyflaw", SaltyFlawBranding.APPLICATION_ID, "appId");
        assertEquals("SaltyFlaw (Based on KeyFlaw)",
                SaltyFlawBranding.formatAboutLabel("SaltyFlaw"), "about label");
        assertEquals("MotionFlaw (Based on KeyFlaw)",
                SaltyFlawBranding.formatAboutLabel("MotionFlaw"), "renamed about label");
        assertEquals("SaltyFlaw (Based on KeyFlaw)",
                SaltyFlawBranding.formatAboutLabel(null), "fallback about label");
        assertTrue(SaltyFlawBranding.appendAboutCredit("1.6.0-sf.1 (build 10001)")
                .contains("Based on KeyFlaw"), "version row credit");
        assertTrue(SaltyFlawBranding.ATTRIBUTION.contains("KeyFlaw"), "attribution");
        MarkerColorsTests.run();
        MarkerClickHookTests.run();
        ChannelViewTests.run();
        TextSpansTests.run();
        TextSelectionTests.run();
        StyleScopeTests.run();
        System.out.println("All SaltyFlaw JVM unit tests passed.");
    }
}
