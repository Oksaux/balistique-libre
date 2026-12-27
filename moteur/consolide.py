"""Recettes confirmees par plusieurs fabricants independants : le modele face a leur consensus.
Et comparaison a une regression statistique simple calee sur les memes donnees."""
from fabricants import *
F=json.load(open(Path(__file__).parent/'parametres.json')); al=json.load(open(Path(__file__).parent/'vivacites_autres.json')); f=dict(G=F['G'],A=al,C={})
D={s:[x for x in prep(autres(s),F) if x['pou'] in al] for s in('vihtavuori','hodgdon','sierra','speer')}
g=collections.defaultdict(lambda:collections.defaultdict(list))
for s,o in D.items():
    for x in o: g[x['cal'],x['pou'],round(x['M']/6.479891e-5)][s].append(x)
E=[];N=[];S2=[];cal=set()
for k,q in g.items():
    if len(q)<2: continue
    c={s:sorted((x['m'],x['v']*(1-.0121*(x['L']/.0254-22))) for x in o) for s,o in q.items()}   # ramene a 22 pouces de course
    lo=max(min(m for m,_ in y) for y in c.values()); hi=min(max(m for m,_ in y) for y in c.values())
    if hi<lo: continue
    m=(lo+hi)/2; w=[np.interp(m,*zip(*y)) for y in c.values()]; x=dict(next(iter(q.values()))[0]); x.update(m=m,L=22*.0254); E.append(x); N.append(np.exp(np.mean(np.log(w)))); S2.append(np.ptp(np.log(w))); cal.add(k[0])
r=predit(E,f); e=np.log(r['v']/np.array(N)); print(len(E),'recettes a 2 fabricants ou plus,',len(cal),'calibres'); bilan('modele / consensus',e); bilan('fabricants entre eux',np.array(S2))
ac=np.array(S2)<.02; bilan('modele, si fabricants a <2 %',e[ac])
# reference statistique : ln v = effets lineaires + poudre ; memes calibres d'apprentissage
cals=sorted({x['cal'] for o in {s:prep(autres(s),F) for s in D}.values() for x in o}); random.Random(5).shuffle(cals); app=set(cals[::2]); pou=sorted(al)
def H(o): 
    X=np.array([[1]+[np.log(x[k]) for k in('m','M','d','L','V0')] for x in o]); Z=np.zeros((len(o),len(pou))); Z[range(len(o)),[pou.index(x['pou']) for x in o]]=1; return np.hstack([X,Z])
tr=[x for s in('vihtavuori','hodgdon') for x in D[s] if x['cal'] in app]; h=H(tr); b=np.linalg.solve(h.T@h+1e-2*np.eye(h.shape[1]),h.T@np.log(tab(tr,'v')[0]))
te=[x for x in D['sierra'] if x['cal'] not in app]; print('Sierra, calibres non vus :'); bilan('modele physique',ecarts(te,f)[0]); bilan('regression statistique',H(te)@b-np.log(tab(te,'v')[0]))
