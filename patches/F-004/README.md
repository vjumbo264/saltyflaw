# F-004: per-selection text styling (step 1: colour of highlighted parts, preview)

Own code (mod/src): `TextSpans` (span model), `TextSelection`, `HighlightPartsDialog` (full-screen token painter),
`SpanStore` (spans per layer text, persisted in SharedPreferences, interim key = exact text),
`TextSpanHook` (renderer hook), `HighlightHook` (row tap -> dialog -> app colour picker -> spans).

Hooks (apply.py):
1. Renderer: in the text-to-bitmap glyph-run method, before the FIRST `Canvas.drawTextRun` (the FILL paint), call
   `TextSpanHook.apply(text, glyphIndex, paint)`; it recolours the paint for the glyph's span (alpha of the layer colour is kept).
2. Text tab: after the text row call, `HighlightRow.render(text, composer)` (generated smali) draws a "Highlight parts"
   row (icon, title, "Scope" subtitle, whole row tappable, NO switch) using the switch-less row clone that patch F-003 generates, so F-004 must run after F-003; its callback class `HighlightRowClick` opens the dialog.

Status: step 1 (colour, preview). TODO: font family, project-file persistence, export check, other character properties.
Empty selection + OK = clear all part styles (whole layer as before).

UI note: Victor's prototype (docs/reference/f004-ui-prototype.html) wants a preview box + two buttons (Edit Text / Highlight Parts) and a scope badge. The existing text row already is the preview+edit; this row is the interim entry to the Highlight window. A closer match (blue button, scope badge) is a later UI refinement.
