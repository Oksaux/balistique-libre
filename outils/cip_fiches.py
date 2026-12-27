#!/usr/bin/env python3
"""Telecharge et lit les fiches C.I.P. des calibres du modele"""
import re,json,subprocess,sys,urllib.request as u; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent.parent; D=R/'sources/cip'; sys.path.insert(0,str(R/'moteur')); from donnees import cle
Z=json.loads((D/'liste.json').read_text()); C=json.load(open(R/'app/modele.json'))['calibres']
idx={}
for z in Z: idx.setdefault(cle(z['cellules'][0].replace(',','.')),z)
ALIAS={'6normabr':'6 mm BR Norma','270wsm':'270 Win. Short Mag.','300prc':'300 Precision Rifle Cartridge','300wsm':'300 Win. Short Mag.','75x55swiss':'7,5 x 55 Suisse'}
for k,n in ALIAS.items(): idx[k]=next(z for z in Z if z['cellules'][0]==n)
assert all(k in idx for k in C)
def f(k):
    z=idx[k]; h=next((x for x in z['pdf'] if re.search(r'-en|eng',x)),z['pdf'][0]); p=D/(k+'.pdf')
    if not p.exists():
        b=u.urlopen(u.Request('https://bobp.cip-bobp.org'+h,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
        assert b[:4]==b'%PDF',h; p.write_bytes(b)
    return k,h,subprocess.run(['pdftotext','-layout',str(p),'-'],capture_output=True,text=True).stdout
with ThreadPoolExecutor(3) as e: T=list(e.map(f,[k for k in C if k in idx]))
for k,h,t in T: (D/(k+'.txt')).write_text(t)
print(len(T),'fiches ; sans texte :',[k for k,h,t in T if len(t)<300])

def un(t,m):
    r=re.findall(r'(?<![A-Za-z0-9+])'+m+r'(?: ?\d\))*\*? *= *(\d+(?:[.,]\d+)?)(?!\d*[°\'])',t); return [float(x.replace(',','.')) for x in r]
O={}
for k,h,t in T:
    v={n:un(t,m) for n,m in dict(L6='L6',L3='L3',F='F',Z='Z',N='N',u='u',Pmax='Pmax').items()}
    O[k]=dict(nom_cip=idx[k]['cellules'][0],fiche='https://bobp.cip-bobp.org'+h,revision=idx[k]['cellules'][2] or idx[k]['cellules'][1],L6=v['L6'][:1],F=v['F'][-1:],Z=v['Z'][-1:],N=v['N'][:1],u=v['u'][:1],Pmax=v['Pmax'][:1])
    for x in('L6','F','Z','N','u','Pmax'): O[k][x]=O[k][x][0] if O[k][x] else None
(R/'base/cip_officiel.json').write_text(json.dumps(O,ensure_ascii=False,indent=1))
for k,o in O.items(): print(k,'|',o['nom_cip'],o['L6'],o['F'],o['Z'],o['N'],o['u'],o['Pmax'],'| d',C[k]['d'],'pmax avant',C[k]['pmax'],'' if C[k]['pmax'] in(None,o['Pmax']) else '<<< ECART')
