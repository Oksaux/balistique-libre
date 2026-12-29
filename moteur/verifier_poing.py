#!/usr/bin/env python3
"""Le calcul du site (app/calcul.py) sur toutes les charges publiees des couples ouverts : justesse, alertes, refus. Ces charges ont servi au calage : la validation est dans calibrer_poing.py essai."""
from calibrer_poing import *
sys.path.insert(0,str(R/'app')); import calcul as K
if __name__=='__main__':
    a=refait(charge()); D={}
    for k,q_ in K.MP['couples'].items(): D.setdefault((k.split('|')[0],q_['k']),k.split('|')[1])
    o=[x for x in a if (x['cal'],x['pou']) in D]; B=[dict(calibre=x['cal'],poudre=D[x['cal'],x['pou']],balle_gr=x['gr'],charge_g=x['m']*1e3,canon_mm=sqlite3.connect(R/'base/balistique.db').execute('select canon_mm from charges where id=?',(x['id'],)).fetchone()[0],col_mm=x['col'],struct='' if x['st']=='chemisee' else x['st']) for x in o]
    G=collections.defaultdict(list); ref=collections.Counter()
    for x,b in zip(o,B):
        try: z=K.noyau(K.SimpleNamespace(**K.epure(b)))
        except K.Refus as e: ref[e.detail[:70]]+=1; continue
        P=x['P']/1e5; G[x['cal']].append((z['P']/P-1,z['v']/x['v']-1,P>z['P']*(1+z['ep']),z['P']*(1+z['ep'])>x['pmax'],z['P']*(1-z['ep'])>K.SURPRESSION*x['pmax'],x['niv']=='max',P>x['pmax']))
    print('refus',dict(ref)); print('calibre : pression typ, 9/10 | vitesse typ, 9/10 | reel au-dessus de la valeur haute | alerte sur maxi, sur depart | maxi reellement au-dessus de la C.I.P. | saisie bloquee')
    for c,z in G.items(): z=np.array(z,float); m=z[:,5]==1; print(f"  {c:10} {len(z):4} | {100*np.median(abs(z[:,0])):4.1f} {100*np.quantile(abs(z[:,0]),.9):4.1f} | {100*np.median(abs(z[:,1])):4.1f} {100*np.quantile(abs(z[:,1]),.9):4.1f} | {100*z[:,2].mean():4.1f} % | {100*z[m,3].mean():3.0f} % {100*z[~m,3].mean():3.0f} % | {100*z[m,6].mean():3.0f} % | {100*z[:,4].mean():.1f} %")
