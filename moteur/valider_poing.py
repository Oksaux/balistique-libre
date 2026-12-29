#!/usr/bin/env python3
"""Armes de poing : le moteur, regle a part sur les charges publiees avec pression mesuree (PSI ou bar, jamais CUP), est-il assez juste ?
Etude seulement : n'ecrit aucun parametre. usage : .venv/bin/python moteur/valider_poing.py [recette|couple|calibre|source ...]"""
from calibrer import *
import calibrer as CAL, collections
POING=json.loads((R/'app/poing.json').read_text())['calibres']
# nom dans la base -> (cle C.I.P., volume a ras bord approximatif en grains d'eau : simple depart, le volume de chaque calibre est cale)
NOMS={'9mmluger':('9luger',13.3),'45acp':('45auto',26.),'45auto':('45auto',26.),'45acpauto':('45auto',26.),'40sw':('40sw',19.3),'38special':('38special',23.4),'38specialp':('38special',23.4),'38spl':('38special',23.4),'357magnum':('357mag',26.2),'44remingtonmagnum':('44mag',38.),
 '44remmag':('44mag',38.),'357sig':('357sig',19.3),'380auto':('9br',11.8),'38superautop':('38super',17.6),'38superauto':('38super',17.6),'10mmauto':('10auto',24.1),'45colt':('45colt',41.6),'45coltrugerfreedomarmstconly':('45colt',41.6)}
CANON={'9luger':102,'45auto':127,'40sw':102,'38special':196,'357mag':254,'44mag':210,'357sig':102,'9br':95,'38super':127,'10auto':127,'45colt':184}      # canon d'essai habituel, si la table ne le dit pas : joue peu sur la pression
def longueur(c,gr,t):
    t=(t or '').upper(); ro,f=10.7,1.24
    if re.search(r'BAR |TAC-XP|XPB|COPPER|CEB|PLYCS|ARX|SOLID|MONO|LEHIGH',t): ro,f=8.9,1.3
    if re.search(r'\bL?WC\b|HBWC|DEWC|BBWC',t) and not re.search('SWC',t): f=1.05
    return f*gr*64.79891/(ro*math.pi/4*c['d']**2)
def charge(srcs=('hodgdon','reload-swiss')):
    c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row; E={poudre(r['nom']):r['energie_J_g'] for r in c.execute('select * from poudres')}; o=[]
    for r in c.execute("select * from charges where statut!='client' and pression>0 and pression_unite in('PSI','bar') and (canon_mm is null or canon_mm='' or canon_mm between 60 and 330) and vitesse_ms>0 and col_mm>0 order by id"):
        s=r['source'].split('/')[0]; k=NOMS.get(re.sub(r'[^a-z0-9]','',r['calibre'].lower()))
        if s not in srcs or not k: continue
        canon=r['canon_mm'] or (CANON[k[0]] if 'hodgdon' not in srcs else None)
        if not canon: continue
        q=POING[k[0]]; l=longueur(q,r['balle_gr'],r['balle_type']); enf=l+q['L3']-r['col_mm']
        if not .05*l<enf<l*1.05: enf=min(max(enf,.15*l),l)
        V0=(k[1]*64.79891-math.pi/4*q['d']**2*enf)*1e-9; p=poudre(r['poudre']); m=r['charge_g']*1e-3
        if m/1600>.62*V0*1.19: continue
        o.append(dict(id=r['id'],src=s,cal=k[0],pou=p,niv=r['niveau'],M=r['balle_gr']*6.479891e-5,m=m,V0=V0,d=q['d']*1e-3,L=(canon-q['L3']+enf)*1e-3,Q=(E.get(p) or 3850)*1e3,rho=1600.,v=r['vitesse_ms'],P=r['pression']*(6894.76 if r['pression_unite']=='PSI' else 1e5),pmax=q['pmax'],typ=r['balle_type'] or '',enf=enf/l))
    n=collections.Counter(x['pou'] for x in o); return [x for x in o if n[x['pou']]>=8]
CAL.B.update(h0=(.02,.5),b=(-.9,8),kv=(.8,1.4)); CAL.SC=.12
def dit(t,o,e):
    print(t); bilan('vitesse',e[0]); bilan('pression',e[1]); x=e[1][np.isfinite(e[1])]; print(f"  pression reelle plus haute que le calcul de : >15 % {100*np.mean(x<-math.log(1.15)):.1f} % des charges ; >25 % {100*np.mean(x<-math.log(1.25)):.1f} % ; >40 % {100*np.mean(x<-math.log(1.4)):.1f} % ; pire {100*(math.exp(-x.min())-1):.0f} %")
CLES=dict(recette=lambda x:(x['cal'],x['pou'],round(x['M'],6),x['typ']),couple=lambda x:(x['cal'],x['pou']),calibre=lambda x:x['cal'])
def pli(a):
    tr,te,i=a; h=random.Random(i); F=ajuste(h.sample(tr,min(800,len(tr))),it=20,pas=50); F=ajuste(h.sample(tr,min(2000,len(tr))),it=7,pas=50,G=F['G'],lA={k:math.log(v) for k,v in F['A'].items()}); te=[x for x in te if x['pou'] in F['A']]; return [x['id'] for x in te],ecarts(te,F)
def croix(o,f,k=5):
    g=sorted({f(x) for x in o},key=str); random.Random(3).shuffle(g); k=min(k,len(g)); n={y:i%k for i,y in enumerate(g)}
    Z=[]; t=time.time()
    with Pool(min(k,5)) as p:
        for z in p.imap_unordered(pli,[([x for x in o if n[f(x)]!=i],[x for x in o if n[f(x)]==i],i) for i in range(k)]): Z.append(z); print(f'  partie {len(Z)}/{k}, {time.time()-t:.0f} s',flush=True)
    return [i for z in Z for i in z[0]],np.array([np.concatenate([z[1][j] for z in Z]) for j in(0,1)])
if __name__=='__main__':
    o=charge(); t=time.time(); D={x['id']:x for x in o}; print(len(o),'charges,',len({x['cal'] for x in o}),'calibres,',len({x['pou'] for x in o}),'poudres,',dict(collections.Counter(x['src'] for x in o)))
    for q in sys.argv[1:] or ['recette']:
        i,e=croix(o,CLES[q]); dit(f'\nJAMAIS VU : {q} ({time.time()-t:.0f} s)',o,e); os.environ.get('SORTIE') and np.save(os.environ['SORTIE']+f'/poing_{q}.npy',np.vstack([i,e]))
        for nom,f in(('calibre',lambda x:x['cal']),('poudre',lambda x:x['pou'])):
            G=collections.defaultdict(list); [G[f(D[int(a)])].append((b,c)) for a,b,c in zip(i,*e)]; print('  par',nom,': n, biais pression, typique, 90e centile, part sous-estimee >25 %'); [print(f"    {k:12} {len(z):4} {100*np.median(z[:,1]):+6.1f} {100*np.median(abs(z[:,1])):5.1f} {100*np.quantile(abs(z[:,1]),.9):5.1f} {100*np.mean(z[:,1]<-math.log(1.25)):5.1f}") for k,z in sorted(((k,np.array(z)) for k,z in G.items()),key=lambda z:-len(z[1]))]
