#!/usr/bin/env python3
"""Second reglage du moteur, pour les armes de poing. Donnees privees : tables avec pression mesuree (Hodgdon, Reload Swiss, Shooters World), essais publies avec de vraies armes (base/tirs_poing.txt), pressions publiees isolees.
usage : calibrer_poing.py essai          validation : balles jamais vues, avec et sans les nouvelles donnees (aucun fichier du site modifie)
        calibrer_poing.py ecrit          cale sur tout et ecrit app/modele_poing.json"""
from valider_poing import *
OUVERTS=('9luger','10auto','9br','45auto','38special','44mag'); BANNIES={'trailboss'}; FERMES={('10auto','a5'),('10auto','a9'),('44mag','rs20')}      # FERMES : moins de 8 pressions sures, celles des charges de depart semblent calculees et non mesurees (29/12/2026)
CAP={v[0]:v[1] for v in NOMS.values()}
def struct(t):
    t=(t or '').upper().replace('XTP','')
    return 'mono' if re.search(r'BAR |XP|COPPER|CEB|LGH|SOLID|LEHIGH|PLYCS|ARX',t) else 'plomb' if re.search(r'\bLC\b|LCN|CAST|MCB|LRN|LSWC|WC|LEAD|LFP|LFN',t) else 'chemisee'
def lref(d,gr,st): ro,f=(8.9,1.3) if st=='mono' else (10.7,1.24); return f*gr*64.79891/(ro*math.pi/4*d*d)      # meme formule que calcul.longueur_ref
def entree(cal,gr,typ,g,col,canon,v,P,pou,src,Q):
    q=POING[cal]; st=struct(typ); l=lref(q['d'],gr,st); enf=min(max(l+q['L3']-col,.15*l),l)
    return dict(src=src,cal=cal,pou=pou,niv='',M=gr*6.479891e-5,m=g*1e-3,V0=(CAP[cal]*64.79891-math.pi/4*q['d']**2*enf)*1e-9,d=q['d']*1e-3,L=(canon-q['L3']+enf)*1e-3,Q=Q,rho=1600.,v=v,P=P,pmax=q['pmax'],typ=typ,st=st,enf=enf/l,gr=gr,col=col)
def tables(): return [x for x in charge()]
def refait(o):
    '''Memes charges, avec la longueur de balle que le site saura estimer.'''
    c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row; B={r['id']:r for r in c.execute('select id,col_mm,canon_mm,balle_gr from charges')}
    return [dict(entree(x['cal'],B[x['id']]['balle_gr'],x['typ'],x['m']*1e3,B[x['id']]['col_mm'],B[x['id']]['canon_mm'] or CANON[x['cal']],x['v'],x['P'],x['pou'],x['src'],x['Q']),niv=x['niv'],id=x['id']) for x in o]
def nouvelles(EN):
    o=[dict(x,v=float('nan')) for x in refait(charge(('shooters-world',)))]; A=None      # canon non publie : pression seule
    for l in open(R/'base/tirs_poing.txt'):
        l=l.strip()
        if not l or l[0]=='#': continue
        c=[z.strip() for z in l.lstrip('@ ').split('|')]
        if l[0]=='@': A=c; continue
        gr,typ=c[0].split(' ',1); p=re.sub(r'[^a-z0-9]','',c[2].lower())
        if p not in EN: continue
        for t in c[3].split(): g,v=map(float,t.split(':')); o.append(dict(entree(A[2],float(gr),typ,g*.06479891,float(c[1])*25.4,float(A[3])*25.4,v*.3048,float('nan'),p,'tir',EN[p]),id=-len(o)-1))
    # Shooting Times, .45 ACP, W231, plomb, canon de 5 pouces ; longueur non donnee : 1,25 pouce suppose
    o+=[dict(entree('45auto',gr,'LC',g*.06479891,31.75,127,v*.3048,P*6894.76,'w231','banc',EN['w231']),id=-9000-i) for i,(gr,g,v,P) in enumerate(((250,4.8,776,16400),(250,5.6,866,21000),(255,4.4,732,16500),(255,5.0,815,20800)))]
    return o
def cale(tr,i=0):
    h=random.Random(i); F=ajuste(h.sample(tr,min(900,len(tr))),it=16,pas=50); return ajuste(tr,it=6,pas=50,G=F['G'],fixe=True,lA={k:math.log(v) for k,v in F['A'].items()})
def ligne(x,ref): r=ref.get(x['cal'],(x['gr'],x['enf'])); return [('p',x['pou']),('cp',x['cal'],x['pou']),('m',x['st']),('cm',x['cal'],x['st'])],(math.log(x['gr']/r[0])*3,(x['enf']-r[1])*3)
def reste(tr,e,lam=6.):
    '''Ecart de pression restant (log), appris par poudre, calibre x poudre, matiere, masse, enfoncement ; retreci vers zero.'''
    w=np.isfinite(e); tr=[x for x,k in zip(tr,w) if k]; e=np.clip(e[w],-.6,.6); ref={c:[float(z) for z in np.mean([(x['gr'],x['enf']) for x in tr if x['cal']==c],0)] for c in {x['cal'] for x in tr}}; ix={}
    for x in tr: [ix.setdefault(k,len(ix)) for k in ligne(x,ref)[0]]
    A=np.zeros((len(tr),len(ix)+2))
    for i,x in enumerate(tr): k,s=ligne(x,ref); A[i,[ix[z] for z in k]]=1; A[i,-2:]=s
    b=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@e); return dict(b={'|'.join(k):float(b[i]) for k,i in ix.items()},masse=float(b[-2]),enf=float(b[-1]),ref=ref)
