#!/bin/bash
# $1 = decompiled app dir, $2 = output dir. Round 1: text editor / text model / Flow animation.
A=$1; O=$2
ls "$A" > "$O/top.txt"; ls "$A" | grep smali > "$O/smali_dirs.txt"
grep -rIl --include=*.smali -i "flow" "$A"/smali* | head -80 > "$O/flow_files.txt"
grep -rIl --include=*.smali -E "TextLayer|TextEditor|textAnimation|TextAnimation" "$A"/smali* | head -120 > "$O/text_files.txt"
grep -rIn --include=*.xml -i "flow" "$A/res/values/strings.xml" | head -40 > "$O/flow_strings.txt"
