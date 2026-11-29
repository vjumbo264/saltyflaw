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
# F-005 flow: text layer -> Animator tab -> Add Animator -> Text Explosion -> scrub
adb shell input tap 396 2068; sleep 4; shot 10_text_added
adb shell input tap 962 1551; sleep 3; shot 11_animator_tab
tap_text "^Add Animator$"; sleep 3; shot 12_add_animator
adb shell input swipe 540 2100 540 1700 400; sleep 1
adb shell input tap 540 2140; sleep 3; shot 12b_presets
for i in 1 2 3 4 5 6 7 8 9 10; do
  adb shell uiautomator dump /sdcard/t.xml >/dev/null 2>&1; adb pull /sdcard/t.xml "$O/t.xml" >/dev/null 2>&1
  XY=$(python3 - "$O/t.xml" <<'PY2'
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read()
for m in re.finditer(r'<node [^>]*?text="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',x):
    if 'explosion' in m.group(1).lower():
        a,b,c,d=map(int,m.groups()[1:])
        if c>a and d>b and 1150<(b+d)//2<2250: print((a+c)//2,(b+d)//2); break
PY2
)
  if [ -n "$XY" ]; then adb shell input tap $XY; echo "tapped Explosion at $XY (scroll $i)" >> "$O/steps.txt"; break; fi
  adb shell input swipe 540 2100 540 1500 500; sleep 1
done
sleep 2
shot 13_after_pick
shot 14_applied
adb shell input swipe 900 1420 300 1420 500; sleep 2; shot 15_scrub1
adb shell input swipe 900 1420 300 1420 500; sleep 2; shot 16_scrub2
adb shell input swipe 900 1420 700 1420 400; sleep 2; shot 17_scrub3a
adb shell input swipe 900 1420 750 1420 400; sleep 2; shot 17_scrub3b
adb shell input swipe 900 1420 750 1420 400; sleep 2; shot 17_scrub3c
adb shell input swipe 900 1420 750 1420 400; sleep 2; shot 17_scrub3d
adb shell input swipe 900 1420 300 1420 500; sleep 2; shot 18_scrub_end
adb logcat -d | grep -i "SaltyFlaw" | tail -20 > "$O/sf_log.txt"
adb logcat -d > "$O/logcat.txt"
grep -E "FATAL EXCEPTION" -A8 "$O/logcat.txt" | head -30 > "$O/crash_lines.txt"
adb shell dumpsys package $PKG | grep -E "versionName|versionCode" > "$O/version.txt"
