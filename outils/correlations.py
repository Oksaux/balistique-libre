#!/usr/bin/env python3
"""Correlations entre sources, etuis, amorces et balles. Compare toujours a poudre, calibre et
masse de balle identiques, et a charge egale (interpolation, jamais d'extrapolation)."""
import re, sqlite3, math, itertools, statistics as st, collections, random, csv
from pathlib import Path
R=Path(__file__).resolve().parent.parent
c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row
def poudre(p):
    p=p.lower().replace('hodgdon/imr/win/acc/ramshot ','').replace('’',"'")
    p=re.sub(r'\b(hodgdon|alliant|vihtavuori|viht|vv|ramshot|reload swiss|norma|enduron|end)\b\.?','',p)
    p=re.sub(r'\b(accurate|acc|aa)\b','a',p); p=re.sub(r'\b(winchester|win)\b','w',p); p=re.sub(r'\b(reloder|rel|rl|re)\b','re',p)
    p=re.sub(r'[^a-z0-9]','',p)
    if re.fullmatch(r'(231|296|748|760)',p): p='w'+p
    p=re.sub(r'^ano','a',p); p=re.sub(r'^no(\d)',r'a\1',p)
    return {'cfeblack':'cfeblk','imr8208':'imr8208xbr','8208xbr':'imr8208xbr'}.get(p,p)
def cal(x):
    x=x.lower().replace('%28','(').replace('%29',')'); x=re.sub(r'\(.*?\)','',x).replace(',','.')
    for a,b in(('winchester','win'),('remington','rem'),('magnum','mag'),('springfield','spring'),('blackout','blk'),('weatherby','wby'),('weath','wby'),('norma',''),('short mag','sm'),('ultra mag','um'),('swedish mauser','55se'),('lapua',''),('special','spl')): x=x.replace(a,b)
    x=re.sub(r'[^a-z0-9]','',x)
    return {'300aacblk':'300blk','308':'308win','223':'223rem','7mm08':'7mm08rem','3006':'3006spring','300winsm':'300wsm','270winsm':'270wsm','65x5555se':'65x55','65x55se':'65x55'}.get(x,x)
def marque(x):
    if not x: return None
    x=x.lower()
    for k,v in(('lake city','Lake City'),('rem','Remington'),('win','Winchester'),('fed','Federal'),('horn','Hornady'),('lapua','Lapua'),('norma','Norma'),('star','Starline'),('nosler','Nosler'),('rws','RWS'),('geco','Geco'),('s&b','S&B'),('ppu','PPU'),('jag','Jagemann'),('speer','Speer'),('ruag','RUAG')):
        if x.startswith(k): return v
def amorce(x):
    if not x: return None
    x=x.lower().replace('.',' '); m=re.search(r'cci\W*(br\s?-?[24]|\d{3})',x)
    if m: return 'CCI '+re.sub(r'\W','',m[1]).upper()
    m=re.search(r'fed\w*\W*(?:gm)?(\d{3}\s?m?)',x)
    if m: return 'Federal '+m[1].replace(' ','').upper()
    m=re.search(r'rem\w*\W*(6 ?1/2|7 ?1/2|9 ?1/2 ?m?)',x)
    if m: return 'Remington '+m[1].replace(' 1/2','½').replace('1/2','½').strip()
    if re.search(r'\b(wlrm|wlr|wsr|wsrm)\b',x): return 'Winchester '+re.search(r'wlrm|wsrm|wlr|wsr',x)[0].upper()
    m=re.search(r'rws\W*(\d{4})',x)
    return 'RWS '+m[1] if m else None
S={'hodgdon':'Hodgdon','reload-swiss':'Reload Swiss','vihtavuori':'Vihtavuori','sierra':'Sierra','speer':'Speer','alliant':'Alliant','shooters-world':'Shooters W.','norma':'Norma'}
C=collections.OrderedDict()   # une courbe = une recette d'une source : charge -> vitesse, pression
for r in c.execute('select * from charges order by id'):
    k=(r['source'].split('/')[0],r['statut']=='client',cal(r['calibre']),poudre(r['poudre']),r['balle_gr'],r['balle_fab'],r['balle_type'],r['etui'],r['amorce'],r['col_mm'],r['canon_mm'],r['page'])
    C.setdefault(k,{})[r['charge_g']]=(r['vitesse_ms'],r['pression'],r['pression_unite'],r['niveau'])
L=[dict(zip('src cli cal pou gr fab typ etui am col can page'.split(),k),pts=sorted(v.items())) for k,v in C.items()]
def v_a(l,m):
    P=l['pts']
    for (a,x),(b,y) in zip(P,P[1:]):
        if a<=m<=b and b>a: return x[0]*(y[0]/x[0])**(math.log(m/a)/math.log(b/a))
    for a,x in P:
        if abs(a-m)<.0015*max(m,1): return x[0]
