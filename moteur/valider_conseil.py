#!/usr/bin/env python3
"""La charge indicative (calcul.conseil) face aux maximums publies par les fabricants. Echoue si elle les depasse trop souvent.
Les poudres sont calees en partie sur ces tables : le resultat est donc un peu optimiste."""
import collections,sys; import numpy as np
from valider_tables import lit,C
G=collections.defaultdict(list); X=list(lit())
for x in X: G[x['source'],x['calibre'],x['poudre'],round(x['balle_gr'],1),x['canon_mm'],x['col_mm'],str(x['balle'])].append(x)
R=[(max((x for x in l if x['niveau']=='max'),key=lambda x:x['charge_g']),min(x['charge_g'] for x in l)) for l in G.values() if any(x['niveau']=='max' for x in l)]
i=np.random.default_rng(7).permutation(len(R))[:int(sys.argv[1]) if len(sys.argv)>1 else 3000]; R=[R[k] for k in i]; o=[]
for a in range(0,len(R),500): o+=C.conseil(dict(l=[m for m,_ in R[a:a+500]]))
r=np.array([z[0]/m['charge_g'] if z else np.nan for z,(m,_) in zip(o,R)]); d=np.array([z[0]/dep if z and dep<m['charge_g'] else np.nan for z,(m,dep) in zip(o,R)]); normale=np.array([m['vt']>=550 for m,_ in R])&~np.isnan(r)
for n,w in(('charges normales',normale),('charges reduites ou lentes',~normale&~np.isnan(r))):
    y=r[w]; print(f'{n} : {len(y)} recettes ; mediane {100*np.median(y):.0f} % du maximum publie, {100*np.nanmedian(d[w]):.0f} % de la charge de depart ; au-dessus du maximum : {(y>1).sum()} ({100*np.mean(y>1):.2f} %), au pire {100*y.max()-100:+.0f} %')
L=[x for x in X if x['calibre']=='300blk' and x['balle_gr']>=185 and x['niveau']=='max' and x['vt']<350]; b=[z[0]/m['charge_g'] for z,m in zip(C.conseil(dict(l=L,vmax=330.)),L) if z]
print(f'subsonique .300 BLK : {len(b)} recettes, au plus {100*max(b):.0f} % du maximum publie')
import conseil      # autres calibres subsoniques : ni au-dessus du maximum publie, ni trop lent (vitesse reelle deduite de la recette, exposant 0,8)
L=[x for x in X if x['vt']<=380 and x['poudre'] in conseil.SUB.get(x['calibre'],{})]; Z=C.conseil(dict(l=[dict(x,sub=conseil.vise(conseil.SUB[x['calibre']][x['poudre']])) for x in L],vmax=330.)); K=collections.defaultdict(list)
for x,z in zip(L,Z):
    if z and z[1]*(1-z[3])>=243: K[x['calibre']].append((z[0]/x['charge_g'] if x['niveau']=='max' else 0,x['vt']*(z[0]/x['charge_g'])**.8))
for c,l in K.items(): print(f'subsonique {c} : {len(l)} recettes, au plus {100*max(a for a,_ in l):.0f} % du maximum publie, vitesse reelle probable de {min(v for _,v in l):.0f} a {max(v for _,v in l):.0f} m/s')
lent=min(v for l in K.values() for _,v in l); haut=max(a for l in K.values() for a,_ in l)
sys.exit(bool(max(b)>1 or haut>1 or lent<230 or np.mean(r[normale]>1)>.003 or r[normale].max()>1.06))
