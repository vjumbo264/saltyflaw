import re,sys,os,glob,subprocess
A,O=sys.argv[1],sys.argv[2]
def find(cls):
    for d in sorted(glob.glob(A+'/smali*')):
        p=f'{d}/{cls}.smali'
        if os.path.exists(p): return p
for c in ['pMq06i','L3FrbQtF4','rWL1s0','QLJR4fd','FTRF26y','dKqcFsrf']:
    p=find(c)
    if p: subprocess.run(['cp',p,O+'/'+c+'.smali'])
q=open(O+'/QLJR4fd.smali').read()
# unit class: what L3FrbQtF4.invoke returns
l=open(O+'/L3FrbQtF4.smali').read() if os.path.exists(O+'/L3FrbQtF4.smali') else ''
open(O+'/outline_L3FrbQtF4.txt','w').write('\n'.join(x for x in l.splitlines() if x.startswith(('.class','.method','.implements','.field','    sget-object','    return'))))
i=open(O+'/pMq06i.smali').read()
open(O+'/outline_pMq06i.txt','w').write(i[:3000])
# YAIuae method in rWL1s0
r=open(O+'/rWL1s0.smali').read()
m=re.search(r'\.method [^\n]*YAIuae\(.*?\.end method',r,re.S)
open(O+'/YAIuae_head.txt','w').write(m.group(0)[:6000] if m else 'none')
