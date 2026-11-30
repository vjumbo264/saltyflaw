# SaltyFlaw Patch Anchors Registry

Every patch script under `patches/<feature-id>/apply.py` uses **semantic pattern anchors** instead of brittle line numbers or obfuscated class names whenever possible. When rebasing onto a new KeyFlaw APK, `scripts/apply_patches.py` executes every patcher in queue order and emits `REBASE_REPORT.md` listing exact anchor IDs if anything fails.

## Queue Execution Order
1. `F-000` — Foundation, branding, icons, authority, version, gate bypass, suite scan dirs
2. `F-002` — Marker color selection via long-press
3. `F-003` — Preview channel view switcher (`Normal`/`R`/`G`/`B`/`A`) *(pending)*
4. `F-004` — Per-selection text styling spans *(done)*
5. `F-005` — Flow animation Text Explosion parameter + seeded Random *(pending)*
6. `F-001` — MSPACK multi-layer & cross-time effects engine *(pending)*

---

## F-000 Anchors

| Anchor ID | Target | Pattern Used | How to Re-find on KeyFlaw Update |
| --- | --- | --- | --- |
| `F000_MANIFEST_PACKAGE` | `AndroidManifest.xml` | Exact attribute `package="com.ryn.keyflaw"` | Inspect `AndroidManifest.xml` root `<manifest>` tag. |
| `F000_MANIFEST_AUTHORITIES` | `AndroidManifest.xml` | `android:authorities="com.ryn.keyflaw.` & `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` | Search `AndroidManifest.xml` for `com.ryn.keyflaw`. |
| `F000_APKTOOL_YML` | `apktool.yml` | `versionCode:` and `versionName:` YAML keys | Top-level `versionInfo` block in `apktool.yml`. |
| `F000_APP_NAME_STRING` | `res/values/strings.xml` | `<string name="app_name">...</string>` | Search `strings.xml` for `app_name`. |
| `F000_FILEPROVIDER_AUTHORITY` | Any smali containing both literals | `const-string v0, "com.ryn.keyflaw"` AND `const-string v1, ".fileprovider"` | `grep -rn '".fileprovider"' smali*/` |
| `F000_VERSION_CONSTANTS` | `smali*/com/ryn/keyflaw/MainActivity.smali` | Version string -> `sput-object` -> hex build code -> `sput` -> `YYYY-MM-DD` string | Inspect `MainActivity.onCreate(Landroid/os/Bundle;)V` right after `SuiteManager.handleIncomingIntent`. |
| `F000_ABOUT_BANNER` | Any smali `(Landroid/content/Context;Z)Ljava/lang/String;` | Contains `" (build "`, `"Device: "`, and `const-string v1, "Keyflaw"` | `grep -rn '"Device: "' smali*/` |
| `F000_ABOUT_VERSION_ROW` | Any smali calling both methods | `c4yZs8Hyy()Ljava/lang/String;` followed within 400 chars by `s0Vm9dE(ILjava/lang/String;)Ljava/lang/String;` | `grep -rn ' (build ' smali*/` to find the `Lyia4sM` version formatter method, then find its About UI caller. |
| `F000_GATE_MANAGER` / `F000_GATE_EVALUATE_METHOD` | `com/ryn/keyflaw/firebase/KeyflawGateManager.smali` | Exact signature `.method public static evaluateGate(Landroid/app/Activity;Lcom/ryn/keyflaw/firebase/AppRemoteConfig;Ljava/lang/Runnable;)V` | Unobfuscated class in `com.ryn.keyflaw.firebase`. |
| `F000_SUITE_SCAN_DIRS` | `com/ryn/keyflaw/effects/loader/SuiteManager.smali` | `const-string v2, "/storage/emulated/0/Android/media/com.ryn.keyflaw"` + `ArrayList;->add` | `grep -rn 'Android/media/com.ryn.keyflaw' smali*/` |

## F-002 Anchors

