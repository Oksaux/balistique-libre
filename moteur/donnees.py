import sqlite3,re,math,statistics as st,collections
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent.parent
DIAM={'22':5.69,'222':5.69,'223':5.69,'224':5.69,'204':5.18,'220':5.69,'221':5.69,'56':5.69,'6':6.17,'243':6.17,'240':6.17,'25':6.53,'257':6.53,'260':6.71,'65':6.71,'264':6.71,'270':7.04,'68':7.04,'7':7.21,'284':7.21,'280':7.21,'30':7.82,'300':7.82,'308':7.82,'75':7.82,'303':7.92,'762':7.90,'8':8.20,'338':8.59,'93':9.30,'375':9.53,'103':10.55,'444':10.90,'45':11.63,'50':12.98}
def diam(cal):
    x=cal.lower().lstrip('.').replace(',','.'); m=re.match(r'(\d+(?:\.\d+)?)',x)
    if not m: return None
    n=m[1].replace('.',''); 
    if n.startswith('30') and x.startswith('30-'): n='30'
    return DIAM.get(n)
def cle(cal):
    import sys; x=cal.lower()
    for a,b in(('winchester','win'),('remington','rem'),('magnum','mag'),('springfield','spring'),('blackout','blk'),('aac',''),('×','x'),('lapua','lap'),(' mm',''),('mm','')): x=x.replace(a,b)
    return re.sub(r'[^a-z0-9]','',x)
def l3():
    c=sqlite3.connect(R/'base/balistique.db'); o={}
    for k,L in c.execute('select calibre,L3_mm from cip'): o[cle(re.sub(r'^(LANGWAFFEN|RIFLES)\s+','',k))]=L
    o.update({'65x47lap':47.0,'338normamag':63.3,'6xc':48.4,'6normabr':39.6,'50browning':99.3,'338winmag':63.5,'338lapmag':69.2,'56x50rmag':50.0,'65x55se':55.0,'7x57':57,'7x64':64,'75x55swiss':55.6,'762x39':38.7,'762x54r':53.7,'708rem':51.7,'7rem mag':63.5,'7remmag':63.5,'8x57irs':57,'8x57is':57,'8x68s':67.5,'93x64brenneke':64,'93x74r':74.7,'103x60r':60.8,'300blk':34.75})
    return o
def reload_swiss():
    c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row; L=l3()
    P={r['nom']:(r['energie_J_g'],r['densite_g_l']) for r in c.execute('select * from poudres')}; o=[]
    for r in c.execute("select * from charges where source like 'reload%' and statut='fabricant' and canon_mm>=400 and remplissage_pct>0 and pression>0 order by id"):
        d=diam(r['calibre']); k=cle(r['calibre'])
        if not d or k not in L or k in('357mag','44remmag','45colt'): continue
        Q,rb=P[r['poudre']]
        o.append(dict(id=r['id'],cal=k,pou=r['poudre'][-4:],niv=r['niveau'],M=r['balle_gr']*6.479891e-5,m=r['charge_g']*1e-3,V0=r['charge_g']/rb/r['remplissage_pct']*100*1e-3,d=d*1e-3,L=(r['canon_mm']-L[k]+d)*1e-3,Q=Q*1e3,rho=1600.,v=r['vitesse_ms'],P=r['pression']*1e5))
    return o
def tab(o,*k): return [np.array([x[i] for x in o]) for i in k]

def poudre(p):
    p=p.lower().replace('hodgdon/imr/win/acc/ramshot ','').replace('’',"'")
    p=re.sub(r'\b(hodgdon|alliant|vihtavuori|viht|vv|ramshot|reload swiss|norma|enduron|end)\b\.?','',p)
    p=re.sub(r'\b(accurate|acc|aa)\b','a',p); p=re.sub(r'\b(winchester|win)\b','w',p); p=re.sub(r'\b(reloder|rel|rl|re)\b','re',p)
    p=re.sub(r'[^a-z0-9]','',p)
    if re.fullmatch(r'(231|296|748|760)',p): p='w'+p
    p=re.sub(r'^ano','a',p); p=re.sub(r'^no(\d)',r'a\1',p)
    return {'cfeblack':'cfeblk','imr8208':'imr8208xbr','8208xbr':'imr8208xbr'}.get(p,p)

def volumes():
    """Volume sous la balle par calibre, droite en fonction de la masse de balle (donnees Reload Swiss)."""
    g=collections.defaultdict(list)
    for x in reload_swiss(): g[x['cal']].append((x['M'],x['V0'],x['L'],x['d']))
    o={}
    for k,v in g.items():
        a=np.array(v); p=np.polyfit(a[:,0],a[:,1],1) if len(set(a[:,0]))>3 else (0,np.median(a[:,1]))
        if p[0]>0: p=(0,np.median(a[:,1]))
        o[k]=(tuple(p),a[:,0].min(),a[:,0].max())
    return o
def autres(src):
    """Recettes d'un autre fabricant, dans les calibres dont le volume est connu."""
    c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row; L=l3(); V=volumes(); o=[]
    E={poudre(r['nom']):(r['energie_J_g'],r['densite_g_l']) for r in c.execute('select * from poudres')}
    for r in c.execute("select * from charges where source like ? and canon_mm>=400 and statut!='client' order by id",(src+'%',)):
        k=cle(re.sub(r'%2.','',r['calibre']))
        if k not in V: continue
        p,lo,hi=V[k]; M=r['balle_gr']*6.479891e-5
        if not .85*lo<=M<=1.15*hi: continue
        q=poudre(r['poudre']); P=np.nan
        if r['pression'] and r['pression_unite']=='PSI': P=r['pression']*6894.76
        d=diam(r['calibre'])
        o.append(dict(id=r['id'],cal=k,pou=q,niv=r['niveau'],M=M,m=r['charge_g']*1e-3,V0=p[0]*M+p[1],d=d*1e-3,L=(r['canon_mm']-L[k]+d)*1e-3,Q=E.get(q,(3850,0))[0]*1e3,rho=1600.,v=r['vitesse_ms'],P=P))
    return o
