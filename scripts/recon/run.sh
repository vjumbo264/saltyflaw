#!/bin/bash
A=$1; O=$2
for k in '"Slide Amount"' '"Wave Width"' '"Typewriter"' '"Fade In/Out"' '"Slide In Words"' '"Flower"' '"Slide Spread"' '"Fade Curve"'; do
  echo "== $k"; grep -rIl --include=*.smali -F -- "$k" "$A"/smali* | sed "s#$A/##"
done > "$O/anim_files.txt"
for f in m70xm3EiE eayJpQT; do
  wc -l "$A/smali/$f.smali" >> "$O/sizes.txt"
  grep -n -B30 -A60 -F '"Flow"' "$A/smali/$f.smali" | head -400 > "$O/flow_ctx_$f.txt"
  grep -n '^\.class\|^\.super\|^\.field\|^\.method' "$A/smali/$f.smali" | head -150 > "$O/outline_$f.txt"
done
