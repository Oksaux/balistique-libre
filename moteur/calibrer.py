"""Calage : parametres communs + vivacite A par poudre + volume effectif par calibre.
usage : calibrer.py          cale, valide (validation croisee) et ecrit parametres.json"""
import os; os.environ.setdefault('OMP_NUM_THREADS','1'); os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import sys,json,time,random,numpy as np
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); from moteur import *; from donnees import *
B=dict(alpha=(.5,2.),b=(-.5,8),c=(.7,20),g=(1.18,1.32),h0=(.02,.35),p0=(50e5,800e5),pf=(0,250e5),kv=(.9,1.3)); K=list(B)
PRI=dict(alpha=(1.,.3),b=(1.5,2),c=(3,3),g=(1.24,.02),h0=(.12,.05),p0=(300e5,150e5),pf=(60e5,50e5),kv=(1.05,.06))
SV,SP,SC=.02,.08,.05   # incertitudes visees : vitesse, pression ; dispersion a priori du volume par calibre
X7=('M','m','V0','d','L','Q','rho')
def ajuste(o,it=40,G=None,lA=None,fixe=False,pas=60,volcal=True):
    pou=sorted({x['pou'] for x in o}); ip=np.array([pou.index(x['pou']) for x in o]); cal=sorted({x['cal'] for x in o}); ic=np.array([cal.index(x['cal']) for x in o])
    X=tab(o,*X7); v,P=tab(o,'v','P'); aP=np.isfinite(P); P=np.where(aP,P,1.); av=np.isfinite(v); v=np.where(av,v,1.)      # vitesse ou pression absente : ne compte pas
    mu,ech=np.array([PRI[k] for k in K]).T; lo,hi=np.array([B[k] for k in K]).T; g=np.array([(G or {k:PRI[k][0] for k in K})[k] for k in K],float)
    lA=np.array([(lA or {}).get(p,np.log(600.)) for p in pou]); lc=np.zeros(len(cal)); n=len(o); ng=0 if fixe else len(K); nc=len(cal) if volcal else 0; np_=len(pou); pr=5. 
    def res(g,lA,lc):
        Y=list(X); Y[2]=X[2]*np.exp(lc[ic]); r=simule(*Y,np.exp(lA[ip]),dict(zip(K,g)),pas=pas,nmax=pas*12)
        return np.concatenate([np.where(av,np.clip(np.log(np.where(r['sorti'],r['v'],100)/v),-2,2),0)/SV,np.where(aP,np.log(r['pmax']/P),0)/SP])
    def cout(r,g,lc): a=np.abs(r); return np.where(a<2,.5*a*a,2*a-2).sum()+.5*pr*(((g-mu)/ech)**2).sum()+.5*((lc/SC)**2).sum()*2
    r=res(g,lA,lc); c=cout(r,g,lc); lam=1e-2; stag=0
    for t in range(it):
        w=np.where(np.abs(r)<2,1,2/np.maximum(np.abs(r),1e-9)); J=np.zeros((2*n,ng+np_+nc))
        for j in range(ng):
            e=np.zeros(len(K)); e[j]=.05*ech[j]*(1 if g[j]+.05*ech[j]<hi[j] else -1); J[:,j]=(res(g+e,lA,lc)-r)/(e[j]/ech[j])
        D=(res(g,lA+.01,lc)-r)/.01
        for k in range(np_): s=np.tile(ip==k,2); J[s,ng+k]=D[s]
        if nc:
            D=(res(g,lA,lc+.01)-r)/.01
            for k in range(nc): s=np.tile(ic==k,2); J[s,ng+np_+k]=D[s]
        H=J.T@(w[:,None]*J); q=J.T@(w*r); u=np.arange(H.shape[0])
        if ng: H[u[:ng],u[:ng]]+=pr; q[:ng]+=pr*(g-mu)/ech
        if nc: H[u[-nc:],u[-nc:]]+=2/SC**2; q[-nc:]+=2*lc/SC**2
        for _ in range(7):
            s=np.linalg.solve(H+lam*np.diag(np.diag(H)+1e-9),-q); g2=np.clip(g+s[:ng]*ech,lo,hi) if ng else g; l2=lA+np.clip(s[ng:ng+np_],-.7,.7); c2=lc+np.clip(s[ng+np_:],-.1,.1) if nc else lc
            r2=res(g2,l2,c2); k2=cout(r2,g2,c2)
            if k2<c: break
            lam*=4
        else: break
        stag=stag+1 if c-k2<2e-4*c else 0; g,lA,lc,r,c=g2,l2,c2,r2,k2; lam=max(lam/4,1e-7)
        if stag>=2: break
    return dict(G=dict(zip(K,g.tolist())),A=dict(zip(pou,np.exp(lA).tolist())),C=dict(zip(cal,np.exp(lc).tolist())),cout=c,it=t+1)
def predit(o,F,**k):
    X=tab(o,*X7); X[2]=X[2]*np.array([F['C'].get(x['cal'],1.) for x in o]); return simule(*X,np.array([F['A'][x['pou']] for x in o]),F['G'],**({'pas':100,'nmax':1200}|k))
def ecarts(o,F):
    r=predit(o,F); v,P=tab(o,'v','P'); return np.log(r['v']/v),np.log(r['pmax']/P)
def bilan(nom,x):
    x=x[np.isfinite(x)]; a=np.abs(x); print(f"  {nom:34} biais {100*np.median(x):+5.1f} %  |ecart| median {100*np.median(a):4.1f} %  90e centile {100*np.quantile(a,.9):4.1f} %  n={len(x)}")
def _pli(a):
    tr,te=a; F=ajuste(tr); te=[x for x in te if x['pou'] in F['A']]; return ecarts(te,F)
def croise(o,cle_,k=8):
    g=sorted({cle_(x) for x in o},key=str); random.Random(3).shuffle(g); n={y:i%k for i,y in enumerate(g)}
    with Pool(k) as p: R=p.map(_pli,[([x for x in o if n[cle_(x)]!=i],[x for x in o if n[cle_(x)]==i]) for i in range(k)])
    return [np.concatenate(z) for z in zip(*R)]
if __name__=='__main__':
    o=reload_swiss(); t=time.time(); F=ajuste(o); print(len(o),'points ; ajustement',round(time.time()-t,1),'s,',F['it'],'iterations'); print({k:round(v,4 if v<100 else 0) for k,v in F['G'].items()}); print({k:round(v) for k,v in F['A'].items()}); C=sorted(F['C'].items(),key=lambda z:z[1]); print('volumes extremes',[(k,round(v,2)) for k,v in C[:5]+C[-5:]])
    json.dump(F,open(Path(__file__).parent/'parametres.json','w'),indent=1)
    e=ecarts(o,F); print('CALAGE'); bilan('vitesse',e[0]); bilan('pression',e[1])
