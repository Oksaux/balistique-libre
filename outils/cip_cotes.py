#!/usr/bin/env python3
"""Cotes maximales de cartouche (fiches C.I.P.) pour le schema -> base/cip_cotes.json"""
import re,json; from pathlib import Path
R=Path(__file__).resolve().parent.parent; C=json.load(open(R/'app/modele.json'))['calibres']; O={}; mauvais=[]
N=dict(L1='L1',L2='L2',L3='L3',L6='L6',R='R',R1='R1',E='E',E1='E1',e='e min',f='f',P1='P1',P2='P2',H1='H1',H2='H2',G1='G1')
for k in C:
    t=(R/'sources/cip'/(k+'.txt')).read_text(); o={}
    for n,m in N.items():
        # premiere occurrence = colonne cartouche ; la valeur doit suivre le signe = sans autre cote entre les deux
        x=re.search(r'(?<![A-Za-z0-9+])'+m+r'(?: ?\d\))* ?\*? *= *(\d+[.,]\d+)?',t); o[n]=float(x[1].replace(',','.')) if x and x[1] else None
    pb=[]
    if not all(o[n] for n in('L3','L6','R1','P1','H2','G1')): pb.append('manque')
    elif not(o['P1']>=o['H2']>=o['G1']-.05 and o['L3']<o['L6'] and abs(o['L3']-C[k]['L3'])<.3 and o['L6']==C[k]['cip']['col_max']): pb.append('ordre')
    if o['L1'] and o['L2'] and not(o['L1']<o['L2']<o['L3'] and o['P2'] and o['H1'] and o['P1']>=o['P2']>o['H1']>=o['H2']): pb.append('epaulement')
    if bool(o['L1'])!=bool(o['L2']): pb.append('L1/L2')
    O[k]=o
    if pb: mauvais.append((k,pb,o))
(R/'base/cip_cotes.json').write_text(json.dumps(O,indent=0)); print(len(O),'calibres, a verifier :',len(mauvais)); [print(*m) for m in mauvais]
for k in('300blk','308win','4570govt','300winmag','22hornet','93x74r'): print(k,O[k])
print('sans col de reference :',[k for k,c in C.items() if not c['col']])
