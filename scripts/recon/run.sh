#!/bin/bash
A=$1; O=$2
python3 - "$A" "$O" <<'PY'
import sys,glob,re
A,O=sys.argv[1:3]
n=0
for f in sorted(glob.glob(A+'/smali*/*.smali')):
    L=open(f,encoding='utf8').read().split('\n')
    for i,l in enumerate(L):
        if 'new-instance' in l and 'LinzykU;' in l:
            n+=1
            open(f'{O}/inzykU_site_{n}_{f.split("/")[-1]}.txt','w').write('\n'.join(L[max(0,i-30):i+70]))
open(O+'/sites.txt','w').write(str(n))
PY
