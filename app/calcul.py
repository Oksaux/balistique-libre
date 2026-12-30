"""Calcul pur de balistique interieure : aucune base, aucun utilisateur. Execute par le serveur ou par un ouvrier distant (outils/ouvrier.py)."""
import hashlib,json,math,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
ICI=Path(__file__).resolve().parent
for _p in(ICI,ICI.parent/'moteur'):
    if str(_p) not in sys.path: sys.path.insert(0,str(_p))
import moteur
from moteur import simule
M=json.loads((ICI/'modele.json').read_text()); GR=6.479891e-5
# Calibres d'arme de poing : fiches C.I.P. (outils/cip_poing.py). Calcul a l'essai pour les couples calibre-poudre de modele_poing.json seulement (moteur/calibrer_poing.py)
POING=json.loads((ICI/'poing.json').read_text()); M['calibres'].update(POING['calibres'])
MP=json.loads(p.read_text()) if (p:=ICI/'modele_poing.json').exists() else dict(G=M['G'],ouverts={},couples={})
# Second reglage des carabines (moteur/calibrer2.py). Les charges lentes, le .300 BLK et le 8.6 Blackout gardent le premier, verifie en subsonique ; passage progressif entre les deux
M2=M.get('v2'); LENT=(750.,1200.)      # vitesse ideale (toute l'energie dans la balle), m/s
def part_v2(cal,pou,M_,m,Q):
    if not M2 or cal in M2['exclus'] or cal not in M2['C'] or pou not in M2['A']: return 0.
    return min(1.,max(0.,(math.sqrt(2*m*Q/(M_+m/3))-LENT[0])/(LENT[1]-LENT[0])))
def melange(cal,pou,w,A,C,fv):
    '''(vivacite, facteur de volume, correction de vitesse, parametres du moteur) pour une part w du second reglage.'''
    G=M['G']
    if not w: return A,C,fv,G
    a,b=M2['A'][pou]; G2={**M2['G'],'b':max(-.9,min(12.,M2['G']['b']+b))}; i=f'{cal}|{pou}'; mel=lambda x,y:x+w*(y-x)
    return math.exp(mel(math.log(A),math.log(a*M2['vivacite_locale'].get(i,1.)))),mel(C,M2['C'][cal]),mel(fv,M2['vitesse_locale'].get(i,1.)),{k:mel(G.get(k,0.),v) for k,v in G2.items()}
def poudres_poing(k): return [x.split('|',1)[1] for x in MP['couples'] if x.split('|',1)[0]==k]
SANS_CALCUL="Pas de calcul de pression ni de vitesse pour ce calibre d'arme de poing : suis la table du fabricant de ta poudre."
SANS_POUDRE="Pas de calcul avec cette poudre dans ce calibre d'arme de poing : pas assez de pressions mesurées pour le vérifier. Suis la table du fabricant de ta poudre."
CANON_POING=(60,330)
CARABINE_POING={('44mag','a7'):510,('44mag','a9'):510}      # vitesses Sierra en canon de 406 mm : 1,5 % d'ecart typique (30/12/2026)
CANON_MIN=dict(fusil=180,poing=40)
VERSION=hashlib.sha256(b''.join(Path(p).read_bytes() for p in(moteur.__file__,__file__,ICI/'modele.json',ICI/'poing.json',ICI/'modele_poing.json') if Path(p).exists())).hexdigest()[:16]
CHAMPS=('calibre','poudre','balle_gr','charge_g','canon_mm','col_mm','balle_mm','culot','cul_mm','cul_petit_mm','etui_gr','etui_mm','struct')   # seules donnees transmises
class Refus(Exception):
    def __init__(self,detail): super().__init__(detail); self.detail=detail
