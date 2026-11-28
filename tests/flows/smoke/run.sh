#!/bin/bash
APK=$1; O=$2; PKG=com.motionsalt.saltyflaw
mkdir -p "$O"
adb install -r -g "$APK" > "$O/install.txt" 2>&1
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 20
snap(){ adb exec-out screencap -p > "$O/$1.png"; adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb pull /sdcard/u.xml "$O/$1.xml" >/dev/null 2>&1; }
snap 01_home
# tap NEW PROJECT (about 50% x, 92% y on 1080x2340)
adb shell input tap 540 2065; sleep 6; snap 02_after_new_project
adb shell input tap 540 1200; sleep 4; snap 03_after_tap2
adb logcat -d | grep -E "FATAL EXCEPTION" -A12 | head -60 > "$O/crash_lines.txt"
