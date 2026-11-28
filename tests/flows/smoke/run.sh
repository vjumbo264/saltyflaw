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
# F-003: grid popup -> ONE "Channel view" row -> dropdown (Normal/Red/Green/Blue/Alpha)
px(){ python3 - "$O/$1.png" ${2:-300} ${3:-600} >> "$O/steps.txt" <<'PY'
import sys,struct,zlib
# tiny PNG pixel reader (8-bit RGB/RGBA, non-interlaced) so the flow can assert grayscale without Pillow
d=open(sys.argv[1],'rb').read(); x0,y0=int(sys.argv[2]),int(sys.argv[3]); p=8; idat=b''
while p<len(d):
    n,=struct.unpack('>I',d[p:p+4]); k=d[p+4:p+8]; c=d[p+8:p+8+n]; p+=12+n
    if k==b'IHDR': w,h,bd,ct=struct.unpack('>IIBB',c[:10])
    elif k==b'IDAT': idat+=c
raw=zlib.decompress(idat); bpp=4 if ct==6 else 3; st=w*bpp; prev=bytearray(st); rows=[]; q=0
for y in range(h):
    f=raw[q]; line=bytearray(raw[q+1:q+1+st]); q+=1+st
    for i in range(st):
        a=line[i-bpp] if i>=bpp else 0; b=prev[i]; cc=prev[i-bpp] if i>=bpp else 0
        if f==1: line[i]=(line[i]+a)&255
        elif f==2: line[i]=(line[i]+b)&255
        elif f==3: line[i]=(line[i]+((a+b)>>1))&255
        elif f==4:
            pa=abs(b-cc); pb=abs(a-cc); pc=abs(a+b-2*cc)
            pr=a if pa<=pb and pa<=pc else (b if pb<=pc else cc)
            line[i]=(line[i]+pr)&255
    prev=line
    if y==y0: print('PIXEL',sys.argv[1].split('/')[-1],tuple(line[x0*bpp:x0*bpp+3])); break
PY
}
adb shell input tap 62 1179; sleep 3; shot 04_grid_popup
tap_text "^Channel view"; sleep 2; shot 04b_dropdown_open
tap_text "^Red( +✓)?$"; sleep 3; shot 04c_channel_red; px 04c_channel_red
adb shell input tap 540 600; sleep 2; adb shell input tap 62 1179; sleep 3; tap_text "^Channel view"; sleep 2; tap_text "^Green( +✓)?$"; sleep 3; shot 04c2_channel_green; px 04c2_channel_green
adb shell input tap 540 600; sleep 2; adb shell input tap 62 1179; sleep 3; tap_text "^Channel view"; sleep 2; tap_text "^Blue( +✓)?$"; sleep 3; shot 04d_channel_blue; px 04d_channel_blue
adb shell input tap 540 600; sleep 2; adb shell input tap 62 1179; sleep 3; tap_text "^Channel view"; sleep 2; tap_text "^Alpha( +✓)?$"; sleep 3; shot 04e_channel_alpha; px 04e_channel_alpha; echo "ALPHA-OUTSIDE (expect 0,0,0 = transparent):" >> "$O/steps.txt"; px 04e_channel_alpha 540 260
adb shell input tap 540 600; sleep 2; adb shell input tap 62 1179; sleep 3; tap_text "^Channel view"; sleep 2; tap_text "^Normal( +✓)?$"; sleep 3; shot 04f_channel_normal; px 04f_channel_normal
adb shell input tap 540 600; sleep 2; shot 05_after_dismiss
# F-002: long-press Mark (1.6 s)
adb shell input swipe 297 1179 297 1179 1600; sleep 3; shot 06_mark_longpress
adb logcat -d > "$O/logcat.txt"
grep -E "FATAL EXCEPTION|AndroidRuntime|saltyflaw|SaltyFlaw" "$O/logcat.txt" | head -80 > "$O/crash_lines.txt"
adb shell pidof $PKG > "$O/pid.txt" 2>&1
adb shell dumpsys package $PKG | grep -E "versionName|versionCode" > "$O/version.txt"

adb logcat -d -s SaltyFlaw:V AndroidRuntime:E > "$O/hook_lines.txt"