def epure(r): return {k:r.get(k) if k not in('culot','struct') else r.get(k) or '' for k in CHAMPS}
def cle(r): return json.dumps(epure(r),sort_keys=True)
def nz(c,s): return s.replace('C.I.P.',(c.get('cip') or {}).get('norme','C.I.P.'))      # calibre sans fiche C.I.P. : norme SAAMI
def domaine(c,gr,col,lb):
    if c.get('poing'):
        if not .85*c['gmin']<=gr<=1.15*c['gmax']: raise Refus(f"Masse de balle inhabituelle pour ce calibre (de {c['gmin']} à {c['gmax']} gr en général). Vérifie l'unité.")
        if col and not c['L3']-.5<=col<=c['cotes']['L6']+2: raise Refus(f"Longueur de cartouche invraisemblable pour ce calibre (étui {c['L3']} mm, maximum C.I.P. {c['cotes']['L6']} mm).")
        if lb and not .6<=lb/c['d']<=3.5: raise Refus('Longueur de balle invraisemblable pour ce calibre.')
        return
    if not .85*c['gmin']<=gr<=1.15*c['gmax']: raise Refus(f"Balle hors du domaine du modèle pour ce calibre ({c['gmin']} à {c['gmax']} gr).")
    if col and c['col'] and abs(col-c['col'])>8: raise Refus(f"Longueur de cartouche trop éloignée de la référence ({c['col']} mm).")
    if lb and not 1.5<=lb/c['d']<=8: raise Refus('Longueur de balle invraisemblable pour ce calibre.')
def vide_culot(D,culot,h=None,b=None):
    '''Volume (mm3) rendu a la poudre par un culot fuyant ; nul pour un culot plat ou creux (cavite inconnue).'''
    if culot in('plat','creux'): return 0.,0.
    h=h or M['geo']['cul']*D; b=min(b or M['geo']['cul_d']*D,D); return math.pi/4*D*D*h-math.pi*h/12*(D*D+D*b+b*b),h
def longueur_ref(c,gr,struct=''):
    '''Longueur de balle de reference (mm) : loi statistique (ecart-type 2,2 mm) et longueur deduite du volume de calage (etui connu a 4 % pres), ponderees par leur precision.'''
    if c.get('poing'): ro,f=(8.9,1.3) if struct=='mono' else (10.7,1.24); return f*gr*64.79891/(ro*math.pi/4*c['d']**2)      # noyau de plomb ou cuivre massif, pointe comprise ; meme formule que moteur/calibrer_poing.py
    D=c['d']; S=math.pi/4*D*D; loi=D*M['geo']['k']*(gr/D**3)**M['geo']['n']; cap=c['etui_gr']*64.79891
    imp=(cap-(c['a']*gr*GR+c['b'])*1e9+vide_culot(D,'')[0])/S-c['L3']+c['col']; a,b=1/2.2**2,1/(.04*cap/S)**2
    return (a*loi+b*imp)/(a+b)
def volume(c,gr,col=None,l=None,culot='',cul=None,cul_d=None,etui_gr=None,etui_mm=None):
    '''Volume libre geometrique (mm3) et enfoncement (mm).'''
    D=c['d']; l=l or longueur_ref(c,gr); enf=l+(etui_mm or c['L3'])-(col or c['col']); vd,h=vide_culot(D,culot,cul,cul_d)
    if enf<=0: raise Refus("Avec ces longueurs, la balle ne touche pas l'étui : vérifie la longueur de cartouche, de balle et d'étui.")
    if enf>=l: raise Refus("Avec ces longueurs, la balle disparaît dans l'étui : vérifie les cotes.")
    if h>=l: raise Refus('Le culot ne peut pas être plus long que la balle.')
    return (etui_gr or c['etui_gr'])*64.79891-math.pi/4*D*D*enf+vd*min(1,enf/h if h else 1),enf
def geometrie(c,r):
    if not c['col'] or not c['etui_gr']: return 1.,None
    if r.etui_gr and not .7<r.etui_gr/c['etui_gr']<1.3: raise Refus(f"Volume d'étui invraisemblable pour ce calibre (référence : {c['etui_gr']} grains d'eau).")
    if r.etui_mm and abs(r.etui_mm-c['L3'])>2: raise Refus(nz(c,f"Longueur d'étui trop éloignée du maximum C.I.P. ({c['L3']} mm)."))
    if r.cul_petit_mm and r.cul_petit_mm>=c['d']: raise Refus('Le petit bout du culot doit être plus fin que la balle.')
    ref,_=volume(c,r.balle_gr); V,enf=volume(c,r.balle_gr,r.col_mm,r.balle_mm,r.culot,r.cul_mm,r.cul_petit_mm,r.etui_gr,r.etui_mm); k=V/ref
    if not .55<k<1.6: raise Refus("Le volume libre calculé est invraisemblable : vérifie les cotes de la balle et de l'étui.")
    return k,dict(balle_mm=round(r.balle_mm or longueur_ref(c,r.balle_gr),1),enfoncement=round(enf,1),libre_gr=round(V/64.79891,1),libre_cm3=round(V/1000,3),ecart=round(100*(k-1),1),etui_gr=r.etui_gr or c['etui_gr'],etui_src='saisi' if r.etui_gr else c['etui_src'],longueur_estimee=not r.balle_mm,culot_suppose=not r.culot)
