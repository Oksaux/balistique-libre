#!/usr/bin/env python3
"""Confronte le modele et l'analyse des paliers a de vrais tirs publies par un tireur (base/tirs_publics.txt, prive). Ces tirs n'ont servi a aucun calage.
Usage : .venv/bin/python moteur/valider_tireurs.py"""
import os,sys,tempfile,math,multiprocessing; from pathlib import Path
R=Path(__file__).resolve().parent.parent; os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',SANS_COMPTE='1',ARMES_DB=tempfile.mkdtemp()+'/x.db'); os.environ.pop('FABRICANTS_DB',None); sys.path[:0]=[str(R/'app'),str(R/'moteur')]
import numpy as np, serveur as S, carnet, paliers, calcul
FPS=.3048; GR=.06479891; L=[]
def lit(l):
    nom,cal,gr,pou,can,col,t,n,pts=l.split('|'); c=S.M['calibres'][cal]; o=[]
    for x in pts.split():
        q,v,e,k=map(float,(x+f':{n}' if x.count(':')<3 else x).split(':'))
        try: z=S.noyau(S.Recette(calibre=cal,poudre=pou,balle_gr=float(gr),charge_g=q*GR,canon_mm=float(can)*25.4,col_mm=c['col'] if col=='-' else float(col)*25.4))
        except calcul.Refus as r: print(f'  REFUS {nom} {q:g} gr : {r}',flush=True); continue
        o.append(dict(qgr=q,q=q*GR,v0=v*FPS,et=e*FPS,n=int(k),calc=z['v'],ev=z['ev'],P=z['P'],ep=z['ep'],pmax=c['pmax'],hors=z['hors']))
    return nom,cal,pou,float(gr),float(can)*25.4,None if t=='-' else (float(t)-32)/1.8,o
with multiprocessing.get_context('fork').Pool(6) as X: L=[s for s in X.map(lit,[l for l in (R/'base/tirs_publics.txt').read_text().splitlines() if l and l[0]!='#'],1) if s[6]]
T=[(100*(p['v0']/p['calc']-1),p,s) for s in L for p in s[6]]; E=np.array([x[0] for x in T])
print(f"{len(L)} series, {len(T)} charges, {sum(p['n'] for _,p,_ in T)} tirs")
print(f"VITESSE mesuree / calculee : mediane {np.median(E):+.1f} %, erreur typique {np.median(abs(E)):.1f} %, 90 % sous {np.quantile(abs(E),.9):.1f} %, pire {E[abs(E).argmax()]:+.1f} % ; dans la marge annoncee : {100*np.mean([abs(e)/100<=p['ev'] for e,p,_ in T]):.0f} %")
for k,n in((1,'calibre'),(2,'poudre')):
    print('par',n)
    for g in dict.fromkeys(s[k] for s in L): x=[(e,p) for e,p,s in T if s[k]==g]; a=np.array([e for e,_ in x]); print(f"  {g:22} {len(a):3} charges  ecart moyen {a.mean():+5.1f} %  de {a.min():+.1f} a {a.max():+.1f}  marge annoncee {100*np.mean([p['ev'] for _,p in x]):.0f} %  dedans {100*np.mean([abs(e)/100<=p['ev'] for e,p in x]):.0f} %")
print('PENTE et ANALYSE des paliers (3 charges et plus)'); D=[]; net=0; reg=0; nr=0
for nom,cal,pou,gr,can,t,o in L:
    e=np.mean([100*(p['v0']/p['calc']-1) for p in o]); 
    if len(o)<3: print(f'  {nom:24} {e:+5.1f} %'); continue
    A=paliers.analyse([dict(i=i+1,q=p['q'],v0=p['v0'],n=p['n'],et=p['et'],haut=p['calc']*(1+p['ev']),grp=None,cible=None,temp=t) for i,p in enumerate(o)]); q=np.array([p['q'] for p in o]); pc=np.polyfit(q,[p['calc'] for p in o],1)[0]/100; g=A['gain']; d=A.get('droite'); r=A.get('regularite'); net+=bool(d and d['net']); nr+=bool(r); reg+=bool(r and r['net']); D.append((g['v'],pc,g['bas']<=pc<=g['haut']))
    print(f"  {nom:24} {e:+5.1f} %  gain {g['v']:.1f} [{g['bas']:.1f} ; {g['haut']:.1f}] calcul {pc:.1f} m/s/cg"+(f"  HORS DROITE p={d['p']} palier {d['palier']} {d['ecart']:+.0f} m/s" if d and d['net'] else '')+(f"  regularite p={r['p']}" if r and r['net'] else '')+(f"  RAPIDE palier {A['rapide']}" if 'rapide' in A else ''))
D=np.array(D); print(f"gain mesure / calcule : mediane {np.median(D[:,0]/D[:,1]):.2f} ; calcul dans l'intervalle a 95 % : {int(D[:,2].sum())}/{len(D)} ; hors droite {net}/{len(D)} ; regularite differente {reg}/{nr}")
print('RECALAGE : premier palier connu, on predit les suivants'); a,b,dd=[],[],[]
for nom,cal,pou,gr,can,t,o in L:
    if len(o)<3: continue
    f=lambda p:dict(calibre=cal,poudre=pou,gr=gr,charge=p['q'],canon=can); p=o[0]; s=dict(n=p['n'],et=p['et'],moy=p['v0'])
    ref=dict(f(p),u=1,d=math.log(p['v0']/p['calc']),s2=carnet.bruit(s,'magnetique',t),sm=p['ev']/1.645,am='',se='')
    for p in o[1:]:
        z=carnet.recale(f(p),[ref],p['ev']/1.645); w=z[0] if z else 0; a.append(abs(p['v0']/p['calc']-1)); b.append(abs(p['v0']/(p['calc']*math.exp(w))-1)); dd.append(b[-1]<=1.645*(z[1] if z else p['ev']/1.645))
print(f"  erreur typique {100*np.median(a):.1f} % -> {100*np.median(b):.1f} % ; 90 % sous {100*np.quantile(a,.9):.1f} -> {100*np.quantile(b,.9):.1f} % ; dans la marge recalee {100*np.mean(dd):.0f} % ({len(b)} charges)")
print('PRESSION calculee au dessus du maximum :',', '.join(f"{s[0]} {p['qgr']:g} gr {p['P']:.0f}/{p['pmax']}" for _,p,s in T if p['pmax'] and p['P']>p['pmax']) or 'aucune')
print('hors domaine :',{(s[0],p['hors']) for _,p,s in T if p['hors']})
