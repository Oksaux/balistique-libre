"""Produit app/modele.json : parametres du modele uniquement, aucune charge de fabricant."""
import sys,json,sqlite3,statistics as st,collections; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'moteur'))
from donnees import *
F=json.load(open(R/'moteur/parametres.json')); al=json.load(open(R/'moteur/vivacites_autres.json')); L=l3(); V=volumes()
c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row
pm={cle(re.sub(r'^(LANGWAFFEN|RIFLES)\s+','',r['calibre'])):r['pmax_bar'] for r in c.execute('select * from cip')}; pm['300blk']=pm.get('300blk') or 3900
nom={}; col=collections.defaultdict(list); d={}
for r in c.execute("select calibre,col_mm from charges where source like 'reload%' and statut='fabricant'"):
    k=cle(r['calibre']); nom.setdefault(k,r['calibre']); d[k]=diam(r['calibre'])
    if r['col_mm']: col[k].append(r['col_mm'])
cal={k:dict(nom=nom[k],d=d[k],L3=L[k],a=float(p[0]),b=float(p[1]),C=F['C'].get(k,1.),gmin=round(lo/6.479891e-5),gmax=round(hi/6.479891e-5),col=round(st.median(col[k]),1) if col[k] else None,pmax=pm.get(k)) for k,(p,lo,hi) in V.items()}
off=json.load(open(R/'base/cip_officiel.json'))
COT=json.load(open(R/'base/cip_cotes.json'))
for k,v in cal.items():
    v['cotes']=COT[k]; o=off[k]; v['pmax']=o['Pmax']; v['cip']=dict(nom=o['nom_cip'],fiche=o['fiche'],revision=o['revision'],col_max=o['L6'],ame=o['F'],rayures_mm=o['Z'],nb=int(o['N']),pas=o['u'])
P={}
for r in c.execute('select * from poudres'):
    n=r['nom']; k=n[-4:] if n.startswith('Reload') else None
    A=F['A'].get(k) if k else al.get(poudre(n))
    if A: P[n]=dict(A=A,Q=r['energie_J_g'],dens=r['densite_g_l'],direct=bool(k))
al.pop('trailboss',None)      # pression reelle 1,75 fois le calcul (moteur/valider_marges.py) : poudre non representable
lab={}
for (n,) in c.execute("select poudre from charges where source like 'hodg%' group by poudre order by count(*)"): lab[poudre(n)]=n.replace('Hodgdon/IMR/Win/Acc/Ramshot ','')
for k,n in lab.items():
    if k in al: P[n+' (Hodgdon)']=dict(A=al[k],Q=3850,dens=None,direct=False)
# Lovex (Explosia) : guide 2019, reglage par moteur/calibrer2.py ; la valeur ci-dessous ne sert qu'aux charges lentes
for k,a in json.load(open(R/'moteur/lovex_v1.json')).items(): P['Lovex '+k]=dict(A=a,Q=3700 if k[0]=='D' else 3850,dens=None,direct=False)
import math,numpy as np
_B=[b for b in json.load(open(R/'base/balles_catalogue.json')) if b['l']]; q=np.polyfit(np.log([b['gr']/b['d']**3 for b in _B]),np.log([b['l']/b['d'] for b in _B]),1)
geo=dict(k=float(math.exp(q[1])),n=float(q[0]),cul=.78,cul_d=.83)   # longueur de balle : l/d = k (gr/d3)^n ; culot fuyant median
ET=json.load(open(R/'base/etuis_catalogue.json'))
for k,v in cal.items():
    e=next((x for x in ET if x['cal']==k),None); g=(v['gmin']+v['gmax'])/2; D=v['d']; S=math.pi/4*D*D
    if e: v['etui_gr'],v['etui_src']=e['gr'],e['src']
    elif v['col']:
        h=geo['cul']*D; b=geo['cul_d']*D; vd=S*h-math.pi*h/12*(D*D+D*b+b*b); l=D*geo['k']*(g/D**3)**geo['n']
        v['etui_gr']=round(((v['a']*g*6.479891e-5+v['b'])*1e9+S*(l+v['L3']-v['col'])-vd)/64.79891,1); v['etui_src']='estimé par le modèle, à ± 5 %'
    else: v['etui_gr']=v['etui_src']=None
cal.update({k:x['calibre'] for k,x in json.load(open(R/'base/calibres_plus.json')).items()})      # sans fiche C.I.P. : plan SAAMI
json.dump(ET,open(Path(__file__).parent/'etuis.json','w'),ensure_ascii=False)
# second reglage : moteur/calibrer2.py ; marges elargies par calibre : moteur/marges2.py. Corrections locales : memes tirs publies que ci-dessous, rapport au calage general
v2=None
if (R/'moteur/parametres2.json').exists():
    N=json.load(open(R/'moteur/parametres2.json')); g=R/'moteur/marges2.json'; W=json.load(open(g)) if g.exists() else dict(ep={},ev={}); cl=lambda n:'rs:'+n[-4:] if n.startswith('Reload') else 'lo:'+n[6:] if n.startswith('Lovex') else poudre(n.replace(' (Hodgdon)',''))
    v2=dict(G=dict(N['G'],chal=1.,nd=1.),A={n:[N['A'][cl(n)],N['b'][cl(n)]] for n in sorted(P) if cl(n) in N['A']},C=N['C'],exclus=['300blk','86blk'],ep=W['ep'],ev=W['ev'],vivacite_locale={'7remmag|IMR 4955 (Hodgdon)':1.05},vitesse_locale={'223rem|Varget (Hodgdon)':.96})
    print('second reglage :',len(v2['A']),'poudres, manquent',[n for n in P if n not in v2['A']])
# vivacite_locale et vitesse_locale : tirs publies, moteur/valider_presse.py et valider_tireurs.py ; la vitesse seule est corrigee quand les pressions des tables sont deja au-dessus du calcul
json.dump(dict(G=F['G'],geo=geo,calibres=dict(sorted(cal.items(),key=lambda z:(z[1]['d'],z[1]['nom']))),poudres=dict(sorted(P.items())),vivacite_locale={'300blk|Vihtavuori N110':870.,'7remmag|IMR 4955 (Hodgdon)':379.4},vitesse_locale={'223rem|Varget (Hodgdon)':.95},**(dict(v2=v2) if v2 else {})),open(Path(__file__).parent/'modele.json','w'),ensure_ascii=False,indent=1)
print('etuis estimes :',[k for k,v in cal.items() if v['etui_src'] and 'estim' in v['etui_src']],'inconnus :',[k for k,v in cal.items() if not v['etui_gr']]); print(len(cal),'calibres',len(P),'poudres ; sans pmax :',[k for k,v in cal.items() if not v['pmax']])

B=[b for b in json.load(open(R/'base/balles_catalogue.json')) if any(-.05<=b['d']-v['d']<=.03 for v in cal.values())]
for b in B: b['id']=f"{b['fab']} {b['ref'] or b['nom']}"
B=list({b['id']:b for b in B}.values())
json.dump(B,open(Path(__file__).parent/'balles.json','w'),ensure_ascii=False,separators=(',',':')); print(len(B),'balles utiles')
