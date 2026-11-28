#!/bin/bash
A=$1; O=$2
for G in TFkHPKbJ KtDdnD Zw7I0FD; do
  echo "== $G"; grep -rIn --include=*.smali "$G" "$A"/smali* | sed "s#$A/##" | head -8
done > "$O/callers_any.txt"
grep -n -A12 '^\.method public final TFkHPKbJ' "$A/smali/eayJpQT.smali" > "$O/getter_TFkHPKbJ.txt"
grep -n -A14 '^\.method public final A5OK1' "$A/smali/eayJpQT.smali" > "$O/getter_idx.txt"
cat "$A/smali/yia4sM.smali" | head -40 > "$O/iface_head.txt"
grep -c '' "$A/smali/yia4sM.smali" > "$O/iface_len.txt"
