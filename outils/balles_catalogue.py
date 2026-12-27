#!/usr/bin/env python3
"""Fiches publiques de balles -> base/balles_catalogue.json (caracteristiques seulement, aucune charge)"""
import re,html,json,sqlite3,collections,sys; from pathlib import Path
R=Path(__file__).resolve().parent.parent; D=R/'sources/balles'; O=[]; rej=[]
def tx(r): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style).*?</\1>','',r,flags=re.S))))
def n(x):
    try: return float(x)
    except (TypeError,ValueError): return None
def g(p,t): m=re.search(p,t); return m and m.group(1).strip()
def met(fab,ref,nom,gr,d,l,b1,b7,pas,src,brut='',cul=None,cul_d=None,portee=None):
    pb=None
    if not(gr and d and 4<d<13.5 and 10<gr<800): pb='masse ou diametre'
    elif l and not 1.2<l/d<7: pb='longueur'
    elif l:
        # masse volumique apparente d'un cylindre de meme encombrement : detecte les fautes de frappe
        q=gr*.06479891/(3.14159/4*d*d*l/1000)
        if not 4.5<q<10.8: pb='densite %.1f'%q
    if not pb and any(b and not .05<b<1.3 for b in(b1,b7)): pb='BC'
    if pb: rej.append((fab,ref,nom,gr,d,l,pb)); return
    O.append(dict(fab=fab,ref=ref,nom=nom,gr=gr,d=round(d,3),l=l and round(l,2),g1=b1,g7=b7,pas=pas,src=src,brut=brut or '',_cul=cul or None,_cul_d=cul_d,_portee=portee or None))
for p in sorted((D/'sierra').glob('*.html')):
    r=p.read_text(errors='replace').replace('\\',''); t=tx(p.read_text(errors='replace')); at=lambda k:g(r'"name":"'+re.escape(k)+r'","value":"([^"]*)"',r)
    ref=g(r'SKU: ([0-9A-Z]+)',t); nom=g(r'<h1[^>]*>([^<]+)',r); m=re.search(r'twist rate of 1\s*[×xX:]\s*([\d.]+)',t)
    met('Sierra',ref,html.unescape(nom or ''),n(at('Bullet Weight') or g(r'"Bullet Weight \(Grains\)":"([\d.]+)',r)),(n(at('Bullet Diameter')) or 0)*25.4,None,n(at('G1 BC')),n(at('G7 BC')),m and round(float(m.group(1).rstrip('.'))*25.4,1),'https://sierrabullets.com/'+p.stem+'/',(at('Bullet Type') or '')+' '+(at('Bullet Material') or ''))
vu=set()
for p in sorted((D/'nosler').glob('*.html'),key=lambda p:('blem' in p.stem,p.stem)):
    t=tx(p.read_text(errors='replace')); i=t.find('More Information Product Name'); s=t[i:i+1400] if i>=0 else ''
    if not s: continue
    nom=re.sub(r'(?i)\s*\(\d+ ?ct\)|\s*-?\s*blem\w*|\s*\d+ct\b|\(\s*\)','',g(r'Product Name (.*?) (?:Country|Box Qty|BC G1|Overall)',s) or '').strip(); gr=n(g(r'Bullet Weight ([\d.]+)',s)); d=(n(g(r' Diameter (\.?\d*\.?\d+)',s)) or 0)*25.4; l=n(g(r'Overall Length \(OAL\) \(in\.\) (\.?\d*\.?\d+)',s))
    if not d: # diametre absent de la fiche : fixe par la designation du calibre
        w=re.match(r'(\S+)',nom); d=25.4*{'204':.204,'22':.224,'6mm':.243,'25':.257,'6.5mm':.264,'270':.277,'7mm':.284,'30':.308,'338':.338}.get(w.group(1).lower() if w else '',0)
    k=(nom.lower(),gr,round(d,2))
    if k in vu: continue
    vu.add(k); met('Nosler',g(r'Manufacturer SKU (\w+)',s),nom,gr,d,l and l*25.4,n(g(r'BC G1 (\.?\d*\.?\d+)',s)),n(g(r'BC G7 (\.?\d*\.?\d+)',s)),None,'https://www.nosler.com/'+p.name,'BASE '+(g(r'Bullet Base (Boat Tail|Flat)',s) or '')+' '+(g(r'Bullet Profile (.*?) Bullet Type',s) or ''))
