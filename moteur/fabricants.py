"""Test sur les autres fabricants. G et volumes figes sur Reload Swiss ; seule la vivacite de chaque
poudre est calee, sur une moitie des calibres ; tout est juge sur l'autre moitie ou un autre fabricant."""
from calibrer import *
import collections
def prep(o,F):
    for x in o: x['V0']*=F['C'].get(x['cal'],1.)
    return [x for x in o if x['m']/1600<.62*x['V0']*F['G']['kv']]
def main():
    F=json.load(open(Path(__file__).parent/'parametres.json')); t=time.time(); D={s:prep(autres(s),F) for s in('vihtavuori','hodgdon','sierra','speer')}
    print({s:(len(o),len({x['cal'] for x in o}),len({x['pou'] for x in o})) for s,o in D.items()})
    cals=sorted({x['cal'] for o in D.values() for x in o}); random.Random(5).shuffle(cals); app=set(cals[::2]); AA={}
    def cale(o,nom):
        tr=[x for x in o if x['cal'] in app]; n=collections.Counter(x['pou'] for x in tr); tr=[x for x in tr if n[x['pou']]>=8]
        if len(tr)>2500: tr=random.Random(1).sample(tr,2500)
        f=ajuste(tr,G=F['G'],fixe=True,volcal=False); return dict(G=F['G'],A=f['A'],C={})
    for s in('vihtavuori','hodgdon'):
        f=cale(D[s],s); AA[s]=f; te=[x for x in D[s] if x['cal'] not in app and x['pou'] in f['A']]; e=ecarts(te,f)
        print(f'{s} : vivacite calee sur {len(app)} calibres, jugee sur les autres'); bilan('vitesse',e[0]); 
        if s=='hodgdon': bilan('pression',e[1]); print('   pression sous-estimee de plus de 15 % :',f"{100*np.mean(e[1][np.isfinite(e[1])]<-.15):.0f} %")
    al={**AA['vihtavuori']['A'],**AA['hodgdon']['A']}; f=dict(G=F['G'],A=al,C={})
    for s in('sierra','speer'):
        te=[x for x in D[s] if x['pou'] in al]; e=ecarts(te,f); print(f'{s} : aucun parametre cale sur ce fabricant'); bilan('vitesse, tous calibres',e[0]); m=np.array([x['cal'] not in app for x in te]); bilan('vitesse, calibres non vus',e[0][m])
        if s=='sierra':
            g=collections.defaultdict(list); [g[x['cal']].append(y) for x,y in zip(te,e[0])]; print('   biais par calibre :',{k:f'{100*np.median(v):+.0f}' for k,v in sorted(g.items(),key=lambda z:np.median(z[1]))})
    json.dump(al,open(Path(__file__).parent/'vivacites_autres.json','w'),indent=1); print({k:round(v) for k,v in sorted(al.items(),key=lambda z:-z[1])}); print(round(time.time()-t),'s')
if __name__=='__main__': main()
