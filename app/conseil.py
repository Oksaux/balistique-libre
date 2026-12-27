"""Developpement de charge : classe balles et poudres selon l'arme, la distance et l'usage, puis prepare les paliers a partir de la table du fabricant.
Charge indicative seulement (calcul.conseil). Les paliers ne sortent jamais des bornes que le tireur a lues dans la table."""
import json,math,re,threading; from functools import lru_cache; from pathlib import Path
import numpy as np
from types import SimpleNamespace
from calcul import M,Refus,MASSIVE86,VERIF86,verifie86,longueur_ref
from vol import vol,air
import repartition as R_
SUB=json.loads((Path(__file__).resolve().parent/'subsonique.json').read_text())
COUPLES=json.loads((Path(__file__).resolve().parent/'couples.json').read_text())
MATCH=re.compile(r'match|target|rdf|a.?tip|custom competition|fullbore|fmj|aeromatch|otm|tmk|smk|palma',re.I); LEGERE=re.compile(r'varm|v.?max|eld.?vt|ntx|blitz|hornet|bthp|fmj|plinker',re.I)
SON=330.; un=threading.Lock()
def stab(gr,d,l,pas,v):
    D=d/25.4; n=l/d; t=pas/d; return 30*gr/(t*t*D**3*n*(1+n*n))*(max(v/.3048,1120)/2800)**(1/3)
def bc_(b,c): return (b['g7'],'G7') if b['g7'] else (b['g1'] or b['gr']/7000/(c['d']/25.4)**2/(.52 if b['culot']=='fuyant' else .63),'G1')
def arrivee(v,bc,loi,dist):
    '''Vitesse (m/s) a la distance, derive (cm) pour 10 km/h de vent de travers, Mach.'''
    x,V=vol(v,bc,loi,dist,pas=dist/max(10,round(dist/5))); V=V[:,0]; t=float(np.sum(2/(V[1:]+V[:-1]))*(x[1]-x[0])); return float(V[-1]),(t-dist/v)*10/3.6*100,float(V[-1])/air()[0]
def marque(p): return p.split()[-1] if p.endswith(')') else p.split()[0]
def rang(L):
    a,b=min(L),max(L); return [(x-a)/(b-a) if b>a else 1. for x in L]
def balles(cal,catalogue,usage,pas):
    '''Balles possibles : diametre, masse, usage, stabilite avec ce pas.'''
    c=M['calibres'][cal]; o=[]; limite=[]
    for b in catalogue:
        n=b['nom']
        if not c['gmin']<=b['gr']<=c['gmax'] or not -.05<=b['d']-c['d']<=.03 or 'Seconds' in n: continue
        if usage=='chasse' and (MATCH.search(n) or LEGERE.search(n) or b['pointe']=='blindee'): continue
        if usage=='subsonique' and (b['gr']<LOURDE[cal] if cal in LOURDE else not any(.95*x[2]<=b['gr']<=1.05*x[3] for x in SUB[cal].values())): continue
        l=b['l'] or longueur_ref(c,b['gr']); sg=stab(b['gr'],c['d'],l,pas,300 if usage=='subsonique' else 950 if c['d']<6 else 800)
        if b['pas'] and pas>b['pas']*1.01: continue
        if sg>=(1.3 if b['l'] else 1.5): o.append(dict(b,sg=sg))
        elif sg>=1 and usage!='subsonique': limite.append(dict(b,sg=sg))
    if not o: o=sorted(limite,key=lambda b:-b['sg'])[:12]      # rayure lente (.22 Hornet, .222...) : les plus stables, avec avertissement
    if usage=='precision' and sum(bool(MATCH.search(b['nom'])) for b in o)>=3: o=[b for b in o if MATCH.search(b['nom'])]
    return o
LOURDE={'300blk':185,'86blk':280}      # subsonique : modele verifie a ces vitesses, balles lourdes
def lent(cal): return cal in LOURDE or cal in SUB
def vise(x): return [x[0],x[1],max(SON/(1+x[1]),250/(1-x[1]))]      # rester subsonique, mais d'abord sortir du canon
def recette(cal,canon,b,p,mag):
    '''Longueur de cartouche : celle de reference, raccourcie pour une balle courte (au moins 0,7 calibre dans l'etui) ou un petit chargeur.'''
    c=M['calibres'][cal]; l=b['l'] or longueur_ref(c,b['gr']); return dict(calibre=cal,poudre=p,balle_gr=b['gr'],canon_mm=canon,col_mm=round(min(c['col'],c['cip']['col_max'],mag or 999,l+c['L3']-.7*c['d']),1),balle_mm=b['l'],culot=b['culot'] if b['culot'] in('fuyant','gradin','plat','creux') else '')
