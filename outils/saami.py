#!/usr/bin/env python3
"""Pression maximale moyenne (MAP, capteur piezo) des normes SAAMI Z299.3-2022 et Z299.4-2025 -> app/saami.json (psi). Lue dans le tableau des capteurs, comparee a celui des vitesses et pressions quand la ligne y est lisible.
Entree privee : sources/saami/z2993.txt et z2994.txt (pdftotext -layout). Le document n'est jamais redistribue."""
import json,re,sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent; D=R/'sources/saami'
NOMS={'22hornet':'22 Hornet','22250rem':'22-250 Remington','222rem':'222 Remington','223rem':'223 Remington','243win':'243 Winchester','260rem':'260 Remington','65creedmoor':'6.5 Creedmoor','65prc':'6.5 Precision Rifle Cartridge','65x55se':'6.5 x 55 Swedish','270wsm':'270 Winchester Short Magnum','270win':'270 Winchester','708rem':'7mm-08 Remington','7remmag':'7mm Remington Magnum','7x57':'7mm Mauser',
 '7x64':'7 x 64 Brenneke','3006spring':'30-06 Springfield','3030win':'30-30 Winchester','300blk':'300 AAC BLACKOUT','300prc':'300 Precision Rifle Cartridge','300wsm':'300 Winchester Short Magnum','300winmag':'300 Winchester Magnum','308win':'308 Winchester','762x39':'7.62 x 39','303british':'303 British','8x57is':'8mm Mauser','338lapmag':'338 Lapua Magnum','338normamag':'338 Norma Magnum','338winmag':'338 Winchester Magnum','93x62':'9.3 x 62','375hhmag':'375 Holland & Holland Magnum','444marlin':'444 Marlin','4570govt':'45-70 Government'}
POING={'635br':'25 Automatic','765br':'32 Automatic','765para':'30 Luger','32swlong':'32 Smith & Wesson Long','9br':'380 Automatic','9mak':'9x18 Makarov','9luger':'9mm Luger','38super':'38 Super Automatic +P','357sig':'357 Sig','38special':'38 Special','357mag':'357 Magnum','40sw':'40 Smith & Wesson','10auto':'10mm Automatic','44special':'44 Smith & Wesson Special','44mag':'44 Remington Magnum','45auto':'45 Automatic','45colt':'45 Colt','50ae':'50 Action Express'}
def lit(f,noms):
    L=(D/f).read_text().split('\n'); o={}
    for k,n in noms.items():
        e=r'^\s*'+re.escape(n).replace(r'\ ',' +')+r'\.?(?:\(\d\))?(?: ?\([^)]*\))?(?: 1)?'; a=set(); b=set()
        for l in L:
            if m:=re.match(e+r'[ .]+(\d{3})(?:\(T\))?[ .]+\d[,.]000[ .]+\d+,000 – ',l): a.add(int(m[1]))      # tableau de reglage des capteurs
            elif (m:=re.match(e+r' .*?(\d{3}) +(\d{3}) +(\d{3})\s*$',l)) and 1.02<=int(m[2])/int(m[1])<=1.04 and 1.05<=int(m[3])/int(m[1])<=1.09: b.add(int(m[1]))      # tableau des vitesses et pressions
        if len(a)!=1: print('A REVOIR',k,n,a,b); continue
        o[k]=a.pop()*100; print(f"{k:12} {n:32} {o[k]:6} psi {o[k]*.0689476:5.0f} bar ",'deux tableaux' if b=={o[k]//100} else f'second tableau : {b or "ligne non lue"}')
    return o
if __name__=='__main__': o=lit('z2994.txt',NOMS)|lit('z2993.txt',POING); (R/'app/saami.json').write_text(json.dumps(o,indent=1)); print(len(o),'calibres')
