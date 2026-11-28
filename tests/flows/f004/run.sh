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
adb shell input tap 540 2065; sleep 4; shot 02_new_project_dialog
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

# F-004 recon/flow: add a Text layer, look at what the editor offers, then try to open the text editor
adb shell input tap 396 2068; sleep 4; shot 10_text_added
tap_text "^(add|create|ok|done|confirm|apply)$"; sleep 3; shot 11_text_after_ok
# tap the text in the preview (centre of the preview area)
adb shell input tap 540 700; sleep 3; shot 12_tap_preview_text
adb shell input tap 540 700; sleep 3; shot 13_tap_preview_again
# double tap
adb shell input tap 540 700; adb shell input tap 540 700; sleep 3; shot 14_double_tap
# look for text-editing entry points in the property panel
tap_text "^(Text|Edit text|Edit|Content|Teks)$"; sleep 3; shot 15_edit_entry
adb logcat -d > "$O/logcat.txt"
grep -E "FATAL EXCEPTION|AndroidRuntime|SaltyFlaw" "$O/logcat.txt" | head -80 > "$O/crash_lines.txt"
adb shell dumpsys package $PKG | grep -E "versionName|versionCode" > "$O/version.txt"
