"""Le recalage sur mesures ameliore-t-il la prediction ? Des vitesses de fabricants jouent le role de tirs : 1 a 3 revelees, on predit les autres
de la meme combinaison calibre + poudre. Verifie aussi que la pression relevee ne devient pas plus fausse."""
import os,sys,tempfile,json,re,math,random,sqlite3,collections; from pathlib import Path
R=Path(__file__).resolve().parent.parent; os.environ.update(SANS_COMPTE='1',ARMES_DB=tempfile.mkdtemp()+'/x.db'); os.environ.pop('FABRICANTS_DB',None)
sys.path[:0]=[str(R/'app'),str(R/'moteur')]
import numpy as np, serveur as S, carnet; from donnees import cle,poudre
random.seed(1); NP={poudre(re.sub(r' \(Hodgdon\)$','',p)):p for p in S.M['poudres']}; G=collections.defaultdict(list)
c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row
for r in c.execute("select * from charges where statut!='client' and vitesse_ms>0 and charge_g>0 and canon_mm>0"):
    k=cle(re.sub(r'%2.','',r['calibre'])); p=NP.get(poudre(r['poudre'])); C=S.M['calibres'].get(k)
    if C and p and C['col']: G[r['source'].split('/')[0],k,p].append(r)
def ev(r,k,p):
    try: q=S.Recette(calibre=k,poudre=p,balle_gr=r['balle_gr'],charge_g=r['charge_g'],canon_mm=r['canon_mm'],col_mm=r['col_mm'] or S.M['calibres'][k]['col']); n=S.noyau(q)
    except Exception: return None
    f=dict(bar=1,PSI=.0689476).get(r['pression_unite'])
    return dict(calibre=k,poudre=p,gr=q.balle_gr,charge=q.charge_g,canon=q.canon_mm,d=math.log(r['vitesse_ms']/n['v']),s2=.005**2,sm=n['ev']/1.645,ev=n['ev'],u=1,dp=math.log(r['pression']*f/n['P']) if f and r['pression'] else None,n=n,q=q)
K=[g for g in G if len(G[g])>=5]; random.shuffle(K); K=K[:int(sys.argv[1]) if len(sys.argv)>1 else 130]; res=collections.defaultdict(list); pr=[]
for g in K:
    L=[x for x in (ev(r,g[1],g[2]) for r in random.sample(G[g],min(14,len(G[g])))) if x]
    if len(L)<5: continue
    for nb in(1,2,3):
        for _ in range(3):
            T=random.sample(L,nb); T=[dict(t,u=i) for i,t in enumerate(T)]
            for x in L:
                if any(x['q']==t['q'] for t in T): continue
                z=carnet.recale(x,T,x['sm'])
                if not z: continue
                e=min(x['ev'],1.645*z[1]); res[nb].append((abs(x['d']),abs(x['d']-z[0]),abs(math.exp(x['d']-z[0])-1)<=e,e,x['ev'],max(carnet.proche(x,t) for t in T)))
                if nb==1 and x['dp'] is not None and z[0]>.01: pr.append((x['dp'],z[0]))
for nb,a in res.items():
    a=np.array(a,float); print(f"{nb} tir(s) connus : n={len(a)}  erreur mediane {100*np.median(a[:,0]):.1f} % -> {100*np.median(a[:,1]):.1f} %   90e centile {100*np.quantile(a[:,0],.9):.1f} -> {100*np.quantile(a[:,1],.9):.1f} %   marge moyenne {100*a[:,4].mean():.1f} -> {100*a[:,3].mean():.1f} %   dans la marge {100*a[:,2].mean():.0f} %")
    for lo,hi in((.1,.6),(.6,.9),(.9,1.01)):
        b=a[(a[:,5]>=lo)&(a[:,5]<hi)]
        if len(b): print(f"     proximite {lo}-{min(hi,1)} : n={len(b)} mediane {100*np.median(b[:,0]):.1f} -> {100*np.median(b[:,1]):.1f} %, dans la marge {100*b[:,2].mean():.0f} %")
p=np.array(pr)
if len(p):
    for q in(0,2,3,4): e=p[:,0]-q*p[:,1]; print(f'pression relevee de v^{q} (n={len(p)}) : biais median {100*np.median(e):+.1f} %, |erreur| mediane {100*np.median(abs(e)):.1f} %, sous-estimee de plus de 15 % : {100*np.mean(e>.15):.0f} %')