for p in sorted((D/'hornady').glob('*.html')):
    t=tx(p.read_text(errors='replace')); nom=g(r'» Rifle » (.*?) Item #',t); ref=g(r'Item #(\w+)',t); m=re.search(r'(\.\d{3})\b.*?([\d.]+) ?gr',nom or '')
    if m:
        w=(nom or '').split(); h=len(w)//2; nom=' '.join(w[:h]) if w[:h]==w[h:] else nom
        met('Hornady',ref,nom,n(m.group(2)),float(m.group(1))*25.4,None,None,None,None,'https://www.hornady.com/bullets/rifle/'+p.stem)
c=sqlite3.connect(f'file:{R}/base/balistique.db?mode=ro',uri=True)
for ref,nom,gr,d,l,b1,b7,cu,po in c.execute("select ref,nom,masse_gr,diam_mm,long_mm,bc_g1,bc_g7,culot_mm,portee_mm from balles where source like 'berger%'"): met('Berger',ref,nom,gr,d,l,b1,b7,None,'Catalogue Berger 2024',cul=cu,portee=po)
for fab,nom,gr,d,l,b1,b7,s in c.execute("select fab,nom,masse_gr,diam_mm,long_mm,bc_g1,bc_g7,source from balles where source like 'grt-%'"):
    v=dict(re.findall(r'name="([^"]+)" value="([^"]*)"',(R/'sources'/s).read_text(errors='replace'))); h,A,Z=(n(v.get(x)) or 0 for x in('gtailh','gtailDiaA','gtailDiaB'))
    ok=h>1 and A and .5<Z/A<.98
    met(fab.replace('[communaute] ','')+' (communauté)',None,re.sub(r' Copy\d*$','',nom),gr,d,l,b1 or None,b7 or None,None,'Fichier communautaire CC0, non vérifié',cul=h if ok else None,cul_d=Z if ok else None)
def formes(b):
    n=b['nom'].upper().replace('®','').replace('™',''); f=b['fab']; x=b.pop('brut',''); t=(n+' '+x).upper(); w=set(re.findall(r'[A-Z]+',t)); q=dict(nez='',pointe='',culot='',cul=None,cul_d=None,portee=None,struct='')
    if 'BOAT TAIL' in t or w&{'BT','HPBT','BTHP','SBT','BTSP','FMJBT','SPBT'} or 'FMJ BT' in t: q['culot']='fuyant'
    elif 'BASE FLAT' in t or w&{'FB','HPFB','SPFB'}: q['culot']='plat'
    if 'ROUND NOSE' in t or 'RN' in w: q['nez']='ronde'
    elif 'FLAT NOSE' in t or w&{'FN','FP'}: q['nez']='plate'
    elif 'HYBRID' in w: q['nez']='hybride'
    elif 'VLD' in w: q['nez']='secante'
    elif 'SEMI' in w: q['nez']='semi'
    elif 'SPITZER' in w: q['nez']='pointue'
    if w&{'TIPPED','TMK','TGK','ELD','SST','ACCUBOND','NTX'} or 'V-MAX' in t or 'BALLISTIC TIP' in t or 'EXPANSION TIP' in t: q['pointe']='polymere'
    elif w&{'HP','HPBT','BTHP','HPFB'} or 'HOLLOW POINT' in t: q['pointe']='creuse'
    elif w&{'FMJ','FMJBT'}: q['pointe']='blindee'
    elif w&{'SP','SBT','BTSP','SPFB','SPT','SPBT','PARTITION','JSP'}: q['pointe']='plomb'
    if w&{'NTX','GMX','CX','MONOFLEX'} or 'EXPANSION TIP' in t or 'LEHIGH' in f.upper() or f.startswith(('Hammer','Cutting','Badlands','Barnes')): q['struct']='mono'
    elif 'JACKETED LEAD' in t or f=='Berger': q['struct']='chemisee'
    for k in('cul','cul_d','portee'): q[k]=b.pop('_'+k,None)
    if q['cul']: q['culot']='fuyant'
    elif f=='Berger': q['culot']='plat'
    b.update(q)
for b in O: formes(b)
O.sort(key=lambda b:('communauté' in b['fab'],b['fab'],b['d'],b['gr'],b['nom'])); (R/'base/balles_catalogue.json').write_text(json.dumps(O,ensure_ascii=False,indent=0))
print(collections.Counter(b['fab'] for b in O).most_common()); print('longueur',sum(b['l'] is not None for b in O),'pas requis',sum(b['pas'] is not None for b in O),'rejets',len(rej)); print(*rej[:15],sep='\n')
if '-v' in sys.argv:
    import random; random.seed(1)
    for f in('Sierra','Nosler','Hornady'): print(*random.sample([b for b in O if b['fab']==f],3),sep='\n')