| Anchor ID | Target | Pattern Used | How to Re-find on KeyFlaw Update |
| --- | --- | --- | --- |
| `F002_MARKER_CLASS` | marker data class | Only tiny class with fields (long, String), ctors `(J)V` synthetic and `(JLjava/lang/String;)V` | `grep -rl '<init>(JLjava/lang/String;)V' smali*/` among small files; fields = time + label. Serialized under JSON key `"markers"`. |
| `F002_BOOKMARK_HELPER` / `F002_CLICK_INTERFACE` / `F002_UNIT_SINGLETON` | `com/ryn/keyflaw/playback/TimelineBookmarkHelper.smali` | unobfuscated path; `.implements` of the `() -> Unit` lambda interface; `sget-object ... return-object v0` Unit | The marker button's click handler. |
| `F002_CLICKABLE_CALL` | same file, `attachClickable` | `invoke-static/range {v0 .. v5}` of `clickable(modifier,Z,String,Role,onClick,I)` | Compose `clickable` in `attachClickable`. |
| `F002_COMBINED_CLICKABLE` | `androidx/compose/foundation/*.smali` | static `(Modifier,fn,fn)Modifier` that does `new CombinedClickableElement` with `invoke-direct {v0, p2, p1, v2, v1}` (onClick=p2, onLongClick=p1) | Search `CombinedClickableElement` (unobfuscated name). |
| `F002_MARKER_CREATE` | toggle lambda | `new marker; time getter; <init>(J)V; list.add` | Marker toggle: finds marker near playhead and removes, else creates. |
| `F002_SERIALIZER`, `F002_SAVE_MARKERS`, `F002_LOAD_MARKERS`, `F002_JSON_GET_STRING` | project (de)serializer | string literal `"markers"`; JSON put(value,key) and getString(key) defaulting to `""` | grep `"markers"` in smali. |
| `F002_DRAW_LOOPS` / `F002_DRAW_LOOP_A` / `F002_DRAW_LOOP_B` | timeline marker drawing class | marker time read followed by `long-to-float` and either `const/high16 ... 0x447a0000` (1000.0f, line+triangle loop) or `move/from16` (chip loop); default color = nearest preceding `sget-wide` | Class that reads marker time and draws chips/triangles; theme accent color field. **Weakest anchors** (register-shape dependent). |
| `F002_MARKER_LAMBDA` | the synthetic lambda class whose packed-switch case constructs the marker via `<init>(J)V` (`LuhUewcC`, field `KUafst`, case 1 on 1.6.0) | switch register loaded from an `I` field, case body contains `new-instance marker` + `marker-><init>(J)V` | Find the click lambda that creates a marker (the Mark button callback); the patch reads class, field and case index from smali. |
| `F002_CLICKABLE_FACTORIES` | static `(Modifier, …, Function0 onClick, …)Modifier` methods in `androidx/compose/foundation/*` that build `ClickableElement` (`URJ8dKDdJ`, `l5z18uwsb` on 1.6.0) | exactly one param of the click-lambda interface type; first param Modifier | Hook inserted at method start; `MarkerClickHook.isMarkerClick` (reflective, looks through wrapper lambdas up to depth 3) turns the Mark button into click + long-press (same pattern the app uses for its orientation row). |

## F-003 Anchors