def corrige(x,Z): k,s=ligne(x,Z['ref']); return sum(Z['b'].get('|'.join(z),0.) for z in k)+Z['masse']*s[0]+Z['enf']*s[1]
def fold(a):
    nom,tr,te,i=a; F=cale(tr,i); tr=[x for x in tr if x['pou'] in F['A']]; te=[x for x in te if x['pou'] in F['A']]; Z=reste(tr,ecarts(tr,F)[1]); ev,ep=ecarts(te,F); return nom,[(x['id'],x['src'],x['cal'],x['pou'],x['st'],x['niv'],x['P'],x['pmax'],float(v),float(p),float(p-corrige(x,Z))) for x,v,p in zip(te,ev,ep)]
def q(e,f=100): e=np.abs(e); return f"typ {f*np.median(e):4.1f} 9/10 {f*np.quantile(e,.9):4.1f}" if len(e) else '-'
if __name__=='__main__':
    a=refait(charge()); EN={x['pou']:x['Q'] for x in a}; n=nouvelles(EN); print(len(a),'charges de table,',len(n),'nouvelles',dict(collections.Counter(x['src'] for x in n)),flush=True); t=time.time()
    if sys.argv[1]=='essai':
        cle=lambda x:(x['cal'],round(x['gr']),x['typ']); g=sorted({cle(x) for x in a+n},key=str); random.Random(3).shuffle(g); k={y:i%5 for i,y in enumerate(g)}; T=[]
        for i in range(5):
            te=[x for x in a+n if k[cle(x)]==i]; T+=[('sans',[x for x in a if k[cle(x)]!=i],te,i),('avec',[x for x in a+n if k[cle(x)]!=i],te,i)]
        D={'sans':[],'avec':[]}
        with Pool(int(os.environ.get('PROCS',5))) as p:
            for nom,z in p.imap_unordered(fold,T): D[nom]+=z; print(' ',nom,f'{time.time()-t:.0f} s',flush=True)
        json.dump(D,open(R/'banc/poing_essai.json','w'))
        for nom,z in D.items():
            print('=====',nom,'les nouvelles donnees'); h=[x for x in z if x[1] in('hodgdon','reload-swiss')]
            print('tables, pression : moteur',q(np.array([x[9] for x in h])),'| corrige',q(np.array([x[10] for x in h])),'| vitesse',q(np.array([x[8] for x in h])))
            for s in('shooters-world','banc'): w=[x for x in z if x[1]==s]; w and print(s,len(w),'pression : moteur',q(np.array([x[9] for x in w])),'| corrige',q(np.array([x[10] for x in w])))
            for c in OUVERTS:
                w=[x for x in h if x[2]==c]; u=[x[8] for x in z if x[1]=='tir' and x[2]==c]; e=np.array([x[10] for x in w]); print(f"  {c:10} pression corrigee {q(e)} marge95 x{np.quantile(np.exp(-e),.95):.2f} | vraies armes vitesse n={len(u)} {q(np.array(u))} biais {100*np.median(u) if u else 0:+.1f}")

    if sys.argv[1]=='ecrit':
        from donnees import poudre as cle_
        POUD=json.loads((R/'app/poing.json').read_text())['poudres']; NOM={p:{'hp38':'w231','solo1000':'solo1000'}.get(cle_(p),cle_(p)) for p in POUD}      # HP-38 et 231 : meme poudre selon Hodgdon
        F=cale(a+n); T=[x for x in a+n if x['pou'] in F['A']]; Z=reste(T,ecarts(T,F)[1]); E=[x for x in json.load(open(R/'banc/poing_essai.json'))['avec'] if x[1] in('hodgdon','reload-swiss','banc')]
        haut=lambda w:float(np.quantile(np.exp(-np.array([x[10] for x in w])),.95))-1; C={}; refus=[]
        for c in OUVERTS:
            ec=haut([x for x in E if x[2]==c])
            for p,k in NOM.items():
                w=[x for x in E if x[2]==c and x[3]==k]; o=[x for x in a if x['cal']==c and x['pou']==k]; b=len({(x['gr'],x['typ']) for x in o})
                if not w: continue
                h=haut(w); ty=float(np.median(np.abs([x[10] for x in w])))
                if k in BANNIES or (c,k) in FERMES or len(w)<8 or b<4 or h>.45 or ty>.15: refus.append((c,p,len(w),b,round(h,2),round(ty,2))); continue
                o+=[x for x in n if x['src']=='banc' and x['cal']==c and x['pou']==k]; ch=[x['m']/x['V0'] for x in o]; C[f'{c}|{p}']=dict(k=k,ep=round(max(.25,ec,h),2),n=len(o),balles=b,dens=[round(.9*min(ch),1),round(1.1*max(ch),1)],gr=[min(x['gr'] for x in o),max(x['gr'] for x in o)])      # .25 : ecart vu d'un laboratoire a l'autre
        G=dict(G=F['G'],ouverts={c:dict(cap=CAP[c],C=F['C'][c],ev=ev) for c,ev in zip(OUVERTS,(.09,.09,.12,.12,.22,.15))},vivacite=F['A'],Q=EN,couples=C,reste=Z)      # ev : couvre 9 vitesses sur 10, vraies armes et tables
        (R/'app/modele_poing.json').write_text(json.dumps(G,ensure_ascii=False,indent=1)); print(len(C),'couples ouverts',dict(collections.Counter(k.split('|')[0] for k in C)),f'{time.time()-t:.0f} s'); [print('  ouvert',k,v) for k,v in C.items()]; [print('  refuse',*r) for r in refus]
