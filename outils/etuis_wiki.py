#!/usr/bin/env python3
"""Volume des etuis (eau, a ras bord) publies sur Wikipedia (CC BY-SA) -> sources/etuis/wiki.json"""
import json,re,urllib.request as u,urllib.parse as q; from pathlib import Path
R=Path(__file__).resolve().parent.parent
T={'22hornet':'.22 Hornet','22250rem':'.22-250 Remington','222rem':'.222 Remington','223rem':'.223 Remington','56x50rmag':'5.6×50mm Magnum','243win':'.243 Winchester','6normabr':'6mm Norma BR','6xc':'6mm XC','260rem':'.260 Remington','65creedmoor':'6.5mm Creedmoor','65prc':'6.5mm Precision Rifle Cartridge','65x47lap':'6.5×47mm Lapua','65x55se':'6.5×55mm Swedish','270wsm':'.270 Winchester Short Magnum','270win':'.270 Winchester','708rem':'7mm-08 Remington','7remmag':'7mm Remington Magnum','7x57':'7×57mm Mauser','7x64':'7×64mm','30rblaser':'.30R Blaser','3006spring':'.30-06 Springfield','3030win':'.30-30 Winchester','300blk':'.300 AAC Blackout','300prc':'.300 Precision Rifle Cartridge','300wsm':'.300 Winchester Short Magnum','300winmag':'.300 Winchester Magnum','308win':'.308 Winchester','75x55swiss':'7.5×55mm Swiss','762x39':'7.62×39mm','762x54r':'7.62×54mmR','303british':'.303 British','8x57irs':'7.92×57mm Mauser','8x57is':'7.92×57mm Mauser','8x68s':'8×68mm S','338lapmag':'.338 Lapua Magnum','338normamag':'.338 Norma Magnum','338winmag':'.338 Winchester Magnum','93x62':'9.3×62mm','93x64brenneke':'9.3×64mm Brenneke','93x74r':'9.3×74mmR','375hhmag':'.375 H&H Magnum','103x60r':'10.3×60mmR','444marlin':'.444 Marlin','4570govt':'.45-70'}
O={}; ks=list(T)
for i in range(0,44,20):
    ts=sorted({T[k] for k in ks[i:i+20]})
    d=json.load(u.urlopen(u.Request('https://en.wikipedia.org/w/api.php?'+q.urlencode(dict(action='query',prop='revisions',rvprop='content',rvslots='main',redirects=1,format='json',formatversion=2,titles='|'.join(ts))),headers={'User-Agent':'case-volume-reader/1.0'}),timeout=30))['query']
    m={x['from']:x['to'] for x in d.get('normalized',[])+d.get('redirects',[])}
    P={p['title']:p for p in d['pages']}
    for k in ks[i:i+20]:
        t=T[k]
        while t in m: t=m[t]
        p=P.get(t); w=p['revisions'][0]['slots']['main']['content'] if p and 'revisions' in p else ''
        l=[re.sub(r'<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>','',x) for x in re.findall(r'(?m)^\s*\|\s*case_capacity\s*=\s*(.*)$',w)]; O[k]=dict(titre=t,brut=l)
        gr=None
        for x in l:
            a=re.search(r'\{\{(?:convert|cvt)\|([\d.]+)\|(gr|grH2O|cc|cm3|ml|g)\b',x) or re.search(r'([\d.]+)\s*(?:&nbsp;)?(gr|cm3|cm³|cc|ml)',x)
            if a: v=float(a.group(1)); gr=v if a.group(2).startswith('gr') else v/.06479891; break
        O[k]['gr']=gr and round(gr,1)
(R/'sources/etuis/wiki.json').write_text(json.dumps(O,ensure_ascii=False,indent=1))
M=json.load(open(R/'app/modele.json'))['calibres']
for k,o in O.items():
    c=M[k]; g=(c['gmin']+c['gmax'])/2; print(k,o['gr'],'| V0 %.1f'%((c['a']*g*6.479891e-5+c['b'])*1e6/.06479891),'' if o['gr'] else (o['titre'],o['brut']))