# Charge rapportee au volume libre (g/cm3) : 8 000 recettes publiees vont de 0,19 a 1,33 (moteur/valider_saisie.py)
DENSITE=(.15,1.4); SURPRESSION=1.25      # et la pression basse calculee y atteint au plus 1,18 fois le maximum
def saisie_absurde(c,r,unite=''):
    '''(texte, aide) si la charge est physiquement invraisemblable, sinon None. Arme de poing : volume exterieur de l'etui, sans aucun calcul de pression.'''
    if c.get('poing'): V,(bas,haut)=math.pi/4*(c['cotes']['P1'] or c['d'])**2*(r.etui_mm or c['L3'])/1000,(.045,.7)
    else:
        g=geometrie(c,r)[1]
        if not g: return None
        V,(bas,haut)=g['libre_cm3'],DENSITE
    x=r.charge_g/V; ok=lambda y:bas<=y<=haut
    if ok(x): return None
    aide="Tu as choisi des grammes : voulais-tu saisir des grains (gr) ?" if unite=='g' and x>haut and ok(x*.06479891) else "Tu as choisi des grains : voulais-tu saisir des grammes (g) ?" if unite=='gr' and x<bas and ok(x/.06479891) else "Vérifie la virgule et l'unité."
    return ("Charge impossible : elle ne tient pas dans l'étui avec cette balle et cette longueur." if x>haut else "Charge beaucoup trop faible pour cet étui : la balle resterait probablement dans le canon."),aide
def reste_poing(k,cal,st,gr,enf):
    '''Ecart de pression (log) que le moteur laisse sur les tables, appris par poudre, calibre et matiere de balle.'''
    Z=MP['reste']; b=Z['b'].get; g0,e0=Z['ref'][cal]; return b('p|'+k,0.)+b(f'cp|{cal}|{k}',0.)+b('m|'+st,0.)+b(f'cm|{cal}|{st}',0.)+Z['masse']*math.log(gr/g0)*3+Z['enf']*(enf-e0)*3
def prepare_poing(r,c,tient=True):
    '''Second reglage du moteur, pour les couples verifies seulement.'''
    o=MP['ouverts'].get(r.calibre); q=MP['couples'].get(f'{r.calibre}|{r.poudre}')
    if not o: raise Refus(SANS_CALCUL)
    if not q: raise Refus(SANS_POUDRE)
    if r.calibre=='44mag' and CANON_POING[1]<r.canon_mm and (r.calibre,q['k']) not in CARABINE_POING: raise Refus('En .44 Magnum, calcul en carabine vérifié avec Accurate No. 7 et No. 9 seulement. Avec cette poudre, le canon doit faire 330 mm au plus.')
    if (r.calibre,q['k']) in CARABINE_POING and r.canon_mm>CANON_POING[1]:
        if r.canon_mm>CARABINE_POING[r.calibre,q['k']]: raise Refus('En .44 Magnum, calcul vérifié pour des canons de 60 à 510 mm seulement.')
    elif not CANON_POING[0]<=r.canon_mm<=CANON_POING[1]: raise Refus('Calcul vérifié pour des canons de 60 à 330 mm seulement dans les calibres d’arme de poing.')
    domaine(c,r.balle_gr,r.col_mm,r.balle_mm); a,b=q['gr']
    if not .95*a<=r.balle_gr<=1.05*b: raise Refus(f"Pas de calcul avec cette poudre pour ce poids de balle : il n'est vérifié que de {a:g} à {b:g} gr dans ce calibre d'arme de poing.")
    if r.etui_mm and abs(r.etui_mm-c['L3'])>2: raise Refus(nz(c,f"Longueur d'étui trop éloignée du maximum C.I.P. ({c['L3']} mm)."))
    l=r.balle_mm or longueur_ref(c,r.balle_gr,r.struct); enf=l+(r.etui_mm or c['L3'])-r.col_mm
    if r.balle_mm and enf<=0: raise Refus("Avec ces longueurs, la balle ne touche pas l'étui : vérifie la longueur de cartouche, de balle et d'étui.")
    if r.balle_mm and enf>1.02*l: raise Refus("Avec ces longueurs, la balle disparaît dans l'étui : vérifie les cotes.")
    enf=min(max(enf,.15*l),l); V0=(o['cap']*64.79891-math.pi/4*c['d']**2*enf)*1e-9; V=V0*o['C']; m=r.charge_g*1e-3; k=q['k']
    if tient and m/1600>.62*V0*1.19: raise Refus("Cette charge ne tient pas dans l'étui selon le modèle.")
    ch=m/V0; hors=0 if q['dens'][0]<=ch<=q['dens'][1] else -1 if ch<q['dens'][0] else 1
    return dict(c=c,p=(z:=dict(direct=False,dens=None)),k=1.,geo=None,remp=None,V=V,fv=1.,poing=z.setdefault('poing',dict(ep=q['ep'],ev=o['ev'],hors=hors,longueur=bool(r.balle_mm))),fp=math.exp(-reste_poing(k,r.calibre,r.struct or 'chemisee',r.balle_gr,enf/l)),
        x=(r.balle_gr*GR,m,V,c['d']*1e-3,(r.canon_mm-c['L3']+enf)*1e-3,MP['Q'][k],1600.,MP['vivacite'][k],MP['G']))
