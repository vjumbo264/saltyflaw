#!/bin/bash
A=$1; O=$2
wc -l "$A/smali/Dmla8.smali" "$A/smali/Qg2HQxDxJ.smali" > "$O/sizes.txt"
cp "$A/smali/Dmla8.smali" "$O/Dmla8.smali"
cp "$A/smali/Qg2HQxDxJ.smali" "$O/Qg2HQxDxJ.smali"
cp "$A/smali/HrxI1KMwi.smali" "$O/HrxI1KMwi.smali"
grep -n '^\.class\|^\.field\|^\.method' "$A/smali/zRCXmpJf.smali" > "$O/outline_zRCXmpJf.txt"
grep -n '^\.class\|^\.field\|^\.method' "$A/smali/pMq06i.smali" > "$O/outline_pMq06i.txt" 2>/dev/null
grep -rIl --include=*.smali -F 'LQg2HQxDxJ;' "$A"/smali* | sed "s#$A/##" > "$O/qg_users.txt"
