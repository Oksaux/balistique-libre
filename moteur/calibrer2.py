#!/usr/bin/env python3
"""Second reglage du moteur pour les carabines : parametres communs cales a la fois sur Reload Swiss, Hodgdon et des tirs publies ; vivacite et forme de combustion propres a chaque poudre.
Usage : calibrer2.py essai   (calibres jamais vus, 5 lots)      calibrer2.py ecrit   (-> moteur/parametres2.json, puis app/construire_modele.py et moteur/marges2.py)"""
import os; os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import sys,json,re,sqlite3,random,collections,time; from pathlib import Path; from multiprocessing import get_context
import numpy as np
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'moteur'),str(R/'app')]
import calibrer as K0; from moteur import simule; from donnees import *
SV,SP,SC,X7=K0.SV,K0.SP,K0.SC,K0.X7; STIR=.008      # ecart d'une vitesse a la droite de sa serie de tirs
BO=dict(K0.B,vk=(-1.,3.)); PR=dict(K0.PRI,vk=(0.,.5)); K=list(K0.K)+['vk']; FIXE=dict(chal=1.,nd=1.); SB=.5
def suspectes(c):
    """Pressions de depart Hodgdon qui semblent calculees (charge et pression toutes deux a 90 % du maximum), pour les poudres ou c'est systematique."""
    L=[dict(r) for r in c.execute("select * from charges where source like 'hodgdon%' and pression>0 and charge_g>0")]; G=collections.defaultdict(list)
    for r in L: G[tuple(r[k] for k in('calibre','poudre','balle_gr','balle_type','canon_mm','col_mm','page','pression_unite'))].append(r)
    S=[]; tot=collections.Counter(); sus=collections.Counter()
    for l in G.values():
        for r in(x for x in l if x['niveau']=='depart'):
            tot[r['poudre']]+=1; q=[x for x in l if x['niveau']=='max' and x['charge_g']>r['charge_g']]
            if not q: continue
            x=min(q,key=lambda x:x['id']-r['id'] if x['id']>r['id'] else 1e9); a,b=r['charge_g']/x['charge_g'],r['pression']/x['pression']
            if .88<a<.92 and abs(b/a-1)<.012: S.append(r); sus[r['poudre']]+=1
    return {r['id'] for r in S if sus[r['poudre']]>=.2*tot[r['poudre']]}
def tirs():
    """Tirs publies (base/tirs_presse.txt, base/tirs_publics.txt, prives) ; volume sans le facteur de calibre, vitesse ramenee a la bouche."""
    import calcul,valider_presse as VP; M=calcul.M; o=[]
    def aj(serie,cal,p,gr,q,canon,col,v):
        c=M['calibres'][cal]; r=calcul.SimpleNamespace(**calcul.epure(dict(calibre=cal,poudre=p,balle_gr=gr,charge_g=q*.06479891,canon_mm=canon*25.4,col_mm=col)))
        try: calcul.domaine(c,gr,col,None); k,_=calcul.geometrie(c,r)
        except calcul.Refus: return
        o.append(dict(serie=serie,src='ti',cal=cal,pou=poudre(p.replace(' (Hodgdon)','')),niv='',M=gr*calcul.GR,m=r.charge_g*1e-3,V0=(c['a']*gr*calcul.GR+c['b'])*k,d=c['d']*1e-3,L=(r.canon_mm-c['L3']+c['d'])*1e-3,Q=M['poudres'][p]['Q']*1e3,rho=1600.,v=v,P=np.nan))
    for x in VP.lit():
        m=VP.carnet.bouche(x['fps']*.3048,x['d'],*VP.S.bc_de(dict(balle_gr=x['gr']),M['calibres'][x['cal']]),15,0) if x['d'] else x['fps']*.3048
        aj(f"{x['src']}|{x['arme']}|{x['cal']}|{x['balle']}|{x['col']}|{x['p']}",x['cal'],x['p'],x['gr'],x['q'],x['canon'],round(x['col']*25.4,2),m)
    for l in (R/'base/tirs_publics.txt').read_text().splitlines():
        if not l or l[0]=='#': continue
        nom,cal,gr,pou,can,col,t,n,pts=l.split('|')
        for y in pts.split(): q,v=map(float,y.split(':')[:2]); aj('marr|'+nom,cal,pou,float(gr),q,float(can),M['calibres'][cal]['col'] if col=='-' else float(col)*25.4,v*.3048)
    return o
def donnees():
    c=sqlite3.connect(f"file:{R/'base/balistique.db'}?mode=ro",uri=True); c.row_factory=sqlite3.Row; mau=suspectes(c); F=json.load(open(R/'moteur/parametres.json'))
    rs=[dict(x,src='rs',pou='rs:'+x['pou']) for x in reload_swiss()]
    ho=[dict(x,src='ho',P=np.nan if x['id'] in mau else x['P']) for x in autres('hodgdon') if x['m']/1600<.62*x['V0']*F['C'].get(x['cal'],1.)*F['G']['kv'] and x['pou']!='trailboss']
    return rs,ho,[dict(x,src='vi') for x in autres('vihtavuori') if x['m']/1600<.7*x['V0']],tirs(),lovex()
