import re,sys,os,glob,subprocess
A,O=sys.argv[1],sys.argv[2]
src=open(A+'/smali/eayJpQT.smali',encoding='utf8').read()
targets=["Pinch to zoom","Zoom and pan with two fingers","Hairline","Cells","Mark","Grid & guides","Resize preview (double tap to reset)","Thickness","Full"]
# field for each target string
fields={}
for m in re.finditer(r'const-string v\d+, "((?:[^"\\]|\\.)*)"\s+sput-object v\d+, LeayJpQT;->(\w+):',src):
    fields.setdefault(m.group(1).replace('&amp;','&'),[]).append(m.group(2))
# getters
meths=re.split(r'\n(?=\.method )',src)
getter={}
for b in meths:
    h=re.match(r'\.method [^\n]*? (\w+)\(\)Ljava/lang/String;',b)
    if not h: continue
    for fn in re.findall(r'(?:sget-object|iget-object) [^\n]*LeayJpQT;->(\w+):Ljava/lang/String;',b):
        getter.setdefault(fn,[]).append(h.group(1))
out=open(O+'/r14.txt','w')
for t in targets:
    fs=fields.get(t,[])
    out.write(f'== {t!r} fields={fs}\n')
    for f in fs:
        for g in getter.get(f,[]):
            out.write(f'  getter {g}\n')
            r=subprocess.run(['grep','-rIl','--include=*.smali','-E',f'(yia4sM|eayJpQT);->{g}\\(\\)',*glob.glob(A+'/smali*')],capture_output=True,text=True)
            for fl in r.stdout.split():
                out.write('    user '+fl.replace(A+'/','')+'\n')
out.close()