EXP=.92  # exposant median v ~ m^a (section 1)
def proche(a,b):
    """Rapport des vitesses a charge egale ; petit ecart de charge (6 % max) corrige par EXP."""
    m=commune(a,b)
    if m:
        x,y=v_a(a,m),v_a(b,m)
        return math.log(x/y) if x and y else None
    z=min(((abs(math.log(p[0]/t[0])),math.log(p[1][0]/t[1][0])-EXP*math.log(p[0]/t[0])) for p in a['pts'] for t in b['pts']))
    return z[1] if z[0]<=.06 else None
def commune(a,b):
    lo=max(a['pts'][0][0],b['pts'][0][0]); hi=min(a['pts'][-1][0],b['pts'][-1][0])
    return (lo+hi)/2 if hi>=lo else None
q=lambda x,p: sorted(x)[min(len(x)-1,int(p*len(x)))]
out=[]
def dit(*a): s=' '.join(map(str,a)); out.append(s); print(s)
def ic(x,n=1000):
    rnd=random.Random(1); m=sorted(st.median(rnd.choices(x,k=len(x))) for _ in range(n)); return m[int(.025*n)],m[int(.975*n)]

dit('# 1. Sensibilite a la charge : v ~ m^a, P ~ m^b (depart -> max)')
G=collections.defaultdict(lambda:([],[]))
for l in L:
    if l['cli']: continue
    a,x=l['pts'][0]; b,y=l['pts'][-1]
    if b/a<1.04: continue
    G[l['src']][0].append(math.log(y[0]/x[0])/math.log(b/a))
    if x[1] and y[1] and x[2]==y[2]!='CUP': G[l['src']][1].append(math.log(y[1]/x[1])/math.log(b/a))
for s,(a,b) in G.items(): dit(f"  {S[s]:13} a={st.median(a):.2f} [{q(a,.25):.2f}-{q(a,.75):.2f}] n={len(a)}"+(f"   b={st.median(b):.2f} [{q(b,.25):.2f}-{q(b,.75):.2f}] n={len(b)}" if b else ''))

dit('\n# 2. Accord entre sources, a charge egale')
H=collections.defaultdict(list)
for l in L:
    if not l['cli']: H[l['cal'],l['pou']].append(l)
PA=collections.defaultdict(list); recettes=collections.defaultdict(set); conf=collections.defaultdict(list)
for k,ls in H.items():
    for a,b in itertools.combinations(ls,2):
        if a['src']==b['src'] or abs(a['gr']-b['gr'])>.011*a['gr']: continue
        m=commune(a,b)
        if not m: continue
        va,vb=v_a(a,m),v_a(b,m)
        if not va or not vb: continue
        s=tuple(sorted((a['src'],b['src']))); sg=1 if s[0]==a['src'] else -1
        dc=(a['can']-b['can'])*sg if a['can'] and b['can'] else None
        PA[s].append((sg*math.log(va/vb),dc,k,a['gr'],bool(a['can'] and b['can'] and min(a['can'],b['can'])>=400))); F=lambda x:'alliant+speer' if x in('alliant','speer') else x  # donnees non independantes
        if F(a['src'])!=F(b['src']): conf[k+(round(a['gr']),)]+=[F(a['src']),F(b['src'])]
def section(nom,test):
    tous=[]; n3=0; dit('  --',nom)
    for s,x in sorted(PA.items(),key=lambda z:-len(z[1])):
        g=collections.defaultdict(list)
        for d,dc,k,gr,long_ in x:
            if test(long_): g[k,round(gr)].append(d-(.0125*dc/25.4 if dc else 0))   # ramene au meme canon
        y=[st.median(v) for v in g.values()]; tous+=y
        if len(y)>=15: dit(f"  {S[s[0]]:12} / {S[s[1]]:12} ecart median {100*st.median(y):+.1f} %   90 % des ecarts entre {100*q(y,.05):+.1f} et {100*q(y,.95):+.1f} %   recettes={len(y)}")
    aa=[abs(t) for t in tous]
    if aa: dit(f"  Ensemble : |ecart| median {100*st.median(aa):.1f} %, 90e centile {100*q(aa,.9):.1f} %, comparaisons={len(aa)}")
section('armes longues, ecart de canon corrige',lambda z:z); section('armes de poing ou canon inconnu',lambda z:not z)
dit(f"  Recettes confirmees par 2 sources independantes ou plus : {len(conf)} ; par 3 ou plus : {sum(len(set(v))>2 for v in conf.values())}")
x=[(dc,d) for v in PA.values() for d,dc,_,_,z in v if z and dc and abs(dc)>=20]
if x:
    p=[100*d/(dc/25.4) for dc,d in x]; dit(f"  Effet du canon : {st.median(p):+.2f} % de vitesse par pouce (mediane, {len(p)} paires)")

