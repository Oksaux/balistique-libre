#!/usr/bin/env python3
"""Deux fichiers prives pour l'outil de developpement, sans aucune charge :
couples.json : couples calibre + poudre qui ont au moins une table publiee, avec les masses de balle couvertes (le tireur peut toujours verifier) ;
subsonique.json : la ou des recettes lentes sont publiees et ou le calcul s'y tient, [correction de vitesse, marge, masse min, masse max]."""
import collections,json,math; from pathlib import Path; import numpy as np
from valider_tables import lit,C
A=Path(__file__).resolve().parent.parent/'app'; X=list(lit())
G=collections.defaultdict(lambda:collections.defaultdict(set))
for x in X: G[x['calibre']][x['poudre']].add(x['balle_gr'])
o={c:{p:[min(s),max(s)] for p,s in sorted(d.items())} for c,d in sorted(G.items())}
o.update({c:x['poudres'] for c,x in json.loads((A.parent/'base/calibres_plus.json').read_text()).items()})
o['300blk']['Lovex D063']=[125.,220.]      # tables Lovex 2019 et Shooters World
(A/'couples.json').write_text(json.dumps(o,ensure_ascii=False)); print(len(o),'calibres',sum(map(len,o.values())),'couples')
L=[x for x in X if x['vt']<=380 and x['calibre']!='300blk']; D=collections.defaultdict(list)      # .300 BLK : modele deja cale sur le subsonique
for x,z in zip(L,C.attendus(L)):
    if z: D[x['calibre'],x['poudre']].append((math.log(x['vt']/z[0]),x['balle_gr'],x['vt']))
s=collections.defaultdict(dict)
for (c,p),l in sorted(D.items()):
    e=np.array([a for a,*_ in l]); n=len(e); k=math.exp(e.mean()); loo=[abs(e[i]-np.delete(e,i).mean()) for i in range(n)] if n>1 else []
    ev=max(.15,1.645*math.sqrt(np.mean(np.square(loo)))) if n>=3 else .20; g=[b for _,b,_ in l]; ok=abs(k-1)<=.15 and ev<=.215 and min(v for *_,v in l)<=350
    print(f"{c:12} {p[:22]:22} {n:2} recettes, correction {100*(k-1):+.0f} %, marge {100*ev:.0f} %, {min(g):.0f} a {max(g):.0f} gr : {'garde' if ok else 'ECARTE'}")
    if ok: s[c][p]=[round(k,4),round(ev,3),min(g),max(g)]
(A/'subsonique.json').write_text(json.dumps(s,ensure_ascii=False))
