"""Le calcul du site face a toutes les tables de fabricants : par calibre, longueur de canon, niveau de charge et source.
Verifie aussi les pentes (effet de la charge et du canon), independantes du calage de chaque poudre.
Ecart = calcul / table - 1. Les poudres sont calees en partie sur ces tables : voir valider.py et fabricants.py pour le jamais vu."""
import collections,csv,math,re,sys; from concurrent.futures import ProcessPoolExecutor; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'app'),str(R/'moteur')]
import numpy as np, calcul as C; from donnees import cle,poudre
NP={poudre(re.sub(r' \(Hodgdon\)$','',p)):p for p in C.M['poudres']}
def lit():
    vus=set(); n=collections.Counter()
    for r in csv.DictReader(open(R/'base/charges.csv')):
        n['lignes']+=1; g=lambda k:float(r[k]) if r[k] else None
        if r['statut']=='client' or not(r['charge_g'] and r['canon_mm'] and r['balle_gr'] and r['vitesse_ms']): n['incomplete ou de client']+=1; continue
        k=cle(re.sub(r'%2.','',r['calibre'])); p=NP.get(poudre(r['poudre'])); c=C.M['calibres'].get(k)
        if not c or not c['col']: n['calibre absent du site']+=1; continue
        if not p: n['poudre absente du site']+=1; continue
        f=dict(bar=1,PSI=.0689476).get(r['pression_unite']); x=dict(source=r['source'].split('/')[0],niveau=r['niveau'],balle=r['balle_type'],calibre=k,poudre=p,balle_gr=g('balle_gr'),charge_g=g('charge_g'),canon_mm=g('canon_mm'),col_mm=g('col_mm') or c['col'],vt=g('vitesse_ms'),pt=g('pression')*f if g('pression') and f else None)
        u=tuple(x.values())
        if u in vus: n['doublon']+=1; continue
        vus.add(u); yield x
    if (R/'base/lovex.csv').exists():      # guide Lovex 2019, prive ; vitesse a 5 m ramenee a la bouche
        for r in csv.DictReader(open(R/'base/lovex.csv')): yield dict(source='lovex',niveau=r['niveau'],balle='',calibre=r['cal'],poudre='Lovex '+r['poudre'],balle_gr=round(float(r['balle_g'])/.06479891,1),charge_g=float(r['charge_g']),canon_mm=float(r['canon_mm']),col_mm=float(r['col_mm']),vt=float(r['v5_ms'])*1.005,pt=float(r['bar']) if r['bar'] else None)
    print(dict(n))
def lot(L):
    o=[]; N=[]
    for x in L:
        r=C.SimpleNamespace(**C.epure(x))
        try: n=C.prepare(r); N.append((x,r,n))
        except C.Refus: o.append(dict(x,refus=1))
    if N:
        s=C.lance([n['x'] for _,_,n in N])
        for i,(x,r,n) in enumerate(N):
            if not s['sorti'][i]: o.append(dict(x,refus=1)); continue
            v,P=float(s['v'][i])*n['fv'],float(s['pmax'][i])/1e5; m=C.marges(r,n['c'],n['p'],n['k'],v,n.get('v2',0.)); o.append(dict(x,v=v,p=P,ev=m[0],ep=m[1],e=v/x['vt']-1,q=P/x['pt']-1 if x['pt'] else None))
    return o
def bilan(t,G,mini=30):
    print('\n'+t); print(f"{'':26}{'charges':>8} | vitesse : {'biais':>6} {'typique':>8} {'9 sur 10':>9} {'dans marge':>10} | pression : {'nb':>5} {'biais':>6} {'typique':>8} {'9 sur 10':>9} {'dans marge':>10}")
    for k,l in G:
        if len(l)<mini: continue
        e=np.array([x['e'] for x in l]); q=np.array([x['q'] for x in l if x['q'] is not None]); a=f"{str(k)[:26]:26}{len(l):8} |           {100*np.median(e):+6.1f} {100*np.median(abs(e)):8.1f} {100*np.quantile(abs(e),.9):9.1f} {100*np.mean([abs(math.log(1+x['e']))<=-math.log(1-x['ev']) for x in l]):9.0f}% |"
        if len(q)>=20: a+=f"            {len(q):5} {100*np.median(q):+6.1f} {100*np.median(abs(q)):8.1f} {100*np.quantile(abs(q),.9):9.1f} {100*np.mean([x['pt']<=x['p']*(1+x['ep']) and x['pt']>=x['p']*(1-x['ep']) for x in l if x['q'] is not None]):9.0f}%"
        print(a)
def par(L,f): 
    G=collections.defaultdict(list); [G[f(x)].append(x) for x in L]; return sorted(G.items(),key=lambda k:str(k[0]))
