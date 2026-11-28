package com.motionsalt.saltyflaw;

/**
 * F-003 UI glue for the "Channel view" row inside the Grid &amp; guides popup (a Jetpack Compose popup).
 * The row itself (the popup's own row layout, an own icon and no switch) is generated as smali by
 * patches/F-003/apply.py; this class holds the logic it calls so the logic stays JVM-testable and free of
 * obfuscated names. Tapping the row opens {@link ChannelDropdown}.
 */
public final class ChannelViewUi {
    private ChannelViewUi() {}

    /** Value line under the row title, e.g. "Red \u25BE". */
    public static String subtitle(int mode) {
        return ChannelViewMath.label(mode) + "  \u25BE";
    }

    /** The row was tapped: open the dropdown at the tapped position. {@code onChosen} refreshes the row text. */
    public static void showDropdown(Runnable onChosen) {
        try {
            android.app.Activity a = UiHooks.lastActivity();
            android.util.Log.i("SaltyFlaw", "channel view row tapped, activity=" + (a != null));
            if (a == null) return;
            ChannelDropdown.show(a, UiHooks.lastDownX(), UiHooks.lastDownY(), onChosen);
        } catch (Throwable t) {
            android.util.Log.w("SaltyFlaw", "channel view dropdown failed: " + t);
        }
    }
}
