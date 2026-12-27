"""Amorces et sertissage : catalogues, lecture d'un texte libre, comparaison des vitesses mesurees d'une amorce ou d'un sertissage a l'autre.
Le calcul de pression n'utilise ni l'un ni l'autre : seules les mesures disent ce qu'ils changent."""
import math,re
import numpy as np
import carnet
TYPES=dict(SR='petite, carabine',SRM='petite, carabine, magnum',LR='grande, carabine',LRM='grande, carabine, magnum',SP='petite, pistolet',SPM='petite, pistolet, magnum',LP='grande, pistolet',LPM='grande, pistolet, magnum',BMG='.50 BMG')
_C={'CCI':'400 SR|450 SRM|BR4 SR|41 SRM|200 LR|250 LRM|BR2 LR|34 LRM|500 SP|550 SPM|300 LP|350 LPM|35 BMG',
'Federal':'205 SR|205M SR|210 LR|210M LR|215 LRM|215M LRM|100 SP|100M SP|200 SPM|150 LP|150M LP|155 LPM|155M LPM',
'Winchester':'WSR SR|WLR LR|WLRM LRM|WSP SP|WSPM SPM|WLP LP','Remington':'6½ SR|7½ SR|9½ LR|9½M LRM|1½ SP|2½ LP',
'RWS':'4033 SR|5341 LR|5333 LRM|4031 SP|5337 LP','Murom':'KVB-223 SR|KVB-7 LR','Sellier & Bellot':'SR SR|LR LR|SP SP|LP LP','Fiocchi':'SR SR|LR LR|SP SP|LP LP','Ginex':'SR SR|LR LR|SP SP|LP LP'}
CATALOGUE={m:[dict(modele=x.rsplit(' ',1)[0],type=x.rsplit(' ',1)[1]) for x in l.split('|')] for m,l in _C.items()}
_ALIAS=(('sellier','Sellier & Bellot'),('s&b','Sellier & Bellot'),('cci','CCI'),('fed','Federal'),('win','Winchester'),('rem','Remington'),('rws','RWS'),('murom','Murom'),('fiocchi','Fiocchi'),('ginex','Ginex'))
_VIDE={'small','large','rifle','pistol','magnum','mag','primer','no','n°','amorce','bellot','&'}
def _k(x): return re.sub(r'[^a-z0-9/]','',x.lower().replace('½','1/2'))
def normalise(x):
    '''« Fed. GM210M », « federal 210 match » -> « Federal 210M ». Un texte inconnu est garde tel quel, espaces rangees.'''
    x=' '.join((x or '').split()); b=re.sub(r'(\d)\s+1/2',r'\g<1>½',x.lower())
    if not b: return ''
    m=next((n for a,n in _ALIAS if b.startswith(a)),None)
    if m: b=re.sub(r'^s&b|^cci|^rws|^[^\s\d]+','',b,count=1)
    elif re.fullmatch(r'w[sl][rp]m?',b): m='Winchester'
    else: return x
    mots=['m' if t=='match' and m=='Federal' else t for t in b.replace('.',' ').split() if t not in _VIDE]; k=re.sub('^gm','',_k(''.join(mots)))
    for sans in(k,re.sub(r'(?<=\d)(sr|lr|sp|lp)m?$','',k)):
        for a in CATALOGUE[m]:
            if _k(a['modele'])==sans: return f"{m} {a['modele']}"
    return x
SERTIS=dict(aucun='Aucun',conique='Conique (taper crimp)',roule='Roulé (roll crimp)',lateral='Latéral (type Lee Factory Crimp)',points='Par points (militaire)')
FORCES=dict(leger='Léger',moyen='Moyen',fort='Fort')
def serti(t,f):
    '''Nom affiche partout : « sans sertissage », « sertissage conique léger », ou vide si non precise.'''
    return '' if t not in SERTIS else 'sans sertissage' if t=='aucun' else ' '.join(['sertissage',dict(conique='conique',roule='roulé',lateral='latéral',points='par points')[t]]+([FORCES[f].lower()] if f in FORCES else []))
def _effet(L):
    '''Moindres carres generalises : ecart relatif de vitesse de l'amorce 1 par rapport a l'amorce 0, et son ecart-type.
    Meme modele d'erreur que le recalage du carnet : le calcul se trompe pareil pour des charges proches, une personne garde son arme et son chronographe.'''
    p=np.array([[a['sm']*b['sm']*carnet.proche(a,b)+(carnet.COMMUN**2 if a['u']==b['u'] else 0) for b in L] for a in L])+np.diag([a['s2'] for a in L])
    x=np.array([float(a['g']) for a in L]); w=np.linalg.solve(p,x); q=float(w@x); d=float(w@np.array([a['d'] for a in L]))/q
    return d,math.sqrt(1/q)
def _memes(a,b,autre): return a['u']==b['u'] and a[autre].casefold()==b[autre].casefold() and a['jumeau']==b['jumeau'] and abs(math.log(a['charge']/b['charge']))<.004 and abs(a['col']-b['col'])<=.3
def compare(refs,champ='am',autre='se',maxi=60):
    '''champ : am (amorce) ou se (sertissage) ; autre : celui qui doit rester identique. refs : references du carnet avec am, se, jumeau (arme, balle, etui, canon) et col. Un bloc par calibre et poudre.'''
    G={}
    for r in refs:
        if r[champ] and not carnet.aberrante(r): G.setdefault((r['calibre'],r['poudre']),{}).setdefault(r[champ].casefold(),[]).append(r)
    o=[]
    for (cal,pou),A in sorted(G.items()):
        am=[]; P=[]; N={k:l[-1][champ] for k,l in A.items()}
        for k,l in sorted(A.items(),key=lambda x:-sum(r['n'] for r in x[1])):
            nu=sum(r['n']-1 for r in l); et=math.sqrt(sum((r['n']-1)*r['et']**2 for r in l if r['et'] is not None)/nu) if nu else None
            am.append(dict(nom=N[k],series=len(l),tirs=sum(r['n'] for r in l),personnes=len({r['u'] for r in l}),et=et and round(et,1),et_marge=et and round(et/math.sqrt(2*nu),1)))
        cles=[k for k in A]
        for i,k in enumerate(cles):
            for h in cles[i+1:]:
                a,b=A[k][-maxi:],A[h][-maxi:]
                if not any(carnet.proche(x,y)>=.6 for x in a for y in b): continue
                d,s=_effet([dict(x,g=0) for x in a]+[dict(x,g=1) for x in b]); direct=any(_memes(x,y,autre) for x in a for y in b); m=(N[k],N[h])
                if d<0: d,m=-d,m[::-1]
                P.append(dict(lente=m[0],rapide=m[1],ecart=round(100*(math.exp(d)-1),1),marge=round(196*s,1),direct=direct,net=d>1.96*s))
        o.append(dict(calibre=cal,poudre=pou,amorces=am,paires=sorted(P,key=lambda p:(not p['net'],not p['direct'],-p['ecart']))))
    return o
