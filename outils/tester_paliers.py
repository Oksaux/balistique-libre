#!/usr/bin/env python3
"""Verifie app/paliers.py : valeurs des tables de statistique, puis taux de fausses alertes et de detection sur des tirs simules. Usage : .venv/bin/python outils/tester_paliers.py"""
import os
for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
import multiprocessing,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app')); import paliers as P
ko=0
def v(n,x):
    global ko; ko+=not x; print('  ok ' if x else 'ECHEC',n)
pres=lambda a,b,t=2e-3:abs(a/b-1)<t
v('tables : Student',all(pres(P.t95(n),t) for n,t in((1,12.706),(5,2.571),(28,2.048),(120,1.980))))
v('tables : khi-deux',all(pres(P._chi2(p,n),x) for p,n,x in((.025,2,.05064),(.975,2,7.3778),(.025,4,.48442),(.975,4,11.1433),(.975,29,45.722))))
v('tables : Fisher',all(abs(P.p_fisher(f,a,b)-.05)<2e-4 for f,a,b in((4.4940,1,16),(2.7763,4,24),(161.448,1,1),(3.0088,4,16))))
Q=[.42,.44,.46,.48,.50]
def tire(g,n=5,saut=0,ou=2,et=(4,)*5,taille=(1,)*5):
    L=[]
    for i,q in enumerate(Q):
        V=g.normal(600+900*(q-.42)+(saut if i==ou else 0),et[i],n); z=g.standard_normal((2,n))*taille[i]
        L.append(dict(i=i+1,q=q,v0=V.mean(),n=n,et=V.std(ddof=1),haut=9999,grp=float(np.ptp(z,axis=1).prod()),cible=100,temp=15))
    return P.analyse(L)
def lot(a): graine,nb,k=a; g=np.random.default_rng(graine); return [tire(g,**k) for _ in range(nb)]
LOTS=[(i,250,{}) for i in range(6)]+[(10,200,dict(n=10,saut=10)),(11,200,dict(n=10,et=(4,4,4,4,16))),(12,200,dict(n=10,taille=(1,1,1,1,3))),(13,200,dict(n=10,saut=15,ou=4)),(14,200,dict(n=10,saut=15,ou=0))]
with multiprocessing.get_context('fork').Pool(min(4,os.cpu_count() or 1)) as p: S=p.map(lot,LOTS,chunksize=1)
R=sum(S[:6],[])
for k in('droite','regularite','groupement'): t=sum(r[k]['net'] for r in R)/len(R); v(f'hasard seul, {k} : {100*t:.1f} % de fausses alertes (5 attendu)',.033<t<.069)
t=sum(r['gain']['bas']<=9<=r['gain']['haut'] for r in R)/len(R); v(f'gain vrai dans l intervalle : {100*t:.1f} % (95 attendu)',.933<t<.967)
t=sum(r['droite']['net'] and r['droite']['palier']==3 for r in S[6])/200; v(f'vrai decrochement de 10 m/s, 10 tirs : trouve {100*t:.0f} %',t>.8)
t=sum(r['regularite']['net'] for r in S[7])/200; v(f'ecart-type quadruple, 10 tirs : trouve {100*t:.0f} %',t>.9)
t=sum(r['groupement']['net'] for r in S[8])/200; v(f'groupement triple en largeur, 10 tirs : trouve {100*t:.0f} %',t>.9)
for i,k in((9,5),(10,1)): t=sum(r['droite']['net'] and r['droite']['palier']==k and abs(r['droite']['ecart']-15)<8 for r in S[i])/200; v(f'decrochement au palier {k}, en bout d escalier : bon palier et bon ecart {100*t:.0f} %',t>.8)
g=np.random.default_rng(5)
W=[sum(P.p_fisher(max(a,b)/min(a,b),n-1,n-1)*2<.05 for a,b in zip(g.chisquare(n-1,3000),2.25*g.chisquare(n-1,3000)))/3000 for n in(5,50)]; v(f'ecarts-types dans un rapport de 1,5 : vus {100*W[0]:.0f} % du temps avec 5 tirs, {100*W[1]:.0f} % avec 50',W[0]<.2 and .7<W[1]<.9)
x=[dict(i=i+1,q=Q[i],v0=600+i,n=1,et=None,haut=9999 if i<1 else 600.5,grp=None,cible=None,temp=i*9) for i in range(3)]
r=P.analyse(x); v('un tir par palier : rien n est conclu, vitesse trop haute signalee des le premier palier',r['rapide']==2 and 'droite' not in r and 'regularite' not in r and 'groupement' not in r and r['temp']==18 and P.analyse(x[:1])=={})
print('ECHEC' if ko else 'paliers : tout est bon'); sys.exit(bool(ko))
