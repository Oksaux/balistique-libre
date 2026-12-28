#!/usr/bin/env python3
""".300 BLK : le modele face a de vrais tirs publies, un par un (base/tirs_publics_300blk.json, prive), quatre carabines d'un meme tireur, aucun utilise pour le calage.
Usage : .venv/bin/python moteur/valider_tireurs_300blk.py"""
import os,sys,tempfile,json,collections; from pathlib import Path
R=Path(__file__).resolve().parent.parent; os.environ.update(SANS_COMPTE='1',ARMES_DB=tempfile.mkdtemp()+'/x.db'); os.environ.pop('FABRICANTS_DB',None); sys.path[:0]=[str(R/'app'),str(R/'moteur')]
import numpy as np, serveur as S, carnet
L=json.load(open(R/'base/tirs_publics_300blk.json')); G=collections.defaultdict(list); A=[]
for x in L:
    r=S.Recette(calibre=x['calibre'],poudre=x['poudre'],balle_gr=x['gr'],charge_g=x['charge_gr']*.06479891,canon_mm=406.4,col_mm=x['col_in']*25.4); z=S.noyau(r); V=np.array(x['fps'])*.3048
    t=15 if x['temp_f'] is None else (x['temp_f']-32)/1.8; m=carnet.bouche(V.mean(),6.4,*S.bc_de(dict(balle_gr=x['gr']),S.M['calibres'][x['calibre']]),t,0); e=100*(m/z['v']-1); sub=x['gr']>=200
    A.append((x,m,z,e)); ok=abs(e)/100<=z['ev']
    for k in(('type','subsonique 208-225 gr' if sub else 'supersonique 110-150 gr'),('sub, poudre' if sub else 'super, poudre',x['poudre']),('sub, arme' if sub else 'super, arme',x['arme'])): G[k].append((e,ok))
for x,m,z,e in sorted(A,key=lambda a:(a[0]['gr'],a[0]['poudre'])): print(f"{x['gr']} gr {x['poudre'][:9]:9} {x['charge_gr']:5} gr L{x['col_in']:.3f} {x['arme'][:12]:12} mesure {m:4.0f} calcul {z['v']:4.0f} m/s {e:+6.1f} % marge {100*z['ev']:.0f} % {'' if abs(e)/100<=z['ev'] else 'HORS'}")
for k,v in sorted(G.items()): a=np.array([x[0] for x in v]); print(f"{k[0]:14} {k[1][:44]:44} {len(a):2} ecart moyen {a.mean():+5.1f} typique {np.median(abs(a)):4.1f} [{a.min():+.1f} ; {a.max():+.1f}] dedans {sum(x[1] for x in v)}/{len(v)}")
