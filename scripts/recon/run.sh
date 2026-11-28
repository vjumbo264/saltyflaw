#!/bin/bash
A=$1; O=$2
cp "$A/smali/inzykU.smali" "$A/smali/QLJR4fd.smali" "$O/"
grep -n '^\.class\|^\.method\|^\.implements\|^\.field' "$A/smali/inzykU.smali" > "$O/outline_inzykU.txt"
grep -n '^\.class\|^\.method\|^\.implements\|^\.field' "$A/smali/QLJR4fd.smali" > "$O/outline_QLJR4fd.txt"
for f in $(grep -rIl --include=*.smali -F 'LinzykU;' "$A"/smali* | head -8); do echo $f; done > "$O/inzykU_users.txt"
for f in $(grep -rIl --include=*.smali -F 'LQLJR4fd;' "$A"/smali* | head -8); do echo $f; done > "$O/QLJR4fd_users.txt"
