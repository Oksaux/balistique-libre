#!/usr/bin/env python3
"""Le modele face aux essais publies par des testeurs soigneux (base/tirs_presse.txt, prive) : canon, longueur, charge et vitesse connus. Aucun n'a servi au calage.
Usage : .venv/bin/python moteur/valider_presse.py [detail]"""
import os,sys,tempfile,collections; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
R=Path(__file__).resolve().parent.parent; os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',SANS_COMPTE='1',ARMES_DB=tempfile.mkdtemp()+'/x.db'); os.environ.pop('FABRICANTS_DB',None); sys.path[:0]=[str(R/'app'),str(R/'moteur')]
import numpy as np, serveur as S, carnet, calcul
P=S.M['poudres']
def poudre(n):
    k=[p for p in(n+' (Hodgdon)','Vihtavuori '+n) if p in P]
    if len(k)!=1: sys.exit('poudre inconnue : '+n)
    return k[0]
def lit():
    A=None; L=[]
    for l in open(R/'base/tirs_presse.txt'):
        l=l.strip()
        if not l or l[0]=='#': continue
        c=[x.strip() for x in l.lstrip('@ ').split('|')]
        if l[0]=='@': A=c; continue
        for t in c[3].split(): q,v=t.split(':'); L.append(dict(src=A[0],arme=A[1],cal=A[2],canon=float(A[3]),d=float(A[4]),gr=float(c[0].split()[0]),balle=c[0],col=float(c[1]),p=poudre(c[2]),q=float(q),fps=float(v)))
    return L
def un(x):
    try: z=S.noyau(S.Recette(calibre=x['cal'],poudre=x['p'],balle_gr=x['gr'],charge_g=x['q']*.06479891,canon_mm=x['canon']*25.4,col_mm=round(x['col']*25.4,2)))
    except calcul.Refus as e: return dict(x,refus=str(e))
    m=carnet.bouche(x['fps']*.3048,x['d'],*S.bc_de(dict(balle_gr=x['gr']),S.M['calibres'][x['cal']]),15,0) if x['d'] else x['fps']*.3048
    return dict(x,m=m,v=z['v'],ev=z['ev'],e=100*(m/z['v']-1))
if __name__=='__main__':
    L=lit()
    with ProcessPoolExecutor(6) as X: Z=list(X.map(un,L,chunksize=8))
    ref=[z for z in Z if 'refus' in z]; Z=[z for z in Z if 'refus' not in z]
    print(len(L),'charges,',len(Z),'calculees,',len(ref),'refusees'); print('  refus :',collections.Counter((r['cal'],r['refus'][:60]) for r in ref))
    def bilan(t,cle,mini=1):
        G=collections.defaultdict(list)
        for z in Z: G[cle(z)].append(z)
        print('\n'+t)
        for k,v in sorted(G.items()):
            if len(v)>=mini: a=np.array([z['e'] for z in v]); print(f"  {k[:46]:46} {len(v):3} moyen {a.mean():+5.1f} typique {np.median(abs(a)):4.1f} [{a.min():+5.1f} ; {a.max():+5.1f}] dedans {sum(abs(z['e'])/100<=z['ev'] for z in v)}/{len(v)}")
    bilan('ENSEMBLE',lambda z:'tout'); bilan('CALIBRE',lambda z:z['cal']); bilan('CALIBRE ET TESTEUR',lambda z:z['cal']+' '+z['src']+' '+z['arme'])
    bilan('CALIBRE ET POUDRE',lambda z:z['cal']+' '+z['p'],3)
    bilan('POUDRE ET TESTEUR',lambda z:z['p'].replace(' (Hodgdon)','')[:20]+' / '+z['cal']+' / '+z['src'])
    bilan('CALIBRE ET BALLE',lambda z:z['cal']+' %03d gr'%(10*(z['gr']//10)),3)
    if 'detail' in sys.argv:
        for z in Z: print(f"{z['cal']:12} {z['balle'][:22]:22} {z['p'][:14]:14} {z['q']:5} L{z['col']:.3f} {z['m']:.0f}/{z['v']:.0f} {z['e']:+.1f} marge {100*z['ev']:.0f}{'' if abs(z['e'])/100<=z['ev'] else ' HORS'}")