def effet(titre,champ,f,autres,filtre=lambda l:True):
    """Paires d'une MEME source ne differant que par un composant."""
    dit('\n# '+titre); g=collections.defaultdict(list)
    for l in L:
        if f(l[champ]) and filtre(l): g[(l['src'],l['cli'],l['cal'],l['pou'],l['gr'])+tuple(h(l) for h in autres)].append(l)
    D=collections.defaultdict(lambda:collections.defaultdict(list)); 
    for k,ls in g.items():
        for a,b in itertools.combinations(ls,2):
            A,B=f(a[champ]),f(b[champ])
            if A==B: continue
            if A>B: a,b,A,B=b,a,B,A
            x=proche(a,b)
            if x is not None and abs(x)<.25: D[A,B][k].append(x)
    n=sum(len(v) for v in D.values()); dit(f'  {n} recettes comparables')
    for (A,B),v in sorted(D.items(),key=lambda z:-len(z[1])):
        pc=collections.defaultdict(list)
        for k,z in v.items(): pc[k[2]].append(st.median(z))
        y=[st.median(z) for z in v.values()]; w=[st.median(z) for z in pc.values()]   # w : une valeur par calibre
        if len(y)>=5: lo,hi=ic(w); dit(f"  {A} / {B} : {100*st.median(w):+.1f} % de vitesse (IC95 {100*lo:+.1f} a {100*hi:+.1f}) recettes={len(y)} calibres={len(w)} {'<- significatif' if lo*hi>0 and len(w)>=6 else '(trop peu de calibres)' if len(w)<6 else ''} sources={sorted({S[k[0]]+(' clients' if k[1] else '') for k in v})}")
t=lambda l:re.sub(r'\W','',(l['typ'] or '?').lower()); cn=lambda l:l['can']
effet('3. Etuis (meme source, balle, amorce, canon)','etui',marque,(t,lambda l:amorce(l['am']),cn))
effet('4. Amorces (meme source, balle, etui, canon)','am',amorce,(t,lambda l:marque(l['etui']),cn))
effet('3b. Etuis, amorce libre','etui',marque,(t,cn))
effet('4b. Amorces, etui libre','am',amorce,(t,cn))
def mono(x): return 'monolithique' if x and re.search(r'\bT?TSX|GMX|\bCX\b|Naturalis|E-?Tip|Hammer|\bBAR\b|Barnes|\bLRX',x,re.I) else 'plomb/chemisee' if x else None
effet('5. Balle monolithique ou chemisee plomb (meme source, masse, amorce, canon)','typ',mono,(lambda l:l['am'],cn))
dit('\n# 5b. Charge maximale, monolithique / chemisee (meme source, calibre, poudre, masse)')
g=collections.defaultdict(lambda:collections.defaultdict(list))
for l in L:
    if not l['cli'] and l['pts'][-1][1][3]=='max' and mono(l['typ']): g[l['src'],l['cal'],l['pou'],l['gr']][mono(l['typ'])].append(l['pts'][-1][0])
y=[math.log(st.median(v['monolithique'])/st.median(v['plomb/chemisee'])) for v in g.values() if len(v)==2]
if len(y)>5: lo,hi=ic(y); dit(f'  {100*st.median(y):+.1f} % de charge max (IC95 {100*lo:+.1f} a {100*hi:+.1f}) n={len(y)}')
dit('\n# 6. Longueur de portee des balles Berger et charge maximale (meme source, calibre, poudre)')
bg={}
for r in c.execute("select * from balles where fab='Berger' and portee_mm>0"): bg.setdefault((round(r['diam_mm'],1),r['masse_gr']),[]).append((r['nom'].lower(),r['portee_mm']))
dia={'22':5.7,'6':6.2,'65':6.7,'7':7.2,'30':7.8,'338':8.6}
def portee(l):
    if not re.search(r'berger|\bBER\b',f"{l['fab']} {l['typ']}",re.I): return None
    k=next((v for a,v in((r'^(22|204)',5.7),(r'^(243|6(?!5|8))',6.2),(r'^(65|26)',6.7),(r'^(7mm|7x|28)',7.2),(r'^(30)',7.8),(r'^338',8.6)) if re.match(a,l['cal'])),None)
    w=[p for n,p in bg.get((k,l['gr']),[])]
    return w[0] if len(w)==1 else None
g=collections.defaultdict(list)
for l in L:
    p=portee(l)
    if p and l['pts'][-1][1][3]=='max': g[l['src'],l['cal'],l['pou']].append((math.log(l['gr']),p,math.log(l['pts'][-1][0])))
n=sum(len(v)>2 for v in g.values()); dit(f'  groupes avec au moins 3 balles Berger de portee connue : {n}')
import numpy as np
X=[];Y=[]
for v in g.values():
    if len(v)<3: continue
    v=np.array(v); v=v-v.mean(0); X+=v[:,:2].tolist(); Y+=v[:,2].tolist()
X=np.array(X);Y=np.array(Y)
if len(Y)>20:
    B,_,_,_=np.linalg.lstsq(X,Y,rcond=None); e=Y-X@B; ddl=len(Y)-n-2; se=np.sqrt(np.diag(np.linalg.inv(X.T@X))*(e@e)/ddl)
    B1=np.linalg.lstsq(X[:,:1],Y,rcond=None)[0]; e1=Y-X[:,:1]@B1
    dit(f'  a masse egale, +1 mm de portee : {100*B[1]:+.1f} % de charge max (+/- {196*se[1]:.1f}) ; exposant de masse {B[0]:.2f} ; dispersion {100*e1.std():.1f} -> {100*e.std():.1f} % ; {len(Y)} charges')
(R/'base/correlations.txt').write_text('\n'.join(out)+'\n')