| Anchor ID | Target | Pattern Used | How to Re-find on KeyFlaw Update |
| --- | --- | --- | --- |
| `F003_ROW_SWITCH` | body of the popup's switch-row composable | exactly one trailing `invoke-static {..}, L?;->?(Z<Composer>I)V` (the Switch visual) | The row is cloned without it; find the call that draws the switch at the end of the row composable. |
| `F003_ROW_SCOPE` | same body | last `iput-object vA, vB, ...` preceded by `if-eqz vB` + one `new-instance`/`invoke-direct` (recomposition-scope registration that re-invokes the original row) | Remove it from the clone or the original row (with switch) comes back after recomposition. |
| `F003_REDRAW_FLAG` / `F003_LOOP_CTOR` | preview thread class (`HuGm2N`) | app code shaped `synchronized(lock){ flag = true; lock.notifyAll() }` on that class; the class's `Thread` constructor | The preview renders on demand; copy the app's own requestRender shape. Without it a channel change is not drawn until the next edit. |
| `F003_RENDERER_CLASS` / `F003_CLEAR_COLOR` | the one class implementing `GLSurfaceView$Renderer` that calls `glClearColor(FFFF)V` (`sDnRi` in 1.6.0) | `invoke-static {rA, rB, rC, rD}, GLES20;->glClearColor(FFFF)V` where rD != rA (6 sites on 1.6.0) | Alpha view needs the frame to start transparent; calls become `ChannelView.clearColor`. If the renderer is split or the clear moves, find the frame-start clears (background + letterbox) and redirect those. |
| `F003_PREVIEW_LOOP` / `F003_DRAW_CALL` | the preview render-loop class (currently `HuGm2N`) | the only smali file containing both `invoke-virtual ...->onDrawFrame(Ljavax/microedition/khronos/opengles/GL10;)V` and `Landroid/opengl/EGL14;->eglSwapBuffers` | `grep -rl 'onDrawFrame(Ljavax/microedition/khronos/opengles/GL10;)V' smali*/` then keep the file that also swaps buffers. The export thread does NOT call onDrawFrame. |
| `F003_SWAP_AFTER_DRAW` | same class | `eglSwapBuffers` within 1200 chars after the `onDrawFrame` call | The hook must run before the swap so the grayscale frame is what gets presented. |
| `F003_SURFACE_CREATED` | same class | exactly one `invoke-virtual ...->onSurfaceCreated(GL10;EGLConfig;)V` | Used to reset the view to Normal when the preview context is created. |

## F-002 additional anchors (reflective glue, checked by verify_reachability)
- `com.ryn.keyflaw.orientation.OrientationManager.getCurrentActivity()` public static -> live Activity for the picker Dialog (F002_CURRENT_ACTIVITY).
- `LayerStyleUiHelper.openColorPickerDialog(Context,String,int,ColorPickListener)` private static (F002_PICKER_METHOD); `ColorPickListener.onColorSelected(I)V` (F002_PICKER_LISTENER).

## F-005 (Text Explosion preset)
- Preset class: the only class containing const-strings `"fade_up"`, `"shimmer"` and `"Typewriter Out"` (currently C8eVEIl).
- List field: its only `static final java.util.List` field, set by one `sput-object` in `<clinit>` (hook point).
- Preset ctor `(String,String,Category,Builder)V`, category enum constant `OUT`, base-spec factory `static (Set)->Spec`,
  sweep helper `static (Spec,J,J,Z)->Spec`, param enum (anchor: `SEL_START`), prop enum (anchor: `POSITION`/`OPACITY`),
  param setter `(ParamEnum,F)->Spec` in the spec class, wiggly helper `static final (Spec,WigEnum)->Spec` (anchor: `WIGGLY`).
- Enum keys used by name via `valueOf`: POSITION ROTATION SCALE OPACITY FROM_OPACITY FROM_POS_X FROM_POS_Y
  FROM_SCALE FROM_ROTATION WIGGLE_POS_X WIGGLE_POS_Y WIGGLE_ROTATION WIG_RATE WIG_CORRELATION.
- Weak points: the combination of the Wiggly selector with the range sweep (behaviour, not an anchor).

## F-UI
- Manifest launcher activity (MAIN/LAUNCHER) smali + its `.super`; `Activity.dispatchTouchEvent` (framework).
- Runtime (UiHooks): Compose accessibility content-descriptions "Mark" and "Grid & guides..." (prefix), text "Pinch to zoom" (popup visible).

## F-003 (session 5, Compose row)
- Strings "Pinch to zoom" and "Cells" in the localized string table class -> their getter names -> the single class that calls both (F003_POPUP_STRINGS, F003_POPUP_CLASS).
- The switch-row composable call `(icon,String,String,Z,callback,composer,I)V` directly before the "Cells" getter call, 7 contiguous range registers (F003_SWITCH_ROW_CALL, F003_ROW_ADJACENT, F003_ROW_REGS, F003_ROW_SIG).
- Kotlin Unit singleton: first `sget-object vN, LX;->f:LX;` self-typed static in the popup class (F003_UNIT). Weakest anchor: adjacency of the row call and the Cells getter.

