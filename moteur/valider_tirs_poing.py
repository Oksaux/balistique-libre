#!/usr/bin/env python3
"""Moteur armes de poing face aux essais publies avec de vraies armes (base/tirs_poing.txt, prive). Aucun n'a servi au calage. Vitesse seulement : ces essais n'ont pas de pression.
usage : .venv/bin/python moteur/valider_tirs_poing.py DOSSIER_DE_POING2"""
import sys; sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else 'banc')
from poing2 import *
import valider_poing as W, pickle
VOL={k:v for k,v in W.NOMS.values()}
def lit(connues):
    A=None; o=[]; inc=set()
    for l in open(R/'base/tirs_poing.txt'):
        l=l.strip()
        if not l or l[0]=='#': continue
        c=[x.strip() for x in l.lstrip('@ ').split('|')]
        if l[0]=='@': A=c; continue
        gr,typ=c[0].split(' ',1); gr=float(gr); q=POING[A[2]]; p=re.sub(r'[^a-z0-9]','',c[2].lower()); p={'w231':'w231','target':'imrtarget' if 'imrtarget' in connues else 'target'}.get(p,p)
        p=next((k for k in(p,'win'+p[1:],'winchester'+p[1:],p.replace('w','winchester'),'imr'+p) if k in connues),p)
        if p not in connues: inc.add(c[2]); continue
        ln=vieille(q,gr,typ); enf=ln+q['L3']-float(c[1])*25.4
        if not .05*ln<enf<ln*1.05: enf=min(max(enf,.15*ln),ln)
        for t in c[3].split():
            g,v=map(float,t.split(':')); o.append(dict(id=len(o),src=A[1],cal=A[2],pou=p,niv='',M=gr*6.479891e-5,m=g*6.479891e-5,V0=(VOL[A[2]]*64.79891-math.pi/4*q['d']**2*enf)*1e-9,d=q['d']*1e-3,L=(float(A[3])*25.4-q['L3']+enf)*1e-3,Q=EN.get(p,3850e3),rho=1600.,v=v*.3048,P=1e8,pmax=q['pmax'],typ=typ,enf=enf/ln))
    print('poudres sans equivalent :',inc or 'aucune'); return o
if __name__=='__main__':
    tr=charge(); EN={x['pou']:x['Q'] for x in tr}; FC=R/'banc/reglage_poing.pkl'; F=pickle.loads(FC.read_bytes()) if FC.exists() else cale(tr,0); FC.write_bytes(pickle.dumps(F)); a=lit(set(F['A'])); tr=[x for x in tr if x['pou'] in F['A']]
    et=ecarts(tr,F); ea=ecarts(a,F); e0=ea[0]; e1=ea[0]-ridge(tr,et[0],a); cal=np.array([x['cal'] for x in a]); couples={(x['cal'],x['pou']) for x in tr}
    print(len(a),'charges mesurees ; jamais dans la base Hodgdon (calibre x poudre) :',sum((x['cal'],x['pou']) not in couples for x in a)); print('vitesse : ecart calcul/mesure ; biais, typique, 9 sur 10, pire')
    for n,e in(('moteur seul',e0),('avec correction',e1)):
        print(n)
        for k in ['TOUS']+sorted(set(cal)):
            y=100*(np.exp(e if k=='TOUS' else e[cal==k])-1); print(f"   {k:11} n={len(y):4} biais {np.median(y):+5.1f} %  typique {np.median(abs(y)):4.1f} %  9/10 {np.quantile(abs(y),.9):4.1f} %  pire {y[np.argmax(abs(y))]:+5.1f} %")
    # biais de l'arme retire : ce qui reste est l'erreur du modele
    print('apres retrait du decalage propre a chaque arme')
    for k in sorted(set(cal)): y=e1[cal==k]; y=100*(np.exp(y-np.median(y))-1); print(f"   {k:11} typique {np.median(abs(y)):4.1f} %  9/10 {np.quantile(abs(y),.9):4.1f} %")
    print('plus gros ecarts :'); [print(f"   {100*(math.exp(e1[i])-1):+5.1f} %",a[i]['cal'],a[i]['typ'],round(a[i]['M']/6.479891e-5),a[i]['pou'],round(a[i]['m']/6.479891e-5,2)) for i in np.argsort(-abs(e1))[:8]]
