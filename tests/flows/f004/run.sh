#!/bin/bash
# Runs inside the emulator. $1 = apk, $2 = out dir
APK=$1; O=$2; PKG=com.motionsalt.saltyflaw
mkdir -p "$O"
adb install -r -g "$APK" > "$O/install.txt" 2>&1
adb logcat -c
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1 > "$O/launch.txt" 2>&1
sleep 25
adb exec-out screencap -p > "$O/01_cold_start.png"
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb pull /sdcard/ui.xml "$O/01_ui.xml" >/dev/null 2>&1
shot(){ adb exec-out screencap -p > "$O/$1.png"; adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb pull /sdcard/u.xml "$O/$1.xml" >/dev/null 2>&1; }
adb shell input keyevent KEYCODE_HOME; sleep 2; adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 8
adb shell input tap 540 2065; sleep 6; shot 02_new_project_dialog
adb shell input tap 668 2021; sleep 10; shot 03_editor
# helper: tap the first UI node whose text/content-desc matches a regex (uiautomator dump -> bounds centre)
tap_text(){
  adb shell uiautomator dump /sdcard/t.xml >/dev/null 2>&1; adb pull /sdcard/t.xml "$O/t.xml" >/dev/null 2>&1
  python3 - "$1" "$O/t.xml" > "$O/tap_xy.txt" <<'PY'
import re,sys
pat=re.compile(sys.argv[1],re.I); x=open(sys.argv[2],encoding='utf-8',errors='ignore').read()
for m in re.finditer(r'<node [^>]*?(?:text|content-desc)="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',x):
    if pat.search(m.group(1)):
        a,b,c,d=map(int,m.groups()[1:]); print((a+c)//2,(b+d)//2); break
PY
  XY=$(cat "$O/tap_xy.txt"); if [ -n "$XY" ]; then adb shell input tap $XY; echo "tapped '$1' at $XY" >> "$O/steps.txt"; else echo "NOT FOUND '$1'" >> "$O/steps.txt"; fi
}


# F-004 flow (v2): normal text selection + EXISTING controls. No Highlight parts window any more.
adb shell input tap 396 2068; sleep 4; shot 10_text_added
adb shell input tap 1014 1678; sleep 3; shot 11_edit_open
adb shell input keyevent KEYCODE_MOVE_END; adb shell input keyevent --longpress KEYCODE_DEL; sleep 1
adb shell input text "Hello%sWorld"; sleep 2; shot 12_typed
# select the word "World" with a double tap on the right half of the field text
# real selection: long-press on the word "World" in the input field (real px ~ (402,1434)); Shift+Left only made an IME composing underline
adb shell input swipe 402 1434 402 1434 900; sleep 2; shot 13_selected
adb shell input keyevent KEYCODE_BACK; sleep 2; shot 14_after_back
adb shell input tap 489 1551; sleep 3; shot 15_style_tab
adb shell input tap 647 1663; sleep 3; shot 16_fill_yellow
adb shell input tap 970 1551; sleep 2; adb shell input tap 489 1551; sleep 3; shot 17_after_tab_switch
# force a repaint: seek the playhead on the ruler, then back (is the preview just cached?)
adb shell input tap 900 1260; sleep 3; shot 17b_seek
adb shell input tap 560 1260; sleep 3; shot 17c_seek_back
# weight + font on the same remembered range
adb shell input tap 254 1551; sleep 3; shot 19_text_tab
adb shell input tap 919 1945; sleep 3; shot 20_semibold
adb shell input tap 350 1837; sleep 3; shot 21_font_picker
adb shell input tap 230 2060; sleep 4; shot 22_serif
# size on the same remembered range: tap the Size slider further right (twice), screenshot each
adb shell input tap 66 1581; sleep 3; shot 22b_back_to_text_tab
adb shell input tap 760 2051; sleep 3; shot 23_size_up1
adb shell input tap 900 2051; sleep 3; shot 24_size_up2
# export: deselect the layer (tap empty timeline), then Export top-right
adb shell input tap 700 1500; sleep 3; shot 35_deselect
adb shell input tap 957 215; sleep 4; shot 36_export_dialog
adb shell input tap 216 678; sleep 1
adb shell input tap 783 2064; sleep 15; shot 37_exporting
sleep 15; adb shell input tap 783 2064; sleep 10; shot 
for i in 1 2 3 4 5 6; do adb shell find /sdcard -name '*.mp4' -mmin -20 2>/dev/null | grep -v rec.mp4 > "$O/exported.txt"; [ -s "$O/exported.txt" ] && break; sleep 5; done
F=$(head -1 "$O/exported.txt" | tr -d '\r'); [ -n "$F" ] && adb pull "$F" "$O/export.mp4" > "$O/pull.txt" 2>&1
adb logcat -d | grep -i "SaltyFlaw" | tail -20 > "$O/sf_log.txt"
adb logcat -d > "$O/logcat.txt"
grep -E "FATAL EXCEPTION|AndroidRuntime|SaltyFlaw" "$O/logcat.txt" | head -80 > "$O/crash_lines.txt"
adb shell dumpsys package $PKG | grep -E "versionName|versionCode" > "$O/version.txt"