def propose(arme,catalogue,usage,dist,poudre=None,balle=None):
    cal=arme['calibre']; c=M['calibres'][cal]
    if c.get('poing'): raise Refus("Pas de suggestion pour les calibres d'arme de poing : l'outil n'y calcule ni pression ni vitesse.")
    sub=SUB.get(cal) if usage=='subsonique' else None
    if usage=='subsonique' and not lent(cal): raise Refus("Pas de subsonique dans ce calibre : aucune table publiée ne permet de vérifier le calcul, et une charge trop faible peut laisser la balle dans le canon.")
    couples=COUPLES.get(cal,{})
    if sub: couples={p:x[2:] for p,x in sub.items()}
    if not couples: raise Refus("Aucune table de fabricant connue pour ce calibre : l'outil ne propose rien, car tu ne pourrais pas vérifier.")
    if poudre and poudre not in couples: raise Refus('Aucune table de fabricant connue pour cette poudre dans ce calibre.')
    B=balles(cal,[b for b in catalogue if not balle or b['id']==balle],'' if balle else usage,arme['pas_mm'])
    if not B: raise Refus('Aucune balle du catalogue ne convient à cette arme et à cet usage : vérifie aussi le pas de rayure.')
    va=lambda b,p:.95*couples[p][0]<=b['gr']<=1.05*couples[p][1]      # masse de la balle elle-meme, pas seulement de la masse type
    B=[b for b in B if any(va(b,p) for p in couples if not poudre or p==poudre)]
    if not B: raise Refus('Aucune poudre ne convient avec ces choix.')
    # 1. masses types : quelle poudre va avec quelle masse
    m=sorted({b['gr'] for b in B}); T=sorted({m[round(i*(len(m)-1)/min(5,len(m)-1 or 1))] for i in range(min(6,len(m)))}); K=[(g,p) for g in T for p,(a,z) in couples.items() if (not poudre or p==poudre) and .95*a<=g<=1.05*z]
    vmax=SON if usage=='subsonique' else None; cas=lambda b,p:dict(recette(cal,arme['canon_mm'],b,p,arme.get('mag_mm')),**({'sub':vise(sub[p])} if sub else {})); bon=lambda z:z and (z[5] is None or z[5]>=75 or vmax) and z[1]*(1-z[3])>=(243 if sub else 250) and (vmax or z[1]>=400)
    fait=[(g,p,z) for (g,p),z in zip(K,R_.conseil([cas(dict(gr=g,l=None,culot=''),p) for g,p in K],vmax)) if bon(z)]
    if not fait: raise Refus('Aucune poudre ne convient avec ces choix.')
    top={}
    for g in T:
        l=[(p,z) for q,p,z in fait if q==g]
        if not l: continue
        vm=max(z[1] for _,z in l); l=[x for x in l if vmax or x[1][1]>=.85*vm]      # pas de charge reduite deguisee
        plein=[1-min(1,abs((z[5] or 75)-95)/40) for _,z in l]; brule=[z[6] for _,z in l]; vit=rang([z[1] for _,z in l]); eco=rang([-z[0] for _,z in l])
        w=dict(precision=(.45,.2,.35,0),chasse=(.25,.2,.55,0),loisir=(.3,.3,0,.4),subsonique=(.4,.6,0,0))[usage]; o=[l[i] for i in sorted(range(len(l)),key=lambda i:-(w[0]*plein[i]+w[1]*brule[i]+w[2]*vit[i]+w[3]*eco[i]))]; vus=set()
        d=[x for x in o if (f:=marque(x[0])) not in vus and not vus.add(f)]; top[g]=(d+[x for x in o if x not in d])[:3]      # d'abord une poudre par marque
    if not top: raise Refus('Aucune poudre ne convient avec ces choix.')
    # 2. balles : vol jusqu'a la distance, avec la vitesse de la masse la plus proche
    C=[]
    for b in B:
        if not(G:=[q for q in top if any(va(b,p) for p,_ in top[q])]): continue
        g=min(G,key=lambda q:abs(q-b['gr'])); v=top[g][0][1][1]*math.sqrt(g/b['gr']) if not vmax else top[g][0][1][1]; vd,dr,ma=arrivee(v,*bc_(b,c),dist)
        if not vmax and ma<1.05: continue
        C.append((b,g,.5*b['gr']*6.479891e-5*vd*vd,dr))
    if not C: raise Refus('À cette distance, aucune balle ne reste au-dessus de la vitesse du son : rapproche la cible ou change de calibre.')
    en=rang([x[2] for x in C]); de=rang([-x[3] for x in C]); re_=rang([-x[0]['gr'] for x in C]); ma_=[bool(MATCH.search(x[0]['nom'])) for x in C]; sur=[bool(x[0]['l'])+bool(x[0]['g1'] or x[0]['g7']) for x in C]
    w=dict(precision=(0,.6,0,.3),chasse=(.6,.3,0,0),loisir=(0,.2,.7,0),subsonique=(.6,.1,0,0))[usage]; S=[w[0]*en[i]+w[1]*de[i]+w[2]*re_[i]+w[3]*ma_[i]+.1*sur[i]+.15*(x_[0]['sg']>=1.5)-.1*('communauté' in x_[0]['fab']) for i,x_ in enumerate(C)]
    choix=[]; fab={}
    for i in sorted(range(len(C)),key=lambda i:-S[i]):      # variete : ecart de masse ou autre fabricant
        b=C[i][0]
        if any(abs(b['gr']-x[0]['gr'])<.03*b['gr'] and b['fab']==x[0]['fab'] for x in choix) or fab.get(b['fab'],0)>=2: continue
        choix.append(C[i]); fab[b['fab']]=fab.get(b['fab'],0)+1
        if len(choix)==4: break
    # 3. calcul exact de chaque couple retenu
    K=[(b,p) for b,g,*_ in choix for p in [p for p,_ in top[g] if va(b,p)][:2 if len(choix)>1 else 3]]; Q=[cas(b,p) for b,p in K]; o=[]
    for (b,p),q,z in zip(K,Q,R_.conseil(Q,vmax)):
        if not bon(z): continue
        ch,v,P,ev,ep,re__,zb=z; bc,loi=bc_(b,c); vd,dr,ma=arrivee(v,bc,loi,dist); e=lambda x:.5*b['gr']*6.479891e-5*x*x
        if not vmax and ma<1.05: continue
        al=["Subsonique : une charge trop faible peut laisser la balle dans le canon. Vérifie qu'il est dégagé après chaque tir."] if vmax else []
        if sub and v*(1+ev)>SON: al.append('Vitesse mal connue : certains tirs peuvent dépasser la vitesse du son. Viser plus bas risquerait de laisser une balle dans le canon.')
        if vmax and re__ and re__<50: al.append("Étui à moitié vide : une double charge peut y tenir et détruire l'arme. Contrôle chaque étui avant de poser la balle.")
        if b['sg']<1.3: al.append(f"Stabilité faible selon la formule (Sg {b['sg']:.2f}) : vérifie sur cible que les trous sont bien ronds, et ne tire pas avec un silencieux.".replace('.',',',1))
        elif b['sg']<1.5: al.append(f"Stabilité limite avec ce pas de rayure (Sg {b['sg']:.2f}, 1,5 conseillé).".replace('.',',',1))
        if not vmax and ma<1.2: al.append(f"Proche de la vitesse du son à {dist} m (Mach {ma:.2f}) : la précision peut s'y dégrader.".replace('.',',',1))
        if (tr:=v/arme['pas_mm']*6e4)>350000: al.append(f"Rotation très élevée ({round(tr,-3):.0f} tours/min) avec ce pas : une balle chemisée peut se désintégrer en vol. Vérifie que son fabricant l'accepte.")
        if cal=='86blk': al.append(VERIF86 if verifie86(SimpleNamespace(balle_gr=b['gr'],poudre=p),v) else '8.6 Blackout : très peu de pressions mesurées pour contrôler le calcul. Sois encore plus prudent.')
        if cal=='86blk' and v<420 and b.get('struct')!='chemisee': al.append(MASSIVE86)
        if usage=='chasse' and e(arrivee(v,bc,loi,100)[0])<1000: al.append("Moins de 1 000 J à 100 m : vérifie le minimum légal pour ton gibier.")
        o.append(dict(balle=dict(id=b['id'],fab=b['fab'],nom=b['nom'],gr=b['gr'],estimee=not b['l'],bc_estime=not(b['g1'] or b['g7'])),poudre=p,col_mm=q['col_mm'],charge_g=ch,v=round(v),v_min=round(v*(1-ev)),v_max=round(v*(1+ev)),p=round(P,-1),p_max=round(P*(1+ep),-1),pmax=c['pmax'],norme=c['cip'].get('norme','C.I.P.'),remplissage=re__ and round(re__),brulee=round(100*zb),sg=round(b['sg'],2),dist=dist,vd=round(vd),mach=round(ma,2),e=round(e(vd)),derive=round(dr,1),alertes=al))
    if not o: raise Refus('Aucune combinaison ne convient avec ces choix.')
    return o
def escalier(depart,fin,n):
    '''n charges du depart de la table jusqu'a la charge visee, atteinte exactement ; au centigramme entre les deux.'''
    L=paliers(depart,fin,n); return [q for q in L[:-1] if q<fin-.004]+[round(fin,3)] if L else [round(fin,3)]
def paliers(depart,maxi,n): 
    '''Charges de n paliers, au centigramme, jamais hors de [depart, maxi].'''
    a,b=math.ceil(round(depart*100,6)),math.floor(round(maxi*100,6)); return [x/100 for x in sorted({round(a+(b-a)*i/(n-1)) for i in range(n)})] if b>=a else []