## F-003 (session 6, inline Channel view section; replaces the AlertDialog chooser)
| Anchor | Where | Shape | If it breaks |
|---|---|---|---|
| `F003_REMEMBER_STATE` | any class | `rememberedValue()`, compare with the Composer.Empty sentinel, `mutableStateOf(Boolean.FALSE)`, `updateRememberedValue()`, cast to MutableState (the compiler's `remember { mutableStateOf(false) }`), restricted to the popup's Composer type | find any `remember { mutableStateOf(..) }` in smali and read the five obfuscated names from it |
| `F003_GROUP_CALLS` | the popup class | `const` + `Composer->x(I)V` (start replace group) and `Composer->y(Z)V` (end), copied from the popup's own conditional blocks | look at how `if (cond) { ... }` blocks inside the popup open/close groups |
| `F003_MUTABLESTATE` / `F003_STATE_IFACE` | state interface | interface with `setValue(Object)V` that `.implements` the read-only State interface (`getValue()`) | |
| `F003_ICON_FACTORY` | class holding icon `"GuideThirds"` | `invoke-static {v, p0}, L<cls>;->m(Ljava/lang/String;L<Function1>;)L<ImageVector>;` | the app builds icons with a name + lambda; any named icon works as the anchor |
| `F003_ICON_BUILDER` | factory body | first `new-instance` = ImageVector builder | |
| `F003_ICON_PATH_HELPERS` | one class with both: stroke-path helper `(Builder, Function1)V` (fill null, stroke width 2.0) and circle helper `(PathBuilder, F, F, F)V` (two arcs + `neg-float`) | pick the first class (sorted by name) having both | |

## F-004 (per-selection text styling)
- Renderer method: the single method whose first params are `(Bitmap, String, ...)`, with >=2 `Canvas.drawTextRun` and a `clipRect`; hook = first drawTextRun (range form, 10 regs: canvas,text,index,...,paint). Fails with F004_RENDER_METHOD / F004_DRAW_CALL / F004_DRAW_REGS.
- Text tab: string-table entries "Type text here..." and "Font" -> the one helper class using both getters (F004_HELPER_CLASS); its text-row method `(String, Modifier, Composer, int)V` (F004_TEXT_ROW_SIG); the one caller that also calls the font-row method (F004_TAB_CLASS); hook inserted after that call.
- Row composable: the unique static `(String,String,boolean,<Function1 interface>,<composer>,int)V` (F004_ROW_COMPOSABLE). Kotlin Unit singleton found via the `"kotlin.Unit"` string (F004_UNIT).
- F-004 glyph-run method (the preview path): the single method with signature `(Canvas, String, int, int, X, int, Y, Paint)V` containing exactly one `Canvas.drawTextRun`; hook = entry of method (`TextSpanHook.apply(p1,p2,p7)`). Fails with F004_RUN_METHOD / F004_RUN_LOCALS / F004_RUN_REGS.
- F-004 own text renderer (`patch_text_override`, FRAGILE: obfuscated 1.6.0 names): the single public text/shape layer draw method with a 9-object signature, whose body contains calls to `AbCk1.jGzDquGpG` and `gaPqQlT.vrK4gU(DuKQPd,J,Z)` and `instance-of DuKQPd`, in a class that references field `JRlVn4f:LYyDSzU9d`. Ten further member references are verified (F004_TEXT_OVERRIDE_ANCHOR). Fails with F004_TEXT_LAYER_DRAW. Hook = start of the method: if the layer content is the text model and `TextOverride.has(text)`, our `TextOverride.draw` paints and returns, otherwise the original runs. After a KeyFlaw update re-find the method from the same string/call shapes.
- `patch_glyph_draw` (AbCk1.jGzDquGpG) never fires for plain text in 1.6.0 (see FINDINGS); it is harmless and kept only as an anchor for the original's per-glyph path.

## F-005 (added session 15)
- F005_SELECTOR_END_SWEEP: static method (Spec,long,long)->Spec in the preset class (sweeps SEL_END 0->100). Used by OUT presets like Pop Out. Distinct from the (Spec,J,J,Z) SEL_START sweep used by IN presets.
