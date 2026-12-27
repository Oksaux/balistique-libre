#!/usr/bin/env python3
"""Compare app/vol.py aux tableaux Hornady (pages publiques de munitions, distances en yards)."""
import re,json,sys,glob,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'app')); from vol import vol
A=[];n=0
for f in sorted(glob.glob(str(R/'sources/munitions/*.html'))):
    r=open(f,errors='replace').read(); m=re.search(r'var item = ',r)
    if not m: print('illisible',f); continue
    d,_=json.JSONDecoder().raw_decode(r[m.end():]); n+=1
    if '-v' in sys.argv and n==1: print(json.dumps(d)[:2500])
    txt=json.dumps(d); A.append((Path(f).stem,d))
json.dump({k:d for k,d in A},open(R/'sources/munitions/extrait.json','w'))
E=[]; loi={1:'G1',2:'G7',7:'G7'}
for k,d in A:
    q=lambda t:{int(m or 0):float(x) for m,x in re.findall(r'data-label="(?:(\d+) YD|Muzzle) '+t+r'">\s*([\d.]+)<',(d['ballistics'] or '').replace(',',''))}
    v,e=q('Velocity'),q('Energy')
    if len(v)<3 or not d['ball_coef']: print('incomplet',k,len(v),d['ball_coef']); continue
    X=sorted(v); x,V=vol(v[0]*.3048,d['ball_coef'],loi.get(d['ball_coef_type'],'G1'),max(X)*.9144,pas=.9144/2); r=[(u,V[int(round(u*2)),0]/.3048/v[u]-1) for u in X[1:]]
    en=[.5*d['weight']/15432.358*(v[u]*.3048)**2/1.3558179/e[u]-1 for u in X if u in e]
    E+=[(k,u,z,v[u]) for u,z in r]; print('%-50s BC %.3f type %s  %s | energie max %.1f%%'%(k[:50],d['ball_coef'],d['ball_coef_type'],' '.join('%d:%+.1f%%'%(u,100*z) for u,z in r),100*max(map(abs,en))))
z=np.array([a[2] for a in E]); print('ecart median |e| %.2f%%, max %.1f%%, n=%d'%(100*np.median(abs(z)),100*max(abs(z)),len(z)))
s_=np.array([a[3]<1300 for a in E]); print('sous 1300 pieds/s : median %.2f%% max %.1f%% n=%d'%(100*np.median(abs(z[s_])),100*max(abs(z[s_])),s_.sum()))
