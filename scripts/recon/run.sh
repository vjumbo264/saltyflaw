#!/bin/bash
A=$1; O=$2; S="$A/smali/eayJpQT.smali"
fld(){ grep -n -B2 -F "$1" "$S" | grep -o 'sput-object [^,]*, LeayJpQT;->[A-Za-z0-9_]*' | head -1 | sed 's/.*->//'; }
FM=$(grep -n -A1 'const-string v[0-9]*, "Mark"$' "$S" | grep -o 'LeayJpQT;->[A-Za-z0-9_]*' | head -1 | sed 's/.*->//')
FP=$(grep -n -A1 'const-string v[0-9]*, "Pinch to zoom"$' "$S" | grep -o 'LeayJpQT;->[A-Za-z0-9_]*' | head -1 | sed 's/.*->//')
FG=$(grep -n -A1 'const-string v[0-9]*, "Grid & guides' "$S" | grep -o 'LeayJpQT;->[A-Za-z0-9_]*' | head -1 | sed 's/.*->//')
echo "fields mark=$FM pinch=$FP gridguides=$FG" > "$O/fields.txt"
for F in $FM $FP $FG; do
  G=$(awk -v f="$F" '/^\.method public final [A-Za-z0-9_]+\(\)Ljava\/lang\/String;/{m=$0} index($0,"LeayJpQT;->" f ":"){ if(m!="")print m}' "$S" | head -1 | sed 's/.*final \([A-Za-z0-9_]*\)().*/\1/')
  echo "$F -> getter $G" >> "$O/fields.txt"
  [ -n "$G" ] && grep -rIl --include=*.smali -F "->$G()Ljava/lang/String;" "$A"/smali* | sed "s#$A/##" > "$O/callers_$G.txt"
done
