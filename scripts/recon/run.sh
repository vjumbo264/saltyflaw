#!/bin/bash
A=$1; O=$2
for k in '"Pinch to zoom"' '"Zoom and pan with two fingers"' '"Hairline"' '"Grid &amp; guides' '"Grid & guides' '"Mark"' '"Cells"'; do
  echo "== $k"; grep -rIl --include=*.smali -F -- "$k" "$A"/smali* | sed "s#$A/##"
done > "$O/ui_files.txt"
grep -n -i "pinch\|grid_guides\|\"mark\"\|Mark$" "$A/res/values/strings.xml" | head -20 > "$O/res.txt"
for f in $(grep -rIl --include=*.smali -F '"Pinch to zoom"' "$A"/smali*); do
  b=$(basename $f .smali); wc -l $f >> "$O/sizes.txt"
  grep -n '^\.class\|^\.method\|^\.implements' $f | head -40 > "$O/outline_$b.txt"
  grep -n 'const-string' $f | head -60 > "$O/strings_$b.txt"
done
for f in $(grep -rIl --include=*.smali -F '"Mark"' "$A"/smali* | head -6); do b=$(basename $f .smali); grep -n -B3 -A3 -F '"Mark"' $f | head -50 > "$O/mark_$b.txt"; done