def lovex_refus(cal,pou):
    '''Lovex : D063 verifiee en .300 BLK seulement (tables Lovex et Shooters World) ; les autres n'ont aucune recette connue en .300 et 8.6 Blackout.'''
    if pou=='Lovex D063': return None if cal=='300blk' else 'Lovex D063 : calcul vérifié en .300 Blackout seulement. Suis la table du fabricant de ta poudre.'
    return 'Pas de calcul avec cette poudre Lovex en .300 Blackout ni en 8.6 Blackout : aucune recette publiée pour le vérifier.' if pou.startswith('Lovex') and cal in('300blk','86blk') else None
def prepare(r,tient=True):
    '''Verifie la recette et rend les entrees du moteur. fv : correction de la vitesse seule (vitesse_locale), jamais de la pression.'''
    c=M['calibres'].get(r.calibre); p=M['poudres'].get(r.poudre)
    if c and c.get('poing'): return prepare_poing(r,c,tient)
    if not c or not p: raise Refus('Calibre ou poudre inconnu.')
    if x:=lovex_refus(r.calibre,r.poudre): raise Refus(x)
    if r.canon_mm<CANON_MIN['fusil']: raise Refus('La longueur du canon doit être entre 180 et 900 mm.')
    domaine(c,r.balle_gr,r.col_mm,r.balle_mm)
    V0=(c['a']*r.balle_gr*GR+c['b'])
    k,geo=geometrie(c,r); V0*=k
    m=r.charge_g*1e-3; i=f'{r.calibre}|{r.poudre}'; w=part_v2(r.calibre,r.poudre,r.balle_gr*GR,m,p['Q']*1e3)
    A,C,fv,G=melange(r.calibre,r.poudre,w,M['vivacite_locale'].get(i,p['A']),c['C'],M['vitesse_locale'].get(i,1.)); V=V0*C; remp=100*r.charge_g/(p['dens']*V0*1e3) if p['dens'] else None
    if tient and (m/1600>.6*V*M['G']['kv'] or (remp and remp>125)): raise Refus("Cette charge ne tient pas dans l'étui selon le modèle.")
    return dict(c=c,p=p,k=k,geo=geo,remp=remp,V=V,fp=1.,fv=fv,v2=w,x=(r.balle_gr*GR,m,V,c['d']*1e-3,(r.canon_mm-c['L3']+c['d'])*1e-3,p['Q']*1e3,1600.,A,G))