if __name__=='__main__':
    X=list(lit()); B=[X[i:i+400] for i in range(0,len(X),400)]
    with ProcessPoolExecutor(6) as P: T=[y for l in P.map(lot,B) for y in l]
    L=[x for x in T if 'v' in x]; print(len(X),'charges testees,',len(T)-len(L),'refusees par le site,',len({x['calibre'] for x in L}),'calibres,',len({x['poudre'] for x in L}),'poudres, canons de',round(min(x['canon_mm'] for x in L)),'a',round(max(x['canon_mm'] for x in L)),'mm')
    bilan('TOUT',[('ensemble',L)]); bilan('PAR SOURCE',par(L,lambda x:x['source'])); bilan('PAR CANON (mm)',par(L,lambda x:next((f'{a}-{b}' for a,b in((0,400),(400,500),(500,560),(560,610),(610,660),(660,2000)) if a<=x['canon_mm']<b)))); bilan('PAR NIVEAU',par(L,lambda x:x['niveau'])); bilan('PAR VITESSE',par(L,lambda x:'0 sous 380' if x['vt']<380 else '1 380-600' if x['vt']<600 else '2 600-800' if x['vt']<800 else '3 800-1000' if x['vt']<1000 else '4 plus de 1000'))
    bilan('PAR CALIBRE',[(C.M['calibres'][k]['nom'],l) for k,l in par(L,lambda x:x['calibre'])])
    D_=lambda l:[x['pt']>x['p']*(1+x['ep']) for x in l if x['pt']]
    print(f"\nCOTE DANGEREUX : pression de la table au-dessus du haut de la marge affichee : {100*np.mean(D_(L)):.1f} % des charges ({len(D_(L))}) ; charges maxi {100*np.mean(D_([x for x in L if x['niveau']=='max'])):.1f} %")
    for k,l in sorted(par(L,lambda x:x['calibre']),key=lambda q:-np.mean(D_(q[1]) or [0])):
        d=D_(l)
        if len(d)>=20 and np.mean(d)>.05: print(f"  {C.M['calibres'][k]['nom']:16} {100*np.mean(d):4.0f} % des {len(d)} charges")
    # pentes : meme recette, charge mini et maxi
    G=collections.defaultdict(list); [G[tuple(x[k] for k in('source','calibre','poudre','balle_gr','balle','canon_mm','col_mm'))].append(x) for x in L]; D=[];DP=[]
    for l in G.values():
        a,b=min(l,key=lambda x:x['charge_g']),max(l,key=lambda x:x['charge_g']); m=math.log(b['charge_g']/a['charge_g'])
        if m>.05 and b['vt']>a['vt']:
            D.append((math.log(b['vt']/a['vt'])/m,math.log(b['v']/a['v'])/m))
            if a['pt'] and b['pt'] and b['pt']>a['pt']: DP.append((math.log(b['pt']/a['pt'])/m,math.log(b['p']/a['p'])/m))
    for t,d in(('vitesse',D),('pression',DP)): d=np.array(d); print(f'\nEFFET DE LA CHARGE sur la {t} : +1 % de charge -> table {np.median(d[:,0]):+.2f} %, calcul {np.median(d[:,1]):+.2f} % ({len(d)} recettes)')
    # canon : meme calibre, poudre, balle (2 %), charge (interpolee), canons differents d'au moins 40 mm
    H=collections.defaultdict(lambda:collections.defaultdict(list)); [H[x['calibre'],x['poudre'],round(x['balle_gr'])][x['source'],x['canon_mm']].append(x) for x in L]; E=[]
    for h in H.values():
        K=[(k,sorted(l,key=lambda x:x['charge_g'])) for k,l in h.items()]
        for i,(ka,a) in enumerate(K):
            for kb,b in K[i+1:]:
                if abs(ka[1]-kb[1])<40: continue
                w=min(((abs(math.log(x['charge_g']/y['charge_g'])),x['charge_g'],x,y) for x in a for y in b),key=lambda z:z[:2])
                if w[0]>.006: continue
                x,y=(w[2],w[3]) if w[2]['canon_mm']>w[3]['canon_mm'] else (w[3],w[2]); d=(x['canon_mm']-y['canon_mm'])/25.4; E.append((100*math.log(x['vt']/y['vt'])/d,100*math.log(x['v']/y['v'])/d,d))
    if E: E=np.array(E); print(f'EFFET DU CANON : par pouce, table {np.average(E[:,0],weights=E[:,2]):+.2f} %, calcul {np.average(E[:,1],weights=E[:,2]):+.2f} % ({len(E)} paires de tables, tous fabricants melanges)')
    # exemples tires au sort, un par calibre courant
    import random; random.seed(26); print('\nEXEMPLES TIRES AU SORT')
    for k in('223rem','65creedmoor','243win','270win','308win','3006spring','7mmremmag','300winmag','338lapua','338lapuamag','300blk'):
        l=[x for x in L if x['calibre']==k and x['pt']] or [x for x in L if x['calibre']==k]
        for x in random.sample(l,min(2,len(l))): print(f"{C.M['calibres'][k]['nom']:22} {x['source']:12} {x['balle_gr']:5.0f} gr {x['poudre'][:24]:24} {x['charge_g']:.2f} g canon {x['canon_mm']:.0f} | {x['vt']:.0f} -> {x['v']:.0f} m/s ({100*x['e']:+.1f} %) | "+(f"{x['pt']:.0f} -> {x['p']:.0f} bar ({100*x['q']:+.0f} %)" if x['pt'] else ''))
