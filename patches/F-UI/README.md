# F-UI: reachability glue for F-002 and F-003
Overrides `dispatchTouchEvent` on the launcher activity -> `UiHooks.dispatch`. Finds the Mark button ("Mark") and the grid
button ("Grid & guides...") via Compose accessibility nodes. Long-press (system timeout) on Mark cancels the touch and opens the
existing colour picker (MarkerColorUi.onLongPress). After the grid button is tapped and the Compose popup ("Pinch to zoom")
is visible, a small native panel "Channel view: Normal/Red/Green/Blue/Alpha" is shown above it (ChannelView.setMode).
