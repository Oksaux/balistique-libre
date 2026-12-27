#!/usr/bin/env python3
"""Arme de poing : charge / volume exterieur de l'etui, sur les recettes publiees. Les seuils de calcul.saisie_absurde (0,03 et 0,7) ne doivent en bloquer aucune."""
import csv,re,sys,math; from pathlib import Path; from types import SimpleNamespace as N
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'app'),str(R/'moteur')]
import calcul as C
T={'9luger':r'9 ?mm luger','38special':r'\.?38 special','357mag':r'\.?357 (remington )?magnum','45auto':r'\.?45 (auto|acp)','40sw':r'\.?40 s','10auto':r'10 ?mm auto','44mag':r'\.?44 (remington )?magnum','44special':r'\.?44 special','357sig':r'357 sig','9br':r'380 auto','45colt':r'\.?45 (long )?colt'}
o={k:[] for k in T}
for r in csv.DictReader(open(R/'base/charges.csv')):
    for k,e in T.items():
        if re.match(e,r['calibre'],re.I) and r['charge_g']:
            c=C.POING['calibres'][k]; x=float(r['charge_g'])
            if x>10 or r['poudre']=='Powder Velocity' or float(r['col_mm'] or 0)>1.1*c['cotes']['L6']: break      # ligne mal lue ou autre calibre
            o[k].append((x/(math.pi/4*c['cotes']['P1']**2*c['L3']/1000),x,r['poudre'],r['balle_gr'],r['source'],bool(C.saisie_absurde(c,N(charge_g=x,etui_mm=None))),not C.saisie_absurde(c,N(charge_g=x*15.43,etui_mm=None)),not C.saisie_absurde(c,N(charge_g=x/15.43,etui_mm=None)))); break
b=0
for k,l in o.items():
    if not l: print(k,'aucune recette'); continue
    l.sort(); f=[z for z in l if z[5]]; b+=len(f); print(k,len(l),f'de {l[0][0]:.3f} a {l[-1][0]:.3f} ; bloquees {len(f)} ; g/gr non vues {sum(z[6] for z in l)}, gr/g non vues {sum(z[7] for z in l)}',f[:3],l[-1][1:5])
sys.exit(b>0)