QLO=dict(d=3700e3,s=3850e3)      # chaleur d'explosion, J/kg : poudres spheriques D073, tubulaires S
def lovex():
    """Lovex 2019 (base/lovex.csv, prive) : pression a la charge maximale seulement ; vitesse mesuree a 5 m, ramenee a la bouche (+0,5 %)."""
    import calcul,csv; M=calcul.M; o=[]
    for r in csv.DictReader(open(R/'base/lovex.csv')):
        c=M['calibres'][r['cal']]; gr=float(r['balle_g'])/.06479891; x=calcul.SimpleNamespace(**calcul.epure(dict(calibre=r['cal'],balle_gr=gr,col_mm=float(r['col_mm']))))
        try: k,_=calcul.geometrie(c,x)
        except calcul.Refus: k=1.
        o.append(dict(src='lo',cal=r['cal'],pou='lo:'+r['poudre'],niv=r['niveau'],M=gr*calcul.GR,m=float(r['charge_g'])*1e-3,V0=(c['a']*gr*calcul.GR+c['b'])*k,d=c['d']*1e-3,L=(float(r['canon_mm'])-c['L3']+c['d'])*1e-3,Q=QLO[r['poudre'][0].lower()],rho=1600.,v=float(r['v5_ms'])*1.005,P=float(r['bar'])*1e5 if r['bar'] else np.nan))
    return o
def ajuste(o,G=None,lC=None,it=14,pas=60):
    """Gauss-Newton amorti, residus de Huber. G donne : parametres communs et volumes figes, seules les poudres sont calees."""
    fixe=G is not None; pou=sorted({x['pou'] for x in o}); ip=np.array([pou.index(x['pou']) for x in o]); cal=sorted({x['cal'] for x in o}); ic=np.array([cal.index(x['cal']) for x in o])
    X=tab(o,*X7); v,P=[np.asarray(z,float) for z in tab(o,'v','P')]; aP=np.isfinite(P); P=np.where(aP,P,1.); av=np.isfinite(v); v=np.where(av,v,1.)
    mu,ech=np.array([PR[k] for k in K]).T; lo,hi=np.array([BO[k] for k in K]).T; g=np.array([(G or {}).get(k,PR[k][0]) for k in K],float); ib=K.index('b')
    n=len(o); np_=len(pou); ng=0 if fixe else len(K); nc=0 if fixe else len(cal); pr=5.; lA=np.full(np_,np.log(600.)); db=np.zeros(np_); lc=np.array([np.log((lC or {}).get(c,1.)) for c in cal])
    se=sorted({x['serie'] for x in o if 'serie' in x}); js=np.array([se.index(x['serie']) if 'serie' in x else -1 for x in o]); mt=js>=0; cn=np.bincount(js[mt],minlength=len(se)) if se else None
    def pese(e):      # serie de tirs : son niveau moyen, et la forme de sa montee en vitesse
        q=e/SV
        if se: mo=np.bincount(js[mt],weights=e[mt],minlength=len(se))/cn; q[mt]=mo[js[mt]]/SV/np.sqrt(cn[js[mt]])+(e[mt]-mo[js[mt]])/STIR
        return q
    def res(g,lA,db,lc):
        Y=list(X); Y[2]=X[2]*np.exp(lc[ic]); D=dict(zip(K,g),**FIXE); D['b']=np.clip(g[ib]+db[ip],-.9,12); r=simule(*Y,np.exp(lA[ip]),D,pas=pas,nmax=pas*12)
        return np.concatenate([pese(np.where(av,np.clip(np.log(np.where(r['sorti'],r['v'],100)/v),-2,2),0)),np.where(aP,np.log(r['pmax']/P),0)/SP])
    def cout(r,g,db,lc): a=np.abs(r); return np.where(a<2,.5*a*a,2*a-2).sum()+.5*pr*(((g-mu)/ech)**2).sum()+((lc/SC)**2).sum()+.5*((db/SB)**2).sum()
    r=res(g,lA,db,lc); c=cout(r,g,db,lc); lam=1e-2; stag=0; N=ng+2*np_+nc; iA,iB,iC=ng,ng+np_,ng+2*np_; dg=np.arange(N); T2=np.tile(np.arange(n),2); L=np.arange(2*n)
    for t in range(it):
        w=np.where(np.abs(r)<2,1,2/np.maximum(np.abs(r),1e-9)); J=np.zeros((2*n,N))
        for j in range(ng): e=np.zeros(len(K)); e[j]=.05*ech[j]*(1 if g[j]+.05*ech[j]<hi[j] else -1); J[:,j]=(res(g+e,lA,db,lc)-r)/(e[j]/ech[j])
        J[L,iA+ip[T2]]=(res(g,lA+.01,db,lc)-r)/.01; J[L,iB+ip[T2]]=(res(g,lA,db+.02,lc)-r)/.02
        if nc: J[L,iC+ic[T2]]=(res(g,lA,db,lc+.01)-r)/.01
        H=J.T@(w[:,None]*J); q=J.T@(w*r); z=dg[iB:iC]; H[z,z]+=1/SB**2; q[z]+=db/SB**2
        if ng: H[dg[:ng],dg[:ng]]+=pr; q[:ng]+=pr*(g-mu)/ech
        if nc: z=dg[iC:]; H[z,z]+=2/SC**2; q[z]+=2*lc/SC**2
        for _ in range(7):
            z=np.linalg.solve(H+lam*np.diag(np.diag(H)+1e-9),-q); g2=np.clip(g+z[:ng]*ech,lo,hi) if ng else g; l2=lA+np.clip(z[iA:iB],-.7,.7); b2=db+np.clip(z[iB:iC],-1,1); c2=lc+np.clip(z[iC:],-.1,.1) if nc else lc; r2=res(g2,l2,b2,c2); k2=cout(r2,g2,b2,c2)
            if k2<c: break
            lam*=4
        else: break
        stag=stag+1 if c-k2<5e-4*c else 0; g,lA,db,lc,r,c=g2,l2,b2,c2,r2,k2; lam=max(lam/4,1e-7)
        if stag>=2: break
    return dict(G=dict(zip(K,g.tolist())),A=dict(zip(pou,np.exp(lA).tolist())),b=dict(zip(pou,db.tolist())),C=dict(zip(cal,np.exp(lc).tolist())) if nc else dict(lC or {}))
