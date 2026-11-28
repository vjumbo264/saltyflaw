# F-002: Marker color via long-press

**What it does**: long-press the marker (bookmark) button -> KeyFlaw's existing color picker opens;
the chosen color is used for every marker created afterwards (until changed). Default stays the
original blue. The chosen color persists across restarts (SharedPreferences `saltyflaw/marker_active_color`).
Markers keep their color in saved projects (new JSON key `markerColors`, string `"timeMs:argb;..."`).
Projects without the key (old KeyFlaw / older SaltyFlaw) load with all markers in the original color.

**Own code**: `mod/src/com/motionsalt/saltyflaw/MarkerColors.java` (pure logic, JVM-tested),
`MarkerColorUi.java` (reflective glue to the original picker + prefs).

**Hooks (`apply.py`, all pattern-based, fail loudly with an anchor id)**
1. `TimelineBookmarkHelper.attachClickable`: `clickable(...)` -> `combinedClickable(onLongClick=MarkerLongClick.INSTANCE, onClick=INSTANCE)`.
   Generates smali class `com.motionsalt.saltyflaw.MarkerLongClick` implementing the obfuscated `() -> Unit` interface.
2. Marker toggle lambda: after `new marker(time)` is added -> `MarkerColors.onMarkerCreated(time)`.
3. Project serializer: save writes `markerColors`; load reads it (before the `markers` array).
4. Timeline marker drawing: both per-marker loops get `color = MarkerColors.colorFor(time, themeColor)`.

**Status: DONE, emulator-verified (sf.51).** 

**Known limits**: a marker whose time is edited loses its color (the original recreates the marker object);
the marker button icon is not tinted yet.

**Tests**: `mod/tests/MarkerColorsTests.java` (default blue, set color, two markers, save/reload mixed, old project, restart persistence).

## Real Mark button hook (session 7)
`TimelineBookmarkHelper.attachClickable` was NOT the on-screen Mark button (a long-press there created a marker like a tap).
The button's onClick is the marker-creating lambda (case 1 of `LuhUewcC` on 1.6.0). `patch_mark_button` inserts, at the top of the
Compose clickable factories, `MarkerClickHook.isMarkerClick(onClick, <lambda class>, <switch field>, <case>)`; when true the
factory returns `combinedClickable(onClick, onLongClick = MarkerLongClick)`. The app does the same for its own `OrientationRowClick`.