MASSIVE86='8.6 Blackout à basse vitesse : une balle en cuivre massif ou tournée peut sortir nettement moins vite que calculé, et rester dans le canon. Ne reprends jamais la charge d’une autre balle, même du même poids.'      # moteur/cas_86blk_pression.py
SUR86={'A-1680 (Hodgdon)','CFE BLK (Hodgdon)','H110 (Hodgdon)','H322 (Hodgdon)','IMR 4227 (Hodgdon)','Lil’Gun (Hodgdon)','Vihtavuori N110'}      # comparees aux mesures publiees
SUPER86={'CFE BLK (Hodgdon)':450,'H322 (Hodgdon)':450,'IMR 4198 (Hodgdon)':450,'A-5744 (Hodgdon)':500}      # pressions publiees, balles de 210 et 225 gr : moteur/cas_86blk_super.py
VERIF86='8.6 Blackout : vitesses et pressions comparées à des mesures publiées. La pression réelle peut dépasser le calcul de près de 20 %.'
def verifie86(r,v): return r.balle_gr<=230 and v>=SUPER86.get(r.poudre,9999)
ESSAI_POING="Calcul à l’essai pour les armes de poing. La pression réelle peut dépasser la valeur haute affichée. La table du fabricant de ta poudre reste la référence."
def marges_poing(n):
    # moteur/calibrer_poing.py : marge depassee par une charge publiee sur 20 ; vitesse : 9 essais sur 10 avec de vraies armes
    z=n['poing']; ep,ev=z['ep'],z['ev']
    if z['hors']: ep,ev=ep+.15,ev+.05
    return min(.8,ep),ev
# Balles chemisees ou massives lentes : le calcul annonce trop vite, surtout en .38 Special et selon la balle (tables Hodgdon, Sierra et CamPro, 30/12/2026). {calibre : (vitesse calculee en m/s, marge)}
LENT_POING={'38special':(340,.35),'9br':(300,.20),'45auto':(260,.18),'9luger':(280,.14)}
def lent_poing(r,v): return r.struct!='plomb' and v<LENT_POING.get(r.calibre,(0,0))[0]
def marges(r,c,p,k,v,p2=0.):
    if c.get('poing'): ep,ev=marges_poing(p); return max(ev,LENT_POING[r.calibre][1]) if lent_poing(r,v) else ev,ep,'faible',ESSAI_POING
    # marges a 90 % mesurees sur les tables de fabricants : moteur/valider_marges.py
    if r.calibre=='300blk': ev,ep,niv,hors=.10 if v>=400 else .12,.35,'moyenne',''
    elif r.calibre=='86blk': ev,ep,niv,hors=.12,.40,'moyenne','8.6 Blackout : vitesses vérifiées sur 51 mesures publiées, mais très peu de pressions mesurées sont disponibles pour contrôler le calcul.'      # moteur/cas_86blk.py
    elif v<380: ev,ep,niv,hors=.20,.60,'faible',"Vitesse sous 380 m/s hors .300 BLK : presque aucune donnée pour vérifier le calcul, marge d'erreur supposée."
    else: ev,ep,niv,hors=(.053,.20,'bonne','') if p['direct'] else (.065,.27,'moyenne','')
    if r.calibre=='86blk' and verifie86(r,v): hors=VERIF86
    elif r.calibre=='86blk' and r.poudre not in SUR86: ev,ep,niv,hors=.30,.50,'faible','8.6 Blackout : avec cette poudre, le calcul n’est pas vérifié ou annonce une vitesse trop haute (jusqu’à 25 % en subsonique). La balle peut sortir bien plus lentement que prévu, ou rester dans le canon.'      # A-5744 et H4831 : 11 a 24 % trop vite, moteur/cas_86blk_pression.py
    if p2: ep=max(ep,M2['ep'].get(r.calibre,0.)); ev=max(ev,M2['ev'].get(r.calibre,0.))      # calibres mal suivis : moteur/marges2.py
    if r.poudre=='Reload Swiss RS24': ep=max(ep,.40)
    if r.calibre=='65x55se' and r.poudre.startswith('Lovex'): ep=max(ep,.35)      # tables Lovex : pression 15 % au-dessus du calcul (mediane)
    if r.calibre=='300blk' and r.poudre=='Vihtavuori N110' and v>=380: ev,ep=.14,.45      # calee sur le subsonique : trop lente au-dessus
    if r.canon_mm<350:      # le pic de pression a lieu dans les premiers centimetres : seul l'effet sur la vitesse est incertain
        ev=math.hypot(ev,.05*(350-r.canon_mm)/100); niv='faible'; hors=hors or "Canon plus court que ceux des données de vérification (350 mm et plus) : marge sur la vitesse élargie, en partie supposée."
    ep=min(.8,ep+.7*abs(k-1)); ev=min(.4,ev+.15*abs(k-1))   # plus on s'eloigne de la reference, moins c'est sur
    return ev,ep,niv,hors
