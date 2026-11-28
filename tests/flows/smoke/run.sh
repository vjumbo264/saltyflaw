#!/bin/bash
APK=$1; O=$2; PKG=com.motionsalt.saltyflaw
mkdir -p "$O"
adb install -r -g "$APK" > "$O/install.txt" 2>&1
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 20
snap(){ adb exec-out screencap -p > "$O/$1.png"; adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb pull /sdcard/u.xml "$O/$1.xml" >/dev/null 2>&1; }
adb shell input tap 540 2065; sleep 5
adb shell input tap 668 2021; sleep 10
# F-003: tap the Grid & guides button
adb shell input tap 62 1179; sleep 3; snap 20_grid_tap
adb shell input keyevent KEYCODE_BACK; sleep 2
# F-002: long-press the Mark button
adb shell input swipe 297 1179 297 1179 1500; sleep 3; snap 21_mark_longpress
adb shell input keyevent KEYCODE_BACK; sleep 2
# tap Mark once
adb shell input tap 297 1179; sleep 2; snap 22_mark_tap
# add Text layer
adb shell input tap 396 2065; sleep 4; snap 23_text_added
adb logcat -d | grep -E "FATAL EXCEPTION" -A12 | head -60 > "$O/crash_lines.txt"
adb logcat -d | grep -i "saltyflaw\|SaltyFlaw" | grep -v "PACKAGE\|installd\|MediaProvider" | head -60 > "$O/mod_log.txt"