def ecarts(o,F,pas=100):
    X=tab(o,*X7); X[2]=X[2]*np.array([F['C'].get(x['cal'],1.) for x in o]); D=dict(F['G'],**FIXE); D['b']=np.clip(D['b']+np.array([F['b'].get(x['pou'],0.) for x in o]),-.9,12)
    r=simule(*X,np.array([F['A'][x['pou']] for x in o]),D,pas=pas,nmax=pas*12); v,P=[np.asarray(z,float) for z in tab(o,'v','P')]; return np.log(np.where(r['sorti'],r['v'],np.nan)/v),np.log(r['pmax']/P)
def cale(rs,ho,vi,ti,lo=(),nh=4000,nv=2500):
    n=collections.Counter(x['pou'] for x in ho+vi); ho,vi,ti=[[x for x in l if n[x['pou']]>=8] for l in(ho,vi,ti)]; e=lambda l,n,g:random.Random(g).sample(l,min(n,len(l)))
    F=ajuste(rs+list(lo)+e(ho,2000,1)+ti); H=ajuste(e(ho,nh,2)+e(vi,nv,3)+ti,G=F['G'],lC=F['C'])
    return dict(G=F['G'],C=F['C'],**{c:{**{p:x for p,x in F[c].items() if p[:3] in('rs:','lo:')},**H[c]} for c in 'Ab'})
def lot(f): F=cale(*[[x for x in l if PLI[x['cal']]!=f] for l in D],nh=2400,nv=1500); I=[i for i,x in enumerate(T) if PLI[x['cal']]==f and x['pou'] in F['A']]; return I,ecarts([T[i] for i in I],F)
if __name__=='__main__':
    D=donnees(); T=sum(D,[]); t=time.time(); print({k:len(l) for k,l in zip(('reload swiss','hodgdon','vihtavuori','tirs','lovex'),D)})
    if sys.argv[1:]==['essai']:
        riches=[c for c,_ in collections.Counter(x['cal'] for x in D[3]).most_common()]; cals=sorted({x['cal'] for x in T}); random.Random(77).shuffle(cals); PLI={c:i%5 for i,c in enumerate(riches+[c for c in cals if c not in riches])}; E=np.full((2,len(T)),np.nan)
        with get_context('fork').Pool(5) as p:
            for I,e in p.map(lot,range(5)): E[0,I],E[1,I]=e
        for s,nom in(('rs','Reload Swiss'),('ho','Hodgdon'),('vi','Vihtavuori'),('ti','tirs publies'),('lo','Lovex'),('rs ho vi','toutes les tables')):
            m=np.array([x['src'] in s for x in T]); v,p=[z[m][np.isfinite(z[m])] for z in E]; f=lambda z:f'biais {100*np.median(z):+.1f} typique {100*np.median(abs(z)):.1f} 9 sur 10 {100*np.quantile(abs(z),.9):.1f}'
            print(f'{nom:14} vitesse {f(v)}'+(f' | pression {f(p)} | plus de 15 % trop basse {100*np.mean(p<-.15):.0f} %' if len(p) else ''))
    elif sys.argv[1:]==['ecrit']: json.dump(F:=cale(*D),open(R/'moteur/parametres2.json','w'),indent=1); print({k:round(v,4) for k,v in F['G'].items()})
    else: sys.exit(__doc__)
    print(round(time.time()-t),'s')
