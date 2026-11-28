#!/bin/bash
APK=$1; O=$2; PKG=com.motionsalt.saltyflaw
mkdir -p "$O"
adb install -r -g "$APK" > "$O/install.txt" 2>&1
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 20
snap(){ adb exec-out screencap -p > "$O/$1.png"; adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb pull /sdcard/u.xml "$O/$1.xml" >/dev/null 2>&1; }
adb shell input tap 540 2065; sleep 5
adb shell input tap 668 2021; sleep 10; snap 10_editor
# list clickable nodes with bounds for next-round planning
python3 - "$O/10_editor.xml" > "$O/10_nodes.txt" <<'PY'
import re,sys
x=open(sys.argv[1],encoding='utf-8').read()
for m in re.finditer(r'<node[^>]*>',x):
    n=m.group(0); g=lambda k:(re.search(k+'="([^"]*)"',n) or [None,''])[1]
    if g('clickable')=='true' or g('text') or g('content-desc'):
        print(g('text'),'|',g('content-desc'),'|',g('clickable'),'|',g('bounds'))
PY
adb logcat -d | grep -E "FATAL EXCEPTION" -A12 | head -60 > "$O/crash_lines.txt"
