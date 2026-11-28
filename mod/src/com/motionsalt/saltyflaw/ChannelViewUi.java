package com.motionsalt.saltyflaw;

/**
 * F-003 UI glue for the "Channel view" block inside the Grid &amp; guides popup (a Jetpack Compose popup).
 * The block itself (header switch row plus Red/Green/Blue/Alpha rows, drawn with the popup's own row
 * composable and an own icon) is generated as smali by patches/F-003/apply.py; this class only holds the
 * logic it calls, so the logic stays JVM-testable and free of any obfuscated names.
 *
 * Rows: 0 = header switch, 1..4 = Red, Green, Blue, Alpha. Every row is a switch: switching a channel row on
 * selects that channel, switching the active one off (or the header off) returns to Normal.
 */
public final class ChannelViewUi {
    /** Channel restored when the header switch is turned on again. */
    private static int lastChannel = ChannelViewMath.RED;

    private ChannelViewUi() {}

    /** Text under the header title, e.g. "Preview only: Red". */
    public static String subtitle(int mode) {
        return "Preview only: " + ChannelViewMath.label(mode);
    }

    /**
     * A row's switch changed to {@code on}. Applies the new mode and returns it so the popup can show it.
     */
    public static int select(int row, boolean on) {
        int mode = ChannelViewMath.modeForRow(row, on, lastChannel);
        if (mode != ChannelViewMath.NORMAL) lastChannel = mode;
        try {
            ChannelView.setMode(mode);
        } catch (Throwable t) {
            android.util.Log.w("SaltyFlaw", "channel select failed: " + t);
        }
        return ChannelView.getMode();
    }
}
