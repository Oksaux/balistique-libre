#!/usr/bin/env python3
"""Controle de la charge pendant la saisie d'une cartouche (calcul.saisie_absurde et SURPRESSION).
Echoue si une recette publiee est bloquee, ou si une erreur d'unite passe trop souvent."""
import collections,sys; from multiprocessing import Pool; from types import SimpleNamespace as N
import numpy as np; from valider_tables import lit,C
def verdict(L):
    o=[None]*len(L); K=[]; F=[]; T=[]
    for i,d in enumerate(L):
        r=N(**C.epure(d)); c=C.M['calibres'][r.calibre]
        try:
            if C.saisie_absurde(c,r): o[i]='bloquee'; continue
        except C.Refus: o[i]='geometrie'; continue
        try: K.append((i,r,C.prepare(r)))
        except C.Refus as e:
            if not c['pmax'] or 'ne tient pas' not in e.detail: o[i]='non calculee'; continue
            o[i]='comprimee'; T.append((i,r,C.prepare(r,False)))
    if K:
        s=C.lance([n['x'] for *_,n in K])
        for h,(i,r,n) in enumerate(K):
            if not s['sorti'][h]: o[i]='bloquee'; F.append((r.calibre,r.poudre,r.balle_gr,r.charge_g,'coincee')); continue
            v,P=float(s['v'][h]),float(s['pmax'][h])/1e5; ev,ep,*_=C.marges(r,n['c'],n['p'],n['k'],v,n.get('v2',0.)); pm=n['c']['pmax']
            if pm and P*(1-ep)>C.SURPRESSION*pm: F.append((r.calibre,r.poudre,r.balle_gr,round(r.charge_g,2),round(P*(1-ep)/pm,2)))
            o[i]='bloquee' if pm and P*(1-ep)>C.SURPRESSION*pm else 'danger signale' if pm and P*(1+ep)>pm or v*(1-ev)<250 else 'passe'
    T=[t for t in T if t[1].calibre!='22hornet']
    if T:      # meme regle que calcul.double_charge, par lots
        s=C.lance([n['x'] for *_,n in T])
        for h,(i,r,n) in enumerate(T):
            P=float(s['pmax'][h])/1e5; q=P/n['c']['pmax']
            if not np.isfinite(P) or q>2.3: o[i]='bloquee'; F.append((r.calibre,r.poudre,r.balle_gr,round(r.charge_g,2),round(q,2),'comprimee'))
    return o,F
if __name__=='__main__':
    X=list(lit()); X=[X[k] for k in np.random.default_rng(3).permutation(len(X))[:int(sys.argv[1]) if len(sys.argv)>1 else 6000]]; faux=0
    with Pool(6) as p:
        for k,f,mini in(('recettes publiees',1,None),('grammes au lieu de grains',15.43236,1),('grains au lieu de grammes',1/15.43236,.99),('virgule, x10',10,1),('virgule, /10',.1,.95),('double charge',2,.9)):
            L=[dict(x,charge_g=x['charge_g']*f) for x in X]; Z=p.map(verdict,[L[a:a+250] for a in range(0,len(L),250)]); r=[y for l,_ in Z for y in l]; F=[y for _,l in Z for y in l] if mini is None else []; c=collections.Counter(r); n=len(r)-c['geometrie']; b=c['bloquee']/n
            print(f'{k} : {n} cas, bloques {100*b:.2f} %, {dict(c)}',*F[:20],sep='\n   '); faux+=(b>0) if mini is None else b<mini
    sys.exit(bool(faux))
