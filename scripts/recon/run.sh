#!/bin/bash
A=$1; O=$2
for f in TO2NJ7D37 Z7gJwYD3 C8eVEIl k644sRhRo; do
  wc -l "$A/smali/$f.smali" >> "$O/sizes.txt"
  grep -n '^\.class\|^\.super\|^\.implements\|^\.field\|^\.method' "$A/smali/$f.smali" | head -80 > "$O/outline_$f.txt"
done
head -260 "$A/smali/TO2NJ7D37.smali" > "$O/TO2NJ7D37_head.txt"
grep -n 'const-string' "$A/smali/TO2NJ7D37.smali" | head -120 > "$O/TO2NJ7D37_strings.txt"
grep -n 'const-string' "$A/smali/C8eVEIl.smali" | head -120 > "$O/C8eVEIl_strings.txt"
grep -rIl --include=*.smali -E 'LTO2NJ7D37;|LC8eVEIl;|LNOWWp0;' "$A"/smali* | sed "s#$A/##" > "$O/consumers.txt"
cat "$A/smali/NOWWp0.smali" | head -150 > "$O/NOWWp0.txt"
