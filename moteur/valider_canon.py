"""Effet de la longueur de canon : le calcul face a des essais publies ou un meme canon est raccourci (rifleshooter.com) et a des essais .300 BLK a plusieurs canons.
Poudre des munitions du commerce inconnue : on calcule avec toutes les recettes maxi des tables pour la meme masse de balle (mediane, et 8 cas sur 10)."""
import numpy as np
from valider_tables import lit,C
X=[x for x in lit()]; PO=25.4; FPS=.3048
def recettes(k,g0,g1,vmin=0,vmax=9999,niv=('max',)): return [x for x in X if x['calibre']==k and g0<=x['balle_gr']<=g1 and x['niveau'] in niv and vmin<=x['vt']<=vmax]
def v(L,po):
    o=[]
    for x in L:
        try: o.append(C.prepare(C.SimpleNamespace(**C.epure(dict(x,canon_mm=po*PO))))['x'])
        except C.Refus: o.append(None)
    s=C.lance([q for q in o if q]); i=iter(range(len(s['v']))); return np.array([np.nan if q is None else (lambda j:float(s['v'][j]) if s['sorti'][j] else np.nan)(next(i)) for q in o])
print('CANON RACCOURCI, perte moyenne en pieds/s par pouce')
E=[]
for nom,k,g0,g1,a,b,ref in(('223 Rem 55 gr UMC','223rem',55,55,26,16.5,22.5),('223 Rem 55 gr M193','223rem',55,55,26,16.5,25.7),('308 Win 147 gr FMJ','308win',145,150,28,16.5,24.6),('308 Win 150 gr IMI','308win',150,150,28,16.5,22.8),('308 Win 168 gr GMM','308win',168,168,28,16.5,20.9),('308 Win 180 gr PP','308win',180,180,28,16.5,22.5),('6.5 CM 120 gr A-Max','65creedmoor',120,120,27,16.3,21.8),('6.5 CM 142 gr SMK','65creedmoor',140,143,27,16,14.4)):
    L=recettes(k,g0,g1); d=(v(L,a)-v(L,b))/FPS/(a-b); m=np.nanmedian(d); lo,hi=np.nanquantile(d,[.1,.9]); E.append(m-ref); print(f'  {nom:22} {a} -> {b} po : mesure {ref:5.1f}, calcul {m:5.1f} ({lo:.1f} a {hi:.1f}), {len(L)} recettes ; ecart sur la vitesse au canon court {100*-(m-ref)*(a-b)*FPS/np.nanmedian(v(L,b)):+.1f} %')
print(f'  ecart moyen {np.mean(E):+.1f} pied/s par pouce')
print('.300 BLK')
sup=recettes('300blk',90,130,vmin=580); sub=[x for x in X if x['calibre']=='300blk' and 200<=x['balle_gr']<=230 and 280<=x['vt']<=325]
q=v(sup,16.5); r=v(sup,10.5); w=v(sup,7.5); print(f'  supersonique 16,5 -> 10,5 po : mesure -137, calcul {-np.nanmedian(q-r)/FPS:.0f} pieds/s ; 16,5 -> 7,5 po : mesure -16 %, calcul {100*np.nanmedian(w/q-1):.0f} % ({len(sup)} recettes)')
q=v(sub,16); w=v(sub,7.5); print(f'  subsonique 16 -> 7,5 po : mesure {100*(914/980-1):.1f} % (un seul tireur, non verifie), calcul {100*np.nanmedian(w/q-1):.1f} % ({len(sub)} recettes)')
