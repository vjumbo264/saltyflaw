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
adb logcat -d > "$O/logcat.txt"
grep -E "FATAL EXCEPTION|AndroidRuntime|saltyflaw|SaltyFlaw" "$O/logcat.txt" | head -80 > "$O/crash_lines.txt"
adb shell pidof $PKG > "$O/pid.txt" 2>&1
adb shell dumpsys package $PKG | grep -E "versionName|versionCode" > "$O/version.txt"
