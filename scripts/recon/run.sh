#!/bin/bash
A=$1; O=$2
sed -n 185,1712p "$A/smali/zRCXmpJf.smali" | grep -E 'const-string|# [-0-9.]+f|sput-object|const/(4|16|high16)|const ' > "$O/zRCXmpJf_clinit.txt"
for L in a 9; do echo "##### pswitch_$L"; awk -v s="    :pswitch_$L" '$0==s{f=1;next} f&&/^    :pswitch_[0-9a-f]+$/{exit} f{print}' "$A/smali/Dmla8.smali" | grep -E 'sget-object|invoke-(static|virtual)|# [-0-9.]+f|const-string|const-wide' | grep -v getClass; done > "$O/pop_builders.txt"
grep -n '^\.method.*Yyico227r\|^\.method.*W1zmcafL' "$A/smali/usaMvqbl.smali" > "$O/usa_methods.txt"
