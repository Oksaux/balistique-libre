"""Analyse d'un escalier de charge apres le tir : ce que les mesures montrent, et ce que le hasard suffit a expliquer.
Constat seulement : ne classe pas les paliers et ne propose jamais de charge.
Hypotheses : tirs independants, dispersion gaussienne, un seul groupement par palier. Seuil : 5 %."""
import json,math
from functools import lru_cache
import numpy as np
SEUIL,TIRAGES=.05,8000
def _beta(a,b,x):
    '''Fonction beta incomplete regularisee (fraction continue de Lentz).'''
    if x<=0: return 0.
    if x>=1: return 1.
    if x>(a+1)/(a+b+2): return 1-_beta(b,a,1-x)
    c,d=1.,1/(1-(a+b)*x/(a+1) or 1e-300); h=d
    for m in range(1,500):
        for t in(m*(b-m)*x/((a+2*m-1)*(a+2*m)),-(a+m)*(a+b+m)*x/((a+2*m)*(a+2*m+1))):
            d=1/(1+t*d or 1e-300); c=1+t/c or 1e-300; h*=c*d
        if abs(c*d-1)<1e-13: break
    return h*math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log1p(-x))/a
def p_fisher(f,k,n): return _beta(n/2,k/2,n/(n+k*f))
def _gamma(a,x):
    '''Fonction gamma incomplete regularisee (serie).'''
    if x<=0: return 0.
    t=s=1/a; i=a
    while t>s*1e-14: i+=1; t*=x/i; s+=t
    return s*math.exp(a*math.log(x)-x-math.lgamma(a))
def _cherche(g,b):
    '''Zero d'une fonction croissante sur [0, b].'''
    a=0.
    while g(b)<0: b*=2
    for _ in range(80): m=(a+b)/2; a,b=(m,b) if g(m)<0 else (a,m)
    return (a+b)/2
@lru_cache(400)
def t95(n): return _cherche(lambda t:.05-p_fisher(t*t,1,n),4.)
@lru_cache(400)
def _chi2(p,n): return _cherche(lambda x:_gamma(n/2,x/2)-p,n+4.)
def intervalle_et(et,n):
    '''Intervalle a 95 % de l'ecart-type vrai, a partir de n tirs.'''
    return et*math.sqrt((n-1)/_chi2(.975,n-1)),et*math.sqrt((n-1)/_chi2(.025,n-1))
def _bartlett(S2,d): return d.sum()*np.log((S2*d).sum(-1)/d.sum())-(d*np.log(S2)).sum(-1)
@lru_cache(300)
def p_regularite(L):
    '''L : ((tirs, ecart-type), ...). Chance d'obtenir au moins autant de differences avec des paliers tous aussi reguliers.'''
    d=np.array([n-1. for n,_ in L]); T=_bartlett(np.random.default_rng(1).chisquare(d,(TIRAGES,len(d)))/d,d)
    return float((T>=_bartlett(np.array([e*e for _,e in L]),d)).mean())
@lru_cache(300)
def p_groupement(L):
    '''L : ((tirs, surface), ...). La surface attendue augmente avec le nombre de tirs : elle est ramenee a ce nombre avant de comparer.'''
    g=np.random.default_rng(2); A={}; X=[]
    for n,_ in L:
        z=g.standard_normal((TIRAGES,2,n)); a=np.ptp(z,axis=2).prod(1); A.setdefault(n,a.mean()); X.append(a/A[n])
    X=np.log(np.array(X)); o=[math.log(s/A[n]) for n,s in L]
    return float((np.ptp(X,axis=0)>=max(o)-min(o)).mean())
def analyse(P):
    '''P : paliers tires, dict(i, q, v0, n, et, haut, grp, cible, temp) ; v0 a la bouche, haut = haut de la marge attendue. Une cle absente du resultat = pas assez de tirs pour conclure.'''
    o={}; P=sorted(P,key=lambda x:x['q']); r=next((x['i'] for x in P if x['v0']>x['haut']),None)
    if r: o['rapide']=r
    q,v,n=(np.array([float(x[k]) for x in P]) for k in('q','v0','n')); N,k=int(n.sum()),len(P)
    if len(set(q.tolist()))>=3:
        qm,vm=(n*q).sum()/N,(n*v).sum()/N; sx=(n*(q-qm)**2).sum(); b=(n*(q-qm)*(v-vm)).sum()/sx; e=v-vm-b*(q-qm)
        se=float((n*e*e).sum()); sp=sum((x['n']-1)*x['et']**2 for x in P if x['n']>1); m=t95(N-2)*math.sqrt((se+sp)/(N-2)/sx)
        o['gain']=dict(v=round(b/100,2),bas=round((b-m)/100,2),haut=round((b+m)/100,2))
        if N-k>=3 and sp>0:      # ecart de chaque palier a la droite tracee par les autres : un palier en bout d'escalier tire la droite vers lui. Avec 3 paliers, impossible de dire lequel est en cause
            l=n*(1/N+(q-qm)**2/sx); a=1-l; j=int(np.argmax(np.abs(e)*np.sqrt(n/np.maximum(a,1e-9))*(a>1e-6))); p=p_fisher(se/(k-2)/(sp/(N-k)),k-2,N-k); o['droite']=dict(net=p<SEUIL,p=round(p,3),palier=P[j]['i'] if k>3 else None,ecart=round(float(e[j]/a[j]),1),pire=round(float(np.abs(e).max()),1))
    L=tuple((x['n'],x['et']) for x in P if x['n']>=3 and x['et'])
    if len(L)>=2: p=p_regularite(L); o['regularite']=dict(net=p<SEUIL,p=round(p,3))
    L=tuple((x['n'],x['grp']/x['cible']**2) for x in P if 3<=x['n'] and x['grp'] and x['cible'])
    if len(L)>=2: p=p_groupement(L); o['groupement']=dict(net=p<SEUIL,p=round(p,3))
    T=[x['temp'] for x in P if x['temp'] is not None]
    if T and max(T)-min(T)>=10: o['temp']=round(max(T)-min(T))
    return o
def escaliers(p):
    '''Series d'un plan qui ne different que par la charge : [[numeros]]. Un plan « escalier » en est toujours un ; sinon il faut 3 charges.'''
    if p.get('escalier'): return [list(range(len(p['series'])))]
    G={}
    for i,s in enumerate(p['series']):
        f=s['fige']; G.setdefault(json.dumps([s['arme_id'],{k:v for k,v in f['recette'].items() if k!='charge_g'},[f.get(k) for k in('balle_nom','etui','amorce','serti')]],sort_keys=True),[]).append(i)
    return [L for L in G.values() if len({p['series'][i]['fige']['recette']['charge_g'] for i in L})>=3]
def du_plan(p):
    o=[]
    for L in escaliers(p):
        P=[]
        for i in L:
            s=p['series'][i]; t=s['fait']
            if t: P.append(dict(i=i+1,q=s['fige']['recette']['charge_g'],v0=t['v0'],n=t['n'],et=t['et'],haut=(s['resume'].get('mesures') or s['resume'])['v_max'],grp=t['grp_cm2'],cible=t['cible_m'],temp=t['temp']))
        o.append(dict(series=L,**analyse(P)) if P else dict(series=L))
    return o
