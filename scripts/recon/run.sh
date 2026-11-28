#!/bin/bash
A=$1; O=$2
for G in TFkHPKbJ KtDdnD Zw7I0FD; do
  echo "== $G"; grep -rIl --include=*.smali -F "Lyia4sM;->$G()" "$A"/smali* | sed "s#$A/##"
done > "$O/iface_callers.txt"
for G in TFkHPKbJ KtDdnD Zw7I0FD; do
  for f in $(grep -rIl --include=*.smali -F "Lyia4sM;->$G()" "$A"/smali* | head -3); do b=$(basename $f .smali)
    wc -l $f >> "$O/sizes.txt"
    grep -n -B12 -A12 -F "Lyia4sM;->$G()" $f | head -80 > "$O/ctx_${G}_$b.txt"
  done
done
