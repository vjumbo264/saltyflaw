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
# give the preview something to show: a Solid layer (bottom bar)
adb shell input tap 551 2065; sleep 3; shot 03b_solid_dialog
tap_text "^(add|create|ok|done|confirm|apply)$"; sleep 3; shot 03c_solid_added
# F-003: grid popup -> Channel view section (own icon, switch row + Red/Green/Blue/Alpha rows)
adb shell input tap 62 1179; sleep 3; shot 04_grid_popup
tap_text "^Channel view"; sleep 2; shot 04b_channel_on
tap_text "^Green channel"; sleep 2; shot 04c_channel_green
tap_text "^Blue channel"; sleep 2; shot 04d_channel_blue
tap_text "^Alpha channel"; sleep 2; shot 04e_channel_alpha
tap_text "^Alpha channel"; sleep 2; shot 04f_channel_off
adb shell input tap 540 600; sleep 2; shot 05_after_dismiss
# F-002: long-press Mark (1.6 s)
adb shell input swipe 297 1179 297 1179 1600; sleep 3; shot 06_mark_longpress
adb logcat -d > "$O/logcat.txt"
grep -E "FATAL EXCEPTION|AndroidRuntime|saltyflaw|SaltyFlaw" "$O/logcat.txt" | head -80 > "$O/crash_lines.txt"
adb shell pidof $PKG > "$O/pid.txt" 2>&1
adb shell dumpsys package $PKG | grep -E "versionName|versionCode" > "$O/version.txt"

adb logcat -d -s SaltyFlaw:V AndroidRuntime:E > "$O/hook_lines.txt"
