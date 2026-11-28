#!/bin/bash
A=$1; O=$2
for k in '"Flow"' 'fontFamily' 'textAnimation' 'animationType' 'letterSpacing' 'outlineWidth' 'strokeWidth' 'text_layer' 'TextLayer' 'textColor' 'typeface' 'Typeface' 'Explosion' 'explode' 'Spannable' 'SpannableString' 'TextField' 'BasicTextField'; do
  echo "== $k"; grep -rIl --include=*.smali -F -- "$k" "$A"/smali* | sed "s#$A/##" | head -15
done > "$O/keyword_files.txt"
grep -rIhn --include=*.smali 'const-string.*"\(Flow\|flow\|Wave\|Typewriter\|Fade\|Slide\|Bounce\)[^"]*"' "$A"/smali* | sort | uniq -c | sort -rn | head -40 > "$O/anim_strings.txt"
grep -n -i "flow\|animation\|font\|text_" "$A/res/values/strings.xml" | head -80 > "$O/res_strings.txt"
grep -rIl --include=*.json -i "flow" "$A/assets" 2>/dev/null | head > "$O/asset_json.txt"
