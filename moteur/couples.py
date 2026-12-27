#!/usr/bin/env python3
"""Couples calibre + poudre qui ont au moins une table publiee, avec les masses de balle couvertes. Aucune charge n'est gardee.
L'outil de developpement ne propose que ceux-la : le tireur peut toujours verifier dans la table du fabricant."""
import collections,json; from pathlib import Path
from valider_tables import lit
G=collections.defaultdict(lambda:collections.defaultdict(set))
for x in lit(): G[x['calibre']][x['poudre']].add(x['balle_gr'])
o={c:{p:[min(s),max(s)] for p,s in sorted(d.items())} for c,d in sorted(G.items())}
(Path(__file__).resolve().parent.parent/'app/couples.json').write_text(json.dumps(o,ensure_ascii=False)); print(len(o),'calibres',sum(map(len,o.values())),'couples')