def lance(X,trace=False,pas=200,nmax=4000):
    '''Une seule passe du moteur pour plusieurs jeux d'entrees ; le neuvieme element, s'il existe, est le reglage de la recette.'''
    L=[x[8] if len(x)>8 else M['G'] for x in X]; K=dict.fromkeys(k for g in L for k in g); G=L[0] if all(g is L[0] for g in L) else {k:np.array([g.get(k,0.) for g in L]) for k in K}
    return simule(*[np.array(x) for x in zip(*[x[:8] for x in X])],G,trace=trace,pas=pas,nmax=nmax)
COINCE="La balle ne sort pas du canon dans la simulation : charge bien trop faible."
def noyau(r):
    '''Vitesse, pression et marges d'une recette (scripts de verification).'''
    n=prepare(r); s=lance([n['x']])
    if not s['sorti'][0]: raise Refus(COINCE)
    v,P=float(s['v'][0])*n['fv'],float(s['pmax'][0])/1e5*n['fp']; ev,ep,niv,hors=marges(r,n['c'],n['p'],n['k'],v,n.get('v2',0.)); return dict(n,v=v,P=P,ev=ev,ep=ep,niv=niv,hors=hors)
def double_charge(r):
    '''Charge trop comprimee pour etre simulee : vrai si sa pression, estimee quand meme, depasse 2,3 fois le maximum. Le .22 Hornet est mal suivi etui plein.'''
    pm=M['calibres'][r.calibre]['pmax']
    if not pm or r.calibre=='22hornet': return False
    n=prepare(r,False); P=float(lance([n['x']])['pmax'][0])/1e5*n['fp']
    return not math.isfinite(P) or P>2.3*pm
def complet(d):
    '''Tout ce que la page affiche et qui ne depend pas de l'utilisateur ; le cas demande et les deux culots en une passe.'''
    r=SimpleNamespace(**epure(d)); n=prepare(r); c,k,V=n['c'],n['k'],n['V']; X=[n['x']]; Q=[]
    if n['geo']:
        try:
            for q in('plat','fuyant'):
                kq,_=geometrie(c,SimpleNamespace(**{**vars(r),'culot':q,'cul_mm':r.cul_mm if r.culot==q else None,'cul_petit_mm':r.cul_petit_mm if r.culot==q else None})); Q.append(n['x'][:2]+(V/k*kq,)+n['x'][3:])
            X+=Q
        except Refus: pass
    s=lance(X,True)
    if not s['sorti'][0]: raise Refus(COINCE)
    v,P=float(s['v'][0])*n['fv'],float(s['pmax'][0])/1e5*n['fp']; ev,ep,niv,hors=marges(r,c,n['p'],k,v,n.get('v2',0.)); T,Xx,W,Pt,Z=[a[:,0] for a in s['trace']]
    j=max(1,int(np.searchsorted(Xx,n['x'][4])));      # points avant la bouche
    i=np.unique(np.linspace(0,j-1,160).astype(int))
    culots={q:dict(p=round(float(s['pmax'][h])/1e5,-1),v=round(float(s['v'][h])*n['fv'])) for h,q in enumerate(('plat','fuyant'),1)} if len(X)==3 and s['sorti'].all() else None
    return dict(v=v,P=P,ev=ev,ep=ep,niv=niv,hors=hors,poing=n.get('poing'),remp=n['remp'],k=k,geo=n['geo'],culots=culots,z=float(s['z'][0]),p_bouche=float(s['p_bouche'][0]),courbe=dict(x=(Xx[i]*1e3).round(1).tolist(),v=(W[i]*n['fv']).round(1).tolist(),p=(Pt[i]/1e5*n['fp']).round(0).tolist()))
def attendus(L):
    '''[vitesse, pression, marge] ou None (recette refusee), pour une liste de recettes.'''
    o=[None]*len(L); N=[]
    for i,d in enumerate(L):
        try: r=SimpleNamespace(**epure(d)); N.append((i,r,prepare(r)))
        except Refus: pass
    for pg in(False,True):
        K=[z for z in N if ('poing' in z[2])==pg]
        if not K: continue
        s=lance([n['x'] for _,_,n in K])
        for h,(i,r,n) in enumerate(K):
            if s['sorti'][h]: v=float(s['v'][h])*n['fv']; o[i]=[v,float(s['pmax'][h])/1e5*n['fp'],marges(r,n['c'],n['p'],n['k'],v,n.get('v2',0.))[0]]
    return o
