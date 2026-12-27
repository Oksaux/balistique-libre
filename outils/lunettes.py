#!/usr/bin/env python3
"""Catalogue de lunettes app/lunettes.json, tire de bal_calc (https://github.com/vetalguru/bal_calc, data/seed/published_scopes.json, GPL 3.0).
Usage : lunettes.py published_scopes.json. Valeurs comparees aux pages des fabricants le 27/12/2026."""
import json,re,sys; from pathlib import Path
RETIRE={'K1050 10-50x56'}      # n'est plus sur le site de Kahles
DOUTE={('Ares BTR Gen3 HD 4.5-27x50 FFP','mrad'),('Ares ETR Gen2 UHD 4.5-30x56 FFP','mrad')}      # la page de la version MIL annonce un clic en MOA
PAGE={f'K{k}':f'https://www.kahles.at/en-de/products/riflescopes/k{k}' for k in('318i','328i','864')}      # adresses deplacees
VRAI={'K18i-2 1-8x24i':8}      # grossissement ou le reticule est juste, lu chez le fabricant
o=[]
for s in json.load(open(sys.argv[1]))['scopes']:
    m=s['model']
    if m in RETIRE: continue
    for c in s['clicks']:
        u=c['units']
        if (m,u) in DOUTE: continue
        r=[x for x in s.get('reticles',[]) if not(u=='mrad' and re.search('MOA|APLR',x) or u=='moa' and re.search(r'MIL|Mil|APRS|MRx$|DMx$|TREMOR|Tremor',x))]
        o.append(dict(id=re.sub('[^a-z0-9]+','-',f"{s['maker']} {m} {u} {c['value']}".lower()),marque=s['maker'],nom=re.sub(' FFP$','',m),gmin=s['minMagnification'],gmax=s['maxMagnification'],plan=s['focalPlane'],gref=(VRAI.get(m) or s.get('sfpReferenceMagnification')) if s['focalPlane']=='sfp' else None,unite=u,clic=c['value'],reticules=r,src=PAGE.get(m.split()[0],s['source'])))
# Relevees directement chez le fabricant (pages et notices, 27/12/2026). ret_* : graduations lues dans la notice du reticule
V=dict(marque='Vector Optics',gmin=1,gmax=8,plan='ffp',gref=None,unite='mrad',clic=.1); U='https://www.vectoroptics.com/rifle-scopes/Constantine-1-8x24-'
o+=[dict(V,id='vector-constantine-1-8x24-ffp-scff-32',nom='Constantine 1-8x24 FFP CTR (SCFF-32)',reticules=['VOF-EHT'],ret_nom='VOF-EHT',ret_unite='mrad',ret_forme='sapin',ret_pas=.5,ret_bas=10,src=U+'FFP-Riflescope-SCFF-32.html'),
    dict(V,id='vector-constantine-1-8x24-rar-scff-60',nom='Constantine 1-8x24 FFP RAR (SCFF-60)',reticules=['VCO-1 MIL'],src=U+'RAR-Riflescope-SCFF-60.html')]      # VCO-1 : reperes irreguliers (0,7 1,6 2,7 4,25 5,6 6,8 mrad), aucune forme generique ne convient
assert len({x['id'] for x in o})==len(o)
(Path(__file__).resolve().parent.parent/'app/lunettes.json').write_text(json.dumps(dict(origine='bal_calc, https://github.com/vetalguru/bal_calc',licence='GPL-3.0',lunettes=o),ensure_ascii=False,indent=1)+'\n'); print(len({(x['marque'],x['nom']) for x in o}),'modeles,',len(o),'fiches')
