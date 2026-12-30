"""Moteur de balistique interieure 0D (parametres globalises), vectorise sur N recettes.

Equations (litterature classique, aucun code ni parametre de GRT) :
  combustion   dz/dt = A.(p/p_ref)^alpha.phi(z),  phi = (1+b.z).(1-z^c)     (Vieille + facteur de forme)
  etat         p.(V0 + S.x - m(1-z)/rho - eta.m.z) = (g-1).E_gaz            (Nobel-Abel)
  energie      E_gaz = E_amorce + m.z.Q.(1-h) - (1/2)(phi_f.M + m/3)v^2 - travail resistant   (Resal)
  mouvement    (M + m/3) dv/dt = S.(p - p_res),  p_res = pf + (p0-pf).exp(-x/d)
  Lagrange     p_culasse = p.(1+m/2M)/(1+m/3M)
Second reglage (moteur/calibrer2.py), options eteintes par defaut ; chaque valeur de G peut etre un tableau, une par recette :
  vk    volume ajoute derriere la balle, en calibres de longueur de canon
  nd    frottement et prise de rayures en (d/7,8 mm)^-nd : une petite balle frotte plus par rapport a sa section
  chal  0 : chaleur perdue en bloc (h) ; 1 : perdue au fil du tir, selon la pression, la surface et la temperature des gaz
Unites SI. Outil d'etude : NE FIXE PAS une charge maximale."""
import numpy as np
PREF=1e8; RG=340.; TPAROI=700.; KCHAL=3.3024968296092565      # gaz J/kg/K, paroi K, echelle de la perte de chaleur (h0=.12 : meme perte moyenne que l'ancienne formule)
# valeurs initiales ; ajustees par calibrer.py
G0=dict(alpha=.9,b=1.0,c=3.0,g=1.24,h0=.12,p0=250e5,pf=60e5,kv=1.05)
def simule(M,m,V0,d,L,Q,rho,A,G,trace=False,eta=1e-3,pas=260,nmax=2600):
    """M balle kg, m poudre kg, V0 volume sous la balle m3, d diametre m, L course m, Q J/kg, A 1/s."""
    M,m,V0,d,L,Q,rho,A=np.broadcast_arrays(*[np.asarray(x,float) for x in(M,m,V0,d,L,Q,rho,A)])
    g={k:np.asarray(v,float) for k,v in G.items()}; S=np.pi/4*d**2*.98; V=V0*g['kv']+S*d*g.get('vk',0.); fr=(d/7.8e-3)**(-g.get('nd',0.)); ch=g.get('chal',0.); chaud=bool(np.any(ch))
    h=np.clip(g['h0']*(m/3e-3)**(-1/3),0,.6); Qe=Q*(1-h*(1-ch)); Eam=100e5*np.maximum(V-m/rho,.05*V)/(g['g']-1)
    lag=(1+m/(2*M))/(1+m/(3*M)); me=M+m/3
    vr=np.sqrt(.6*Q*m/me); dt=L/vr/pas
    def etat(z,x,W,v):
        vol=np.maximum(V+S*x-m*(1-z)/rho-eta*m*z,.02*V)
        return np.maximum((g['g']-1)*(Eam+m*z*Qe-.5*me*v*v-W)/vol,1e5)
    def f(z,x,v,W):
        z=np.clip(z,0,1); p=etat(z,x,W,v)
        res=fr*(g['pf']+(g['p0']-g['pf'])*np.exp(-x/d)); a=S*(p-res)/me
        a=np.where((x<=0)&(a<0),0,a)
        q=0.
        if chaud:
            mg=m*z+Eam*(g['g']-1)/(RG*2800.); T=np.clip(p*np.maximum(V+S*x-m*(1-z)/rho-eta*m*z,.02*V)/(mg*RG),300.,4000.)
            q=ch*g['h0']/.12*KCHAL*p*(6.1*V**(2/3)+np.pi*d*x)*np.maximum(1-TPAROI/T,0)
        return A*(p/PREF)**g['alpha']*(1+g['b']*z)*np.maximum(1-z**g['c'],0),v,a,S*res*v+q,p
    z=np.full(M.shape,1e-3); x=np.zeros(M.shape); v=np.zeros(M.shape); W=np.zeros(M.shape)
    pm=np.zeros(M.shape); vb=np.full(M.shape,np.nan); zb=np.full(M.shape,np.nan); pb=np.full(M.shape,np.nan); fini=np.zeros(M.shape,bool); T=[]
    for i in range(nmax):
        a=f(z,x,v,W); b=f(*(s+dt/2*k for s,k in zip((z,x,v,W),a))); c=f(*(s+dt/2*k for s,k in zip((z,x,v,W),b))); e=f(*(s+dt*k for s,k in zip((z,x,v,W),c)))
        n=[s+dt/6*(q+2*r+2*t+u) for s,q,r,t,u in zip((z,x,v,W),a,b,c,e)]
        n[0]=np.clip(n[0],0,1); n[2]=np.maximum(n[2],0)
        pm=np.where(fini,pm,np.maximum(pm,a[4]))
        s=(~fini)&(n[1]>=L)
        if s.any():
            w=np.where(s,(L-x)/np.where(n[1]>x,n[1]-x,1),0); vb=np.where(s,v+w*(n[2]-v),vb); zb=np.where(s,n[0],zb); pb=np.where(s,a[4],pb); fini|=s
        if trace: T.append((i*dt.copy(),x.copy(),v.copy(),a[4]*lag,z.copy()))
        z,x,v,W=n
        if fini.all(): break
    r=dict(v=vb,pmax=pm*lag,z=zb,p_bouche=pb,sorti=fini)
    if trace: r['trace']=[np.array(t) for t in zip(*T)]
    return r
