#!/usr/bin/env python3
"""Calibres ou les marges generales ne suffisent pas avec le second reglage : on les elargit (jamais l'inverse). -> moteur/marges2.json, repris par app/construire_modele.py.
Pression : la valeur haute doit couvrir 95 % des pressions publiees du calibre. Vitesse : la marge doit couvrir 90 % des vitesses. Au moins 20 mesures, arrondi au centieme superieur, plafond 0,50 et 0,15."""
import json,math,collections; import numpy as np
from valider_tables import *
M2=C.M2; M2['ep'],M2['ev']={},{}      # hors du bloc principal : chaque processus doit partir des marges generales
if __name__=='__main__':
    G=collections.defaultdict(list)
    X=list(lit())
    with ProcessPoolExecutor(6) as P: [G[x["calibre"]].append(x) for l in P.map(lot,[X[i:i+400] for i in range(0,len(X),400)]) for x in l if "v" in x]
    E=dict(ep={},ev={}); haut=lambda x:math.ceil(100*x-1e-9)/100
    for c,l in sorted(G.items()):
        if c in M2['exclus']: continue
        p=np.array([(1/(1+x['q']),x['ep']) for x in l if x.get('q') is not None and np.isfinite(x['q'])]); v=np.array([(abs(1/(1+x['e'])-1),x['ev']) for x in l])
        if len(p)>=20 and np.mean(p[:,0]>1+p[:,1])>.05: E['ep'][c]=min(.5,haut(np.quantile(p[:,0],.95)-1))
        if len(v)>=20 and np.mean(v[:,0]>v[:,1])>.10: E['ev'][c]=min(.15,haut(np.quantile(v[:,0],.9)))
    json.dump(E,open(Path(__file__).parent/'marges2.json','w'),indent=1); print(E)
