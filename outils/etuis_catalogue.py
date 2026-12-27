#!/usr/bin/env python3
"""Volumes d'etuis (grains d'eau, a ras bord) -> base/etuis_catalogue.json"""
import json,re,urllib.parse as q; from pathlib import Path
R=Path(__file__).resolve().parent.parent; W=json.load(open(R/'sources/etuis/wiki.json')); O=[]
def a(cal,fab,gr,src,L=None): O.append(dict(id=f'{cal}|{fab}|{src}',cal=cal,fab=fab,gr=round(gr,1),src=src,L=L))
for k,o in W.items():
    g=o['gr']
    if not g and o['brut']:
        m=re.match(r'\s*(\d+\.?\d*)(?:\s*[–-]\s*(\d+\.?\d*))?\s*$',o['brut'][0])
        if m: g=float(m[1]) if not m[2] else (float(m[1])+float(m[2]))/2; g=g/.06479891 if g<12 else g   # nombre nu : cm3 si < 12, sinon grains
    if g: a(k,'Étui générique',g,'Wikipédia')
for f in sorted((R/'sources/grt-communaute/calibers').glob('*.caliber')):
    d=dict(re.findall(r'name="([^"]+)" value="([^"]*)"',f.read_text(errors='replace'))); n=q.unquote(d['cipname'])
    for p,k in(('.308 Win. ','308win'),('.300 PRC','300prc'),('.300 WSM ','300wsm')):
        if n.startswith(p): a(k,n[len(p):].replace('#','n° ').replace('S and B','S&B').replace(' Brand','').replace('Corrected','Étui générique').strip(),float(d['V']),'Communauté GRT (CC0)',float(d['L3']))
for k,f,g in(('300blk','Nosler',24.4),('300blk','SSA',23.6),('300blk','Federal',24.1),('300blk','Fiocchi',23.4),('65creedmoor','Hornady',53.4),('22250rem','Winchester',44.6),('444marlin','Remington',69.5),('4570govt','Federal',75.5),('270wsm','Winchester',78.9),('300wsm','Winchester (forum)',79.0),('308win','IMI Match',54.1),('308win','Lake City 1991',54.5)): a(k,f,g,'Forum de tireurs, non vérifié')
(R/'base/etuis_catalogue.json').write_text(json.dumps(O,ensure_ascii=False,indent=0)); print(len(O),'etuis,',len({o['cal'] for o in O}),'calibres')
