"""Chute de balle : app/vol.py contre les trajectoires publiees par Hornady (26 munitions, lunette a 1,5 pouce)."""
import json,re,sys,math; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'app'))
import numpy as np; from vol import trajectoire,vol
E=[]
for k,d in json.load(open(R/'sources/munitions/extrait.json')).items():
    q=lambda t:{int(m or 0):float(x) for m,x in re.findall(r'data-label="(?:(\d+) YD|Muzzle) '+t+r'">\s*(-?[\d.]+)<',(d['ballistics'] or '').replace(',',''))}
    v,y=q('Velocity'),q('Trajectory'); z=[u for u in y if u and y[u]==0]
    if not z or not d['ball_coef'] or y.get(0,-1.5)!=-1.5: print('ignoree',k,y); continue
    x,Y,_,V,t=trajectoire(v[0]*.3048,d['ball_coef'],'G1',max(y)*.9144,z[0]*.9144,.0381,pas=.9144)
    r=[(u,y[u],Y[u]/.0254) for u in sorted(y) if u and u!=z[0]]; E+=[(k,u,a,b,(b-a)*.0254/(u*.9144)*1000) for u,a,b in r]
    print('%-46s zero %d yd  %s'%(k[:46],z[0],'  '.join('%d: %.1f / %.1f'%x for x in r)))
g=np.array([abs(e[4]) for e in E if 'american-gunner' not in e[0]]); print('ecart (mrad), hors American Gunner : median %.3f, 90e centile %.3f, max %.3f, n=%d'%(np.median(g),np.quantile(g,.9),g.max(),len(g)))
print('plus grands :',[(e[0][:30],e[1],round(e[4],2)) for e in sorted(E,key=lambda e:-abs(e[4]))[:6]])
x,Y,Z,V,t=trajectoire(820,.5,'G1',800,100,vent=5); print('vent 5 m/s a 800 m : derive %.3f m, regle du retard %.3f m'%(Z[-1],5*(t[-1]-800/820)))
a=vol(820,.5,'G1',800)[1][-1,0]; print('vitesse a 800 m : %.1f contre %.1f (calcul a plat)'%(trajectoire(820,.5,'G1',800,100)[3][-1],a))
for w in(2.,.5): print('pas',w,'chute 1000 m',trajectoire(820,.5,'G1',1000,100,pas=w)[1][-1].round(4))
import time; s=time.time(); trajectoire(820,.5,'G1',1000,100); print('duree %.0f ms'%(1000*(time.time()-s)))