PART=.85      # part de la charge limite calculee : moteur/valider_conseil.py
def conseil(j):
    '''Charge indicative de chaque cas : PART de celle dont la pression haute (marge comprise) atteint le maximum C.I.P., etui plein au plus.
    vmax : vitesse haute a ne pas depasser (subsonique). Un cas peut porter sub=[correction de vitesse, marge, vitesse visee]. Rend [charge, v, P, ev, ep, remplissage, part brulee] ou None.'''
    L=j['l']; vmax=j.get('vmax'); cap=[M['calibres'][d['calibre']]['etui_gr']*GR*1e3 for d in L]
    def passe(Q,**fin):
        o=[None]*len(L); N=[]
        for i,(d,q) in enumerate(zip(L,Q)):
            if q is None: continue
            try: r=SimpleNamespace(**epure(dict(d,charge_g=q))); N.append((i,r,prepare(r)))
            except Refus as e: o[i]='trop' if 'ne tient pas' in e.detail else 'non'
        if N:
            s=lance([n['x'] for _,_,n in N],**fin)
            for h,(i,r,n) in enumerate(N):
                if not s['sorti'][h]: o[i]='peu'; continue
                v=float(s['v'][h])*n['fv']; ev,ep,_,_=marges(r,n['c'],n['p'],n['k'],v,n.get('v2',0.)); u=L[i].get('sub')
                if u: v*=u[0]; ev=max(u[1],.15*abs(n['k']-1)); ep=max(ep,.6)
                o[i]=[Q[i],v,float(s['pmax'][h])/1e5,ev,ep,n['remp'],float(s['z'][h])]
        return o
    def cherche(facteur,depart,par_cas=False):
        '''facteur : de combien multiplier la charge pour toucher la limite (estimation) ; encadre puis resserre a 0,3 % pres.'''
        a=[.1*x for x in cap]; b=[1.3*x for x in cap]; q=list(depart); fini=[None]*len(L)
        for _ in range(14):
            if all(f is not None for f in fini): break
            for i,z in enumerate(passe([None if f is not None else x for x,f in zip(q,fini)],pas=70,nmax=700)):
                if fini[i] is not None: continue
                if z=='non': fini[i]=0.; continue
                if isinstance(z,list):
                    g=facteur(z,L[i]['sub'] if par_cas else M['calibres'][L[i]['calibre']])
                    if g<1: b[i]=q[i]
                    else: a[i]=q[i]
                    if abs(g-1)<.003 or b[i]/a[i]<1.003: fini[i]=min(q[i],q[i]*g); continue
                    n=q[i]*g; q[i]=n if a[i]<n<b[i] else (a[i]+b[i])/2
                else:
                    if z=='trop': b[i]=q[i]
                    else: a[i]=q[i]
                    if b[i]/a[i]<1.003: fini[i]=a[i]; continue
                    q[i]=(a[i]+b[i])/2
        return [a[i] if f is None else f for i,f in enumerate(fini)]
    q=[PART*x for x in cherche(lambda z,c:min((c['pmax']/(z[2]*(1+z[4])))**.42,100/z[5] if z[5] else 9),[.6*x for x in cap])]
    if L and L[0].get('sub'): q=[min(x,y) for x,y in zip(q,cherche(lambda z,u:(u[2]/z[1])**1.3,q,True))]
    elif vmax: q=[min(x,y) for x,y in zip(q,cherche(lambda z,c:(vmax/(z[1]*(1+z[3])))**1.3,q))]
    return [z if isinstance(z,list) else None for z in passe([math.floor(100*x+1e-6)/100 or None for x in q],pas=200,nmax=4000)]
def execute(j):
    '''Point d'entree unique des ouvriers : {t:'complet',r}, {t:'attendus',l} ou {t:'conseil',l,vmax}.'''
    try: return dict(r=complet(j['r']) if j['t']=='complet' else conseil(j) if j['t']=='conseil' else attendus(j['l']))
    except Refus as e: return dict(refus=e.detail)
