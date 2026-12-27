"""Carnet de tir : statistiques d'une serie, accord entre utilisateurs, recalage de la vitesse calculee sur les mesures.
Ecart d = ln(vitesse mesuree a la bouche / vitesse calculee). L'erreur du modele est supposee proche pour des charges proches
(processus gaussien) ; les series d'une meme personne partagent la meme erreur de chronographe et d'arme."""
import math
import numpy as np
from vol import vol
CHRONO=dict(radar=.003,magnetique=.007,optique=.01,autre=.01)   # erreurs relatives supposees, non mesurees
COMMUN=.012      # ecart d'une arme a l'autre + reglage du chronographe, commun a toutes les series d'une personne (suppose)
PORTEE=dict(gr=.12,charge=.12,canon=.25)      # ecart relatif au-dela duquel une mesure n'apprend presque plus rien
def stats(V):
    n=len(V); m=sum(V)/n; return dict(n=n,moy=m,et=math.sqrt(sum((v-m)**2 for v in V)/(n-1)) if n>1 else None,etendue=max(V)-min(V))
def bouche(v,dist,bc,loi,temp,alt):
    '''Vitesse a la bouche a partir de la vitesse moyenne lue a dist metres.'''
    if not dist: return v
    v0=v
    for _ in range(6): x,W=vol([v0],bc,loi,max(2,math.ceil(dist)+1),temp,alt,.5); v0+=v-float(np.interp(dist,x,W[:,0]))
    return v0
def bruit(s,chrono,temp):
    '''Variance propre a une serie. Ecart-type d'un tir : au moins 1 % si moins de 5 tirs.'''
    et=(s['et'] or 0)/s['moy']
    if s['n']<5: et=max(et,.01)
    return et**2/s['n']+CHRONO[chrono]**2+(.008 if temp is None else .0008*abs(temp-20))**2
def proche(a,b): return math.exp(-.5*sum((math.log(a[k]/b[k])/p)**2 for k,p in PORTEE.items())) if (a['calibre'],a['poudre'])==(b['calibre'],b['poudre']) else 0.
def aberrante(r): return abs(r['d'])>max(3*r['sm'],.25)
def accord(r,refs):
    '''Compare une serie aux series proches des AUTRES utilisateurs : seule, confirmee, desaccord ou aberrante.'''
    if aberrante(r): return dict(statut='aberrante',autres=0)
    oui,non=set(),set()
    for o in refs:
        if o['u']==r['u'] or aberrante(o) or proche(r,o)<.6: continue
        s=math.sqrt(r['s2']+o['s2']+2*COMMUN**2+2*(1-proche(r,o))*r['sm']**2); (oui if abs(r['d']-o['d'])<=2*s else non).add(o['u'])
    non-=oui; return dict(statut='desaccord' if len(non)>=max(1,len(oui)) else 'confirmee' if oui else 'seule',autres=len(oui or non))
def accords(L,refs):
    '''accord() pour toute une liste, en regroupant par calibre et poudre. Memes resultats, beaucoup moins de calcul.'''
    G={}; o=[]
    for r in refs:
        if not aberrante(r): G.setdefault((r['calibre'],r['poudre']),[]).append(r)
    N={k:(np.log([[r[c] for c in PORTEE] for r in g])/np.array(list(PORTEE.values())),*(np.array([r[c] for r in g]) for c in('u','d','s2'))) for k,g in G.items()}
    for r in L:
        g=N.get((r['calibre'],r['poudre']))
        if aberrante(r) or g is None: o.append(dict(statut='aberrante' if aberrante(r) else 'seule',autres=0)); continue
        X,u,d,s2=g; p=np.exp(-.5*((X-np.log([r[c] for c in PORTEE])/np.array(list(PORTEE.values())))**2).sum(1)); ok=(u!=r['u'])&(p>=.6)
        s=np.sqrt(r['s2']+s2+2*COMMUN**2+2*(1-p)*r['sm']**2); bon=abs(r['d']-d)<=2*s; oui=set(u[ok&bon].tolist()); non=set(u[ok&~bon].tolist())-oui
        o.append(dict(statut='desaccord' if len(non)>=max(1,len(oui)) else 'confirmee' if oui else 'seule',autres=len(oui or non)))
    return o
VOISINS,PAR_PERSONNE=40,8      # au-dela, une serie de plus n'apprend plus rien et une personne seule ne doit pas noyer les autres
def recale(c,refs,sm):
    '''Ecart attendu pour la charge c : (moyenne, ecart-type, series, personnes), ou None si aucune mesure proche.'''
    L=[(r,proche(c,r)) for r in refs if not aberrante(r)]; L=[(r,p) for r,p in L if p>.1]
    if not L: return None
    L.sort(key=lambda x:-x[1]); vus={}; K_=[]
    for r,p in L:
        vus[r['u']]=vus.get(r['u'],0)+1
        if vus[r['u']]<=PAR_PERSONNE: K_.append((r,p))
    L=K_[:VOISINS]
    n=len(L); K=np.array([[sm**2*proche(a,b)+(COMMUN**2 if a['u']==b['u'] else 0) for b,_ in L] for a,_ in L]); D=np.array([r['d'] for r,_ in L]); k=sm**2*np.array([p for _,p in L]); N=np.array([r['s2'] for r,_ in L])
    for i,(a,_) in enumerate(L):      # series proches qui se contredisent : on leur fait moins confiance
        N[i]+=max([max(0,abs(a['d']-b['d'])-2*math.sqrt(a['s2']+b['s2']+2*COMMUN**2+2*(1-proche(a,b))*sm**2))**2 for b,_ in L])
    w=np.linalg.solve(K+np.diag(N),k); return float(w@D),math.sqrt(max(0.,sm**2-float(w@k))+COMMUN**2),n,len({r['u'] for r,_ in L})
