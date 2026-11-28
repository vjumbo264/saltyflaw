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
# F-003 first: tap grid button, look for channel view panel
adb shell input tap 62 1179; sleep 3; shot 04_grid_popup
# F-003: switch on the Channel view row, expect the chooser dialog; pick Red
adb shell input tap 590 1725; sleep 2; shot 04b_channel_chooser
adb shell input tap 540 1107; sleep 2; shot 04c_channel_pick
adb shell input tap 540 600; sleep 2; shot 05_after_dismiss
# F-002: long-press Mark (1.6 s)
adb shell input swipe 297 1179 297 1179 1600; sleep 3; shot 06_mark_longpress
adb logcat -d > "$O/logcat.txt"
grep -E "FATAL EXCEPTION|AndroidRuntime|saltyflaw|SaltyFlaw" "$O/logcat.txt" | head -80 > "$O/crash_lines.txt"
adb shell pidof $PKG > "$O/pid.txt" 2>&1
adb shell dumpsys package $PKG | grep -E "versionName|versionCode" > "$O/version.txt"

adb logcat -d -s SaltyFlaw:V AndroidRuntime:E > "$O/hook_lines.txt"
