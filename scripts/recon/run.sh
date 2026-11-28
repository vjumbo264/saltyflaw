#!/bin/bash
A=$1; O=$2
cp "$A/smali/C8eVEIl.smali" "$O/C8eVEIl.smali"
for f in jsP2owN z2LjyzOcW C9ptsmgBM; do
  wc -l "$A/smali/$f.smali" >> "$O/sizes.txt"
  grep -n '^\.class\|^\.super\|^\.implements\|^\.field\|^\.method' "$A/smali/$f.smali" | head -100 > "$O/outline_$f.txt"
done
for k in '"shimmer"' '"jitter"' '"pop_in"' '"fade_up"' '"typewriter"' '"color_sweep"'; do
  echo "== $k"; grep -rIl --include=*.smali -F -- "$k" "$A"/smali* | sed "s#$A/##"
done > "$O/anim_id_users.txt"
