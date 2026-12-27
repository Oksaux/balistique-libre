#!/usr/bin/env python3
"""Fiches officielles C.I.P. (TDCC) des calibres du modele -> base/cip_officiel.json"""
import re,html,json,subprocess,sys,time,urllib.request as u; from pathlib import Path
R=Path(__file__).resolve().parent.parent; D=R/'sources/cip'; sys.path.insert(0,str(R/'moteur')); from donnees import cle
B='https://bobp.cip-bobp.org'
def get(x): return u.urlopen(u.Request(B+x,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
L=D/'liste.json'
if not L.exists():
    o={}
    for ty in(1,2,3):
        for p in range(1,40):
            t=get(f'/en/tdcc_public?page={p}&cartridge_type_id={ty}').decode(); n=0
            for r in re.findall(r'<tr.*?</tr>',t,re.S):
                h=[z for z in re.findall(r'href="(/uploads/tdcc/tab-[^"]+\.pdf)"',r)]
                c=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',z))).strip() for z in re.findall(r'<td.*?</td>',r,re.S)]
                if h and c and tuple(h) not in o: o[tuple(h)]=c; n+=1
            if not n: break
            time.sleep(.2)
    L.write_text(json.dumps([dict(cellules=c,pdf=list(h)) for h,c in o.items()],ensure_ascii=False,indent=0))
Z=json.loads(L.read_text()); print(len(Z),'fiches listees ; exemple',Z[0])
