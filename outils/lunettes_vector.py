#!/usr/bin/env python3
"""Catalogue Vector Optics app/lunettes_vector.json (hors depot, comme les autres catalogues de fabricants).
Usage : lunettes_vector.py fiches.json, ou {code:{titre,mag,fp,clic,ret,url}} releve sur les pages du fabricant le 27/12/2026."""
import json,re,sys; from pathlib import Path
# Pas et forme quand le fabricant les ecrit ; hauteur graduee seulement si elle est lue sur le plan cote
RET={'VOF-EHT':('mrad','sapin',.5,10),'VOS-EHT':('mrad','sapin',.5,10),'VCT-34':('mrad','sapin',.2,None),'VEC-MBR':('mrad','sapin',.2,None),'VEC-MBR2':('mrad','sapin',.2,None),'VTA-5 MIL':('mrad','sapin',.5,None),
 'MPR-4':('mrad','croix',.5,None),'MPR-V5':('mrad','croix',.5,None),'MPX1':('mrad','croix',.5,None),'VOR-6 MIL':('mrad','croix',.5,None),'VTA-3 MIL':('mrad','croix',.5,None),'VCO-5 MIL':('mrad','croix',.25,None),
 'VCO-6 MOA':('moa','croix',1,None),'VOR-5 MOA':('moa','croix',2.5,None),'VTA-4 MOA':('moa','croix',2,None)}
VRAI={'SCOC-27':8}      # plan cote « Setting: 8x »
IDS={'SCFF-32':'vector-constantine-1-8x24-ffp-scff-32','SCFF-60':'vector-constantine-1-8x24-rar-scff-60'}
def reticule(r):
    r=re.sub(r'\s+',' ',(r or '').replace('Etched Glass ','')).strip(); r=re.sub(r'^VCT-34.*','VCT-34',r); r=re.sub(r'^VTA - ','VTA-',r).replace('VEPG-T MIL','VEPG-TMIL').replace('VET-RAR2','VET-RAR 2').replace('VET-10 BDC','VET-10BDC')
    if re.search(r'German ?#4|^G4\b',r,re.I): r='German #4, point fibre' if re.search('fib',r,re.I) else 'German #4'
    return 'Point fibre' if r=='Fiber Center Dot Reticle' else '' if r=='Etched Glass' else r.replace(' Reticle','')
o=[]
for c,v in sorted(json.load(open(sys.argv[1])).items()):
    if not(v['mag'] and v['clic'] and v['fp']): continue      # ancien modele, sans caracteristiques publiees
    n=[float(x) for x in re.findall(r'\d+(?:\.\d+)?',v['mag'])[:2]]; k=re.search(r'(\d+)/(\d+)|(\d*\.\d+)',v['clic']); clic=round(int(k[1])/int(k[2]),4) if k[1] else float(k[3]); u='moa' if 'MOA' in v['clic'] else 'mrad'
    plan='ffp' if re.search('First|FFP',v['fp']) else 'sfp'; t=re.sub(r'^34mm ','',v['titre']).replace('TAURON','Tauron'); t=re.match(r'.*?\d+(?:-\d+(?:\.\d+)?)?[xX×]\d+i?',t)[0].replace('X','x').replace('Max ','MAX '); r=reticule(v['ret']); p=RET.get(r)
    genre=' '.join(x for x in('GenII','CTR','RAR') if re.search(rf'\b{x}',v['titre']) and x not in t); d=dict(id=IDS.get(c,'vector-'+c.lower()),marque='Vector Optics',nom=' '.join(x for x in(t,genre,plan.upper(),f'({c})') if x),gmin=n[0],gmax=n[-1],plan=plan,gref=(VRAI.get(c) or (n[0] if len(n)==1 else None)) if plan=='sfp' else None,unite=u,clic=clic,reticules=[r] if r else [],src=v['url'])
    if p: d|=dict(ret_nom=r,ret_unite=p[0],ret_forme=p[1],ret_pas=p[2]); d|=dict(ret_bas=p[3]) if p[3] else {}
    elif r in('German #4','German #4, point fibre','Duplex','Point fibre'): d|=dict(ret_nom=r,ret_unite=u,ret_forme='simple')
    o.append(d)
# Page retiree du site ; caracteristiques lues dans le moteur de recherche, reticule sur la page Reticle Collection
o.append(dict(id='vector-scff-76',marque='Vector Optics',nom='Constantine 1-8x24 GenII CTR FFP (SCFF-76)',gmin=1.,gmax=8.,plan='ffp',gref=None,unite='mrad',clic=.1,reticules=['VOF-EHT'],ret_nom='VOF-EHT',ret_unite='mrad',ret_forme='sapin',ret_pas=.5,ret_bas=10,src='https://www.vectoroptics.com/Reticle-Collection'))
o.sort(key=lambda d:(re.sub(r'[\d.x].*','',d['nom']),d['gmin'],d['gmax'],d['nom'])); assert len({x['id'] for x in o})==len(o) and all(1<=x['gmin']<=x['gmax']<=70 and .04<x['clic']<=.5 for x in o)
(Path(__file__).resolve().parent.parent/'app/lunettes_vector.json').write_text(json.dumps(o,ensure_ascii=False,indent=1)+'\n'); print(len(o),'lunettes,',sum('ret_pas' in x for x in o),'avec graduations,',sum(x.get('ret_forme')=='simple' for x in o),'croix simples')
