#!/usr/bin/env python3
"""Telecharge les fiches publiques de balles. usage : balles_collecte.py sierra|nosler|hornady   (reprend la ou il s'est arrete)"""
import re,sys,time,urllib.request as u,urllib.error; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent.parent/'sources/balles'; s=sys.argv[1]
if s=='sierra': L=[x for x in re.findall(r'<loc>([^<]+)',(D/'sprod.xml').read_text()) if re.search(r'-gr-|-grain-',x) and not re.search(r'ammo|9mm|45-cal-\d+-gr-.*(jhp|v-crown)|10mm|sample|brass',x)]; n,dl=1,10
elif s=='nosler': L=(D/'nliste.txt').read_text().split(); n,dl=2,.5
else: L=[x.strip() for x in re.findall(r'<loc>([^<]*/bullets/rifle/[^<]*)',(D/'hmap.xml').read_text())]; n,dl=2,.5
print(s,len(L),'pages',flush=True)
def f(x):
    p=D/s/(x.rstrip('/').split('/')[-1].replace('.html','')+'.html')
    if p.exists(): return 0
    try: p.write_bytes(u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()); r=0
    except Exception as e: print('echec',x,e,flush=True); r=1
    time.sleep(dl); return r
with ThreadPoolExecutor(n) as e: print(s,'termine, echecs :',sum(e.map(f,dict.fromkeys(L))))
