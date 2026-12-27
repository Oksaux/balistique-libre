#!/usr/bin/env python3
"""La longueur de balle, le culot et l'enfoncement ameliorent-ils les predictions ? Test sur Hodgdon (pression) et Vihtavuori (vitesse)."""
import json,re,sys,sqlite3,collections,numpy as np; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'moteur')); from donnees import *; from moteur import simule
M=json.load(open(R/'app/modele.json')); B=[b for b in json.load(open(R/'app/balles.json')) if b['l']]; gr=6.479891e-5; F=M['G']; C=M['calibres']
X=np.log([b['gr']/b['d']**3 for b in B]); cf=np.polyfit(X,np.log([b['l']/b['d'] for b in B]),1); print('loi longueur : l/d = %.3f (gr/d3)^%.3f, dispersion %.3f'%(np.exp(cf[1]),cf[0],np.std(np.log([b['l']/b['d'] for b in B])-np.polyval(cf,X))))
lref=lambda g,d:d*np.exp(np.polyval(cf,np.log(g/d**3)))
vide=lambda d:np.pi/4*d*d*.78*d-np.pi*.78*d/12*(d*d+d*d*.83+(d*.83)**2)
FAB={'NOS':'Nosler','NOSLER':'Nosler','BERGER':'Berger','BERG':'Berger','BER':'Berger','SIE':'Sierra','HDY':'Hornady','HORNADY':'Hornady'}
P=M['poudres']; al={**json.load(open(R/'moteur/vivacites_autres.json'))}
Q={poudre(n):p for n,p in P.items()}
c=sqlite3.connect(R/'base/balistique.db'); c.row_factory=sqlite3.Row; O=[]
for r in c.execute("select * from charges where (source like 'hodg%' or source like 'viht%') and balle_type is not null and canon_mm>=500 and col_mm is not null"):
    k=cle(r['calibre']); q=Q.get(poudre(r['poudre']))
    if k not in C or not q or not C[k]['col'] or not r['vitesse_ms']: continue
    v=C[k]; T=r['balle_type'].upper(); f=next((FAB[w] for w in re.findall(r'[A-Z]+',T) if w in FAB),None) or (r['balle_fab'] if r['balle_fab'] in('Nosler','Berger') else None)
    if not f: continue
    L=[b for b in B if b['fab'].startswith(f) and abs(b['gr']-r['balle_gr'])<.3 and abs(b['d']-v['d'])<.05]
    if not L: continue
    l=np.median([b['l'] for b in L]); g=r['balle_gr']
    if not v['gmin']<=g<=v['gmax']: continue
    plat=bool(re.search(r'\bFB\b|PART|\bRN\b',T)); O.append((r['source'][:4],k,g,r['charge_g'],r['canon_mm'],r['col_mm'],l,plat,q,r['vitesse_ms'],r['pression']*.0689476 if r['pression_unite']=='PSI' and r['pression'] else np.nan))
print(collections.Counter(o[0] for o in O))
d=np.array([C[o[1]]['d'] for o in O]); g=np.array([o[2] for o in O]); col=np.array([o[5] for o in O]); l=np.array([o[6] for o in O]); pl=np.array([o[7] for o in O])
V0=np.array([C[o[1]]['a']*o[2]*gr+C[o[1]]['b'] for o in O]); cr=np.array([C[o[1]]['col'] for o in O]); Cc=np.array([C[o[1]]['C'] for o in O]); L3=np.array([C[o[1]]['L3'] for o in O]); s=np.pi/4*d*d; lr=lref(g,d)
var={'actuel (sans geometrie)':V0*0+1,'longueur de cartouche':1+s*(col-cr)*1e-9/V0,'cartouche + longueur balle':1+s*((col-cr)-(l-lr))*1e-9/V0,'cartouche + balle + culot':1+(s*((col-cr)-(l-lr))-vide(d)*pl)*1e-9/V0}
v=np.array([o[9] for o in O]); p=np.array([o[10] for o in O]); src=np.array([o[0] for o in O]); cg=np.array([o[1]+'|%g'%0 for o in O]); pd=np.array([id(o[8]) for o in O])
print('rapport de volume geometrique p5-p95',np.percentile(var['cartouche + balle + culot'],[5,50,95]).round(3))
for n,f in var.items():
    e=simule(g*gr,np.array([o[3] for o in O])*1e-3,V0*Cc*f,d*1e-3,(np.array([o[4] for o in O])-L3+d)*1e-3,np.array([o[8]['Q'] for o in O])*1e3,1600.,np.array([o[8]['A'] for o in O]),F)
    rv=np.log(e['v']/v); rp=np.log(e['pmax']/1e5/p); a=np.isfinite(rp); t=[]
    # dispersion entre balles, a calibre et poudre identiques : retire les biais propres au calibre et a la poudre
    for r_,m in((rv,np.isfinite(rv)),(rp,a)):
        gp=collections.defaultdict(list)
        for i in np.where(m)[0]: gp[cg[i],pd[i]].append(r_[i])
        t.append(np.sqrt(np.mean(np.concatenate([np.array(x)-np.mean(x) for x in gp.values() if len(x)>=4])**2)))
    print('%-28s vitesse med|e| %.2f%% disp %.2f%% | pression med|e| %.1f%% disp %.1f%% (n=%d/%d)'%(n,100*np.median(abs(rv)),100*t[0],100*np.median(abs(rp[a])),100*t[1],len(rv),a.sum()))
# pente : 1 = l'effet calcule est reel, 0 = invisible dans les donnees. Intra calibre/poudre, reechantillonnage par calibre
f0=var['actuel (sans geometrie)']; run=lambda f:simule(g*gr,np.array([o[3] for o in O])*1e-3,V0*Cc*f,d*1e-3,(np.array([o[4] for o in O])-L3+d)*1e-3,np.array([o[8]['Q'] for o in O])*1e3,1600.,np.array([o[8]['A'] for o in O]),F)
E0=run(f0); cal=np.array([o[1] for o in O]); lg=np.log(g)
comp={'cartouche':1+s*(col-cr)*1e-9/V0,'longueur balle':1-s*(l-lr)*1e-9/V0,'culot plat':1-vide(d)*pl*1e-9/V0,'tout':var['cartouche + balle + culot']}
rng=np.random.default_rng(0)
for nom,m,y0,key in(('pression',np.isfinite(p),np.log(p/(E0['pmax']/1e5)),'pmax'),('vitesse',v>0,np.log(v/E0['v']),'v')):
    for cn,f in comp.items():
        x=np.log(run(f)[key]/E0[key]); G={}
        for i in np.where(m)[0]: G.setdefault((cal[i],pd[i]),[]).append(i)
        A={}
        for (k,_),ix in G.items():
            if len(ix)<5: continue
            ix=np.array(ix); Z=np.c_[np.ones(len(ix)),lg[ix],np.log([O[i][3] for i in ix])]
            if len(ix)<=Z.shape[1]+1: continue
            rs=lambda w:w-Z@np.linalg.lstsq(Z,w,rcond=None)[0]
            a,b=rs(x[ix]),rs(y0[ix]); A.setdefault(k,[]).append((a@b,a@a))
        T=np.array([np.sum(w,axis=0) for w in A.values()]); bs=[(lambda q:q[0]/q[1])(T[rng.integers(0,len(T),len(T))].sum(0)) for _ in range(1000)]
        print('%-9s %-15s pente %.2f  [%.2f ; %.2f]  effet typique %.1f%%'%(nom,cn,T[:,0].sum()/T[:,1].sum(),*np.percentile(bs,[5,95]),100*np.std(x[m])))
