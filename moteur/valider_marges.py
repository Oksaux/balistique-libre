"""Les marges annoncees sont-elles justes ? Erreur reelle du modele en ligne, par categorie, sur toutes les donnees de fabricants.
Attention : les poudres ont ete calees sur une partie de ces donnees, l'erreur sur une poudre ou un calibre nouveaux est plus grande."""
import os,sys,tempfile,re,math,sqlite3,collections,random; from pathlib import Path
R=Path(__file__).resolve().parent.parent; os.environ.update(SANS_COMPTE='1',ARMES_DB=tempfile.mkdtemp()+'/x.db'); os.environ.pop('FABRICANTS_DB',None); sys.path[:0]=[str(R/'app'),str(R/'moteur')]
import numpy as np, serveur as S; from donnees import cle,poudre
from concurrent.futures import ProcessPoolExecutor
NP={poudre(re.sub(r' \(Hodgdon\)$','',p)):p for p in S.M['poudres']}
def un(r):
    k=cle(re.sub(r'%2.','',r['calibre'])); p=NP.get(poudre(r['poudre'])); C=S.M['calibres'].get(k)
    if not(C and p and C['col']): return None
    try: n=S.noyau(S.Recette(calibre=k,poudre=p,balle_gr=r['balle_gr'],charge_g=r['charge_g'],canon_mm=r['canon_mm'],col_mm=r['col_mm'] or C['col']))
    except Exception: return None
    f=dict(bar=1,PSI=.0689476).get(r['pression_unite'])
    return dict(cal=k,p=p,src=r['source'].split('/')[0],gr=r['balle_gr'],ch=r['charge_g'],canon=r['canon_mm'],v=r['vitesse_ms'],dv=n['v']/r['vitesse_ms']-1,dp=n['P']/(r['pression']*f)-1 if f and r['pression'] else None,niv=n['niv'],ev=n['ev'],ep=n['ep'])
if __name__=='__main__':
    c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row; L=[dict(r) for r in c.execute("select * from charges where statut!='client' and vitesse_ms>0 and charge_g>0 and canon_mm>0")]
    b=[r for r in L if cle(re.sub(r'%2.','',r['calibre']))=='300blk']; a=[r for r in L if r not in b]; random.seed(2); a=random.sample(a,min(int(os.environ.get('N','3000')),len(a)))
    with ProcessPoolExecutor(5) as x: O=[o for o in x.map(un,a+b,chunksize=40) if o]
    def bil(t,l):
        if not l: return print(t,': aucune donnee')
        v=np.array([o['dv'] for o in l]); q=np.array([o['dp'] for o in l if o['dp'] is not None]); g=lambda z:f"biais {100*np.median(z):+.1f} mediane {100*np.median(abs(z)):.1f} 90% {100*np.quantile(abs(z),.9):.1f} max {100*abs(z).max():.0f}"
        print(f"{t} n={len(v)}\n    vitesse  {g(v)}   annonce +-{100*np.mean([o['ev'] for o in l]):.1f}"+(f"\n    pression {g(q)} (n={len(q)})  annonce +-{100*np.mean([o['ep'] for o in l]):.0f}" if len(q) else ''))
    N=[o for o in O if o['cal']!='300blk']; B=[o for o in O if o['cal']=='300blk']
    for n in('bonne','moyenne','faible'): bil('hors .300 BLK, fiabilite '+n,[o for o in N if o['niv']==n])
    bil('  dont canon < 400 mm',[o for o in N if o['canon']<400]); bil('  dont v < 380',[o for o in N if o['v']<380])
    bil('.300 BLK tout',B); bil('.300 BLK supersonique',[o for o in B if o['v']>=400]); bil('.300 BLK subsonique',[o for o in B if o['v']<400])
    print('\npart des recettes dont la valeur reelle est dans la marge annoncee, et part au-dessus')
    for t,l in(('bonne',[o for o in N if o['niv']=='bonne']),('moyenne',[o for o in N if o['niv']=='moyenne']),('300 BLK rapide',[o for o in B if o['v']>=400]),('300 BLK lent',[o for o in B if o['v']<400]),('300 BLK N110',[o for o in B if 'N110' in o['p']])):
        for k,e in(('dv','ev'),('dp','ep')):
            z=[(1/(1+o[k])-1,o[e]) for o in l if o[k] is not None]
            if z: print(f"  {t:16s} {k} n={len(z):4d} dedans {100*np.mean([abs(x)<=m for x,m in z]):.0f} %  au-dessus {100*np.mean([x>m for x,m in z]):.0f} %  marge {100*np.mean([m for _,m in z]):.0f} %")
    # reel / calcule : c'est ce rapport qui dit jusqu'ou la vraie valeur peut monter
    print('\nreel / calcule, centiles 5 - 50 - 95 (et 2,5 - 97,5)')
    def rap(t,l):
        for nom,k in(('vitesse','dv'),('pression','dp')):
            z=np.array([1/(1+o[k]) for o in l if o[k] is not None])
            if len(z)>15: print(f"  {t:34s} {nom:8s} n={len(z):4d}  "+' '.join(f'{x:.3f}' for x in np.quantile(z,[.05,.5,.95]))+'   ('+' '.join(f'{x:.3f}' for x in np.quantile(z,[.025,.975]))+')')
    T=[o for o in O if o['p']!='Trail Boss (Hodgdon)']; Bs=[o for o in T if o['cal']=='300blk']
    for n in('bonne','moyenne'): rap(n,[o for o in T if o['cal']!='300blk' and o['niv']==n])
    for f in('hodgdon','sierra','speer','vihtavuori','lovex','norma','hornady'): rap('  moyenne, source '+f,[o for o in T if o['cal']!='300blk' and o['niv']=='moyenne' and o['src'].startswith(f)])
    rap('300 BLK >= 400 m/s',[o for o in Bs if o['v']>=400]); rap('300 BLK < 400',[o for o in Bs if o['v']<400]); rap('300 BLK < 340',[o for o in Bs if o['v']<340]); rap('300 BLK N110',[o for o in Bs if 'N110' in o['p']]); rap('300 BLK N110 < 400',[o for o in Bs if 'N110' in o['p'] and o['v']<400])
    for f in('hodgdon','sierra','speer','vihtavuori','reload'): rap('  300 BLK '+f,[o for o in Bs if o['src'].startswith(f)])
    print('\npoudres ou la pression reelle depasse nettement le calcul (mediane > 1,25) :'); G=collections.defaultdict(list)
    for o in O:
        if o['dp'] is not None: G[o['p']].append((1/(1+o['dp']),o['cal']))
    for k,l in G.items():
        m=np.median([x for x,_ in l])
        if m>1.25 or m<.75: print('  ',k,len(l),round(m,2),collections.Counter(c for _,c in l).most_common(4))
