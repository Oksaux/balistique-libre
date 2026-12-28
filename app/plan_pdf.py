"""Plan de mesure en PDF : une fiche par serie, a remplir au stand."""
import datetime,pathlib
from fpdf import FPDF
from schema_pdf import fiche,groupes
from langue import T,dec,langue
R={'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-','−':'-','œ':'oe','Œ':'OE','…':'...','\u202f':' ','≥':'>=','≤':'<=','↑':'','↓':''}
def t(x):
    x=T(x)
    for a,b in R.items(): x=x.replace(a,b)
    return ' '.join(x.encode('latin-1','replace').decode('latin-1').split())
def n(x,d=1): return f'{round(x,d):.{d}f}'.rstrip('0').rstrip('.').replace('.',dec(',')) if d else f'{round(x)}'
CHRONO=dict(radar='radar',magnetique='magnétique',optique='optique',autre='autre')
class Doc(FPDF):
    def footer(self):
        self.set_y(-16); self.set_font('helvetica','',7.5); self.set_text_color(90); self.cell(0,4,t("Ne remplace en aucun cas les règles de sécurité, ni une formation au rechargement."),align='C',new_x='LMARGIN',new_y='NEXT'); self.cell(0,4,t("Outil d'étude : ni charge de départ, ni charge maximale. Seules les tables à jour du fabricant de poudre font foi."),align='C',new_x='LMARGIN',new_y='NEXT'); self.cell(0,4,f'Balistique libre - page {self.page_no()}/{{nb}}',align='C'); self.set_text_color(0)
def escalier(d,p,ligne):
    """Recapitulatif : preparation des cartouches, resultats, et graphique a completer a la main."""
    e=p['escalier']; X=p['series']; L=d.epw; att=lambda s:s['resume'].get('mesures') or dict(v=s['resume']['vitesse'],v_min=s['resume']['v_min'],v_max=s['resume']['v_max'])
    ligne('Escalier de charge',11,'B',5.5)
    ligne(f"Table du fabricant : de {n(e['depart_g'],3)} à {n(e['max_g'],3)} g ({e['source']}).",9)
    if e['table']: ligne(f"La charge simulée ({n(e['vise_g'],3)} g) dépasse le maximum de la table : l'escalier s'arrête au maximum de la table.",9,'B')
    if e['coupe']: ligne("Les charges les plus fortes sont écartées : le calcul y dépasse la pression maximale.",9,'B')
    ligne("Commence par le palier 1. Contrôle étuis, amorces et vitesse avant de passer au suivant. Au moindre doute, arrête-toi et ne tire pas les paliers plus forts.",9)
    if any('coincée' in a['texte'] for s in X for a in s['resume']['alertes']): d.set_text_color(170,20,20); d.set_font('helvetica','B',9); d.multi_cell(0,4.8,t("DANGER : les charges les plus faibles peuvent laisser une balle dans le canon. Tire un coup à la fois et vérifie chaque impact en cible. Impact absent ou bruit anormal : décharge l'arme et contrôle le canon avant de retirer."),align='L',new_x='LMARGIN',new_y='NEXT'); d.set_text_color(0)
    d.ln(1)
    g3=lambda q:n(q,3) if abs(q*100-round(q*100))>1e-6 else f'{q:.2f}'.replace('.',dec(','))
    K=(13,17,17,31,24,20,24,18,18); T=('Palier','Charge (g)','Charge (gr)','Attendu (m/s)','Calcul (bar)','Cartouches','Moyenne (m/s)','Écart-type','Groupement'); u=L/sum(K)
    def rang(z,g='',h=6.5,fond=False):
        d.set_fill_color(232)
        for i,(x,w) in enumerate(zip(z,K)): d.set_font('helvetica','B' if g or i<2 else '',7.6 if g else 9); d.cell(w*u,h,t(x),border=1,align='C',fill=fond)
        d.ln(h)
    rang(T,'B',5.5,True)
    for i,s in enumerate(X,1): q=s['fige']['recette']['charge_g']; a=att(s); rang((str(i),g3(q),n(q/.06479891,1),f"{a['v']} ({a['v_min']}-{a['v_max']})",n(s['resume']['pression'],0),f"{s['tirs']}",'','',''))
    d.ln(3); H=62
    if d.get_y()+H+14>d.h-19: d.add_page()
    ligne('Vitesse selon la charge : reporte la moyenne de chaque palier',9.5,'B'); A=[att(s) for s in X]; Q=[s['fige']['recette']['charge_g'] for s in X]
    a,b=min(z['v_min'] for z in A),max(z['v_max'] for z in A); pas=next(k for k in(5,10,20,25,50,100,200) if (b-a)/k<=9); a=a//pas*pas; b=-(-b//pas)*pas; x0,y0=d.l_margin+13,d.get_y()+2; W=L-16; m=(Q[-1]-Q[0])*.06
    px=lambda q:x0+W*(q-Q[0]+m)/(Q[-1]-Q[0]+2*m); py=lambda v:y0+H*(b-v)/(b-a); d.set_line_width(.1); d.set_font('helvetica','',7.5)
    d.set_fill_color(236); d.set_draw_color(200); d.polygon([(px(q),py(z['v_max'])) for q,z in zip(Q,A)]+[(px(q),py(z['v_min'])) for q,z in reversed(list(zip(Q,A)))],style='F')
    for v in range(int(a),int(b)+1,pas): d.line(x0,py(v),x0+W,py(v)); d.text(x0-1.5-d.get_string_width(str(v)),py(v)+1,str(v))
    for q in Q: d.line(px(q),y0,px(q),y0+H); z=g3(q); d.text(px(q)-d.get_string_width(z)/2,y0+H+3.5,z)
    d.set_draw_color(90); d.set_line_width(.3); d.set_dash_pattern(2,1.2); [d.line(px(Q[i]),py(A[i]['v']),px(Q[i+1]),py(A[i+1]['v'])) for i in range(len(Q)-1)]; d.set_dash_pattern(); d.set_draw_color(0); d.set_line_width(.2); d.rect(x0,y0,W,H)
    d.set_y(y0+H+5); ligne('Vitesse en m/s, charge en g. Pointillé : vitesse attendue. Zone grise : marge attendue.',8,'',4,90); d.add_page()
def pdf_langue(p,cals,l):
    '''Pour un processus a part : la langue du visiteur ne s'y transmet pas toute seule.'''
    langue.set(l); return bytes(pdf(p,cals))
def pdf(p,cals):
    noms={k:c['nom'] for k,c in cals.items()}; G,lettres=groupes(p['series'])
    d=Doc(format='A4'); d.set_margins(14,12,14); d.set_auto_page_break(True,19); d.set_title(t(p['nom'])); d.set_creator('Balistique libre'); d.add_page(); L=d.epw
    def ligne(s,taille=9.5,gras='',h=4.8,gris=0): d.set_font('helvetica',gras,taille); d.set_text_color(gris); d.multi_cell(0,h,t(s),align='L',new_x='LMARGIN',new_y='NEXT'); d.set_text_color(0)
    def champs(C,h=8):      # cases vides avec leur intitule
        x,y=d.l_margin,d.get_y(); w=sum(c[1] for c in C)
        for nom,k in C: e=L*k/w; d.rect(x,y,e,h); d.set_font('helvetica','',7); d.set_text_color(90); d.text(x+1.2,y+2.9,t(nom)); d.set_text_color(0); x+=e
        d.set_y(y+h)
    d.image(pathlib.Path(__file__).parent/'static/logo/logo-pdf.png',x=d.w-d.r_margin-13,y=8,w=13); d.set_right_margin(30); ligne(p['nom'],16,'B',7.5); d.set_right_margin(14); j=datetime.date.fromisoformat(p['date']).strftime('%d/%m/%Y')
    ligne(' · '.join(x for x in(j,p['lieu'],f"{len(p['series'])} série{'s' if len(p['series'])>1 else ''}, {sum(s['tirs'] for s in p['series'])} tirs",f"cible à {n(p['cible_m'])} m" if p['cible_m'] else '','chronographe '+CHRONO[p['chrono']]+(f" à {n(p['distance_m'])} m de la bouche" if p['distance_m'] else '')) if x),10); 
    if p['notes']: ligne(p['notes'],9.5,'',4.8,60)
    d.ln(2); champs([('Température (°C)',1),('Altitude (m)',1),('Vent',1),('Heure de début',1)]); d.ln(2.5)
    ligne('Avant et pendant le tir',10,'B')
    for s in("Avant la séance : contrôle les cotes de chaque cartouche avec les schémas en fin de document.","Canon dégagé, bonnes cartouches dans la bonne arme, étiquettes vérifiées.","Tire dans l'ordre du plan : pour chaque arme, de la pression calculée la plus basse à la plus haute.","Vitesse au-dessus du maximum attendu, extraction dure, amorce aplatie ou percée : arrête cette série et les suivantes de cette arme.","Bruit ou recul anormalement faible : arrête, décharge l'arme et vérifie que rien n'est resté dans le canon."): ligne('-  '+s,8.8,'',4.3)
    d.ln(2)
    if p.get('escalier'): escalier(d,p,ligne)
    for i,s in enumerate(p['series'],1):
        f,r,z=s['fige'],s['fige']['recette'],s['resume']; al=[a['texte'] for a in z['alertes'] if a['niveau']=='critique']; rang=-(-s['tirs']//5)
        if d.get_y()+(50 if f.get('amorce') or f.get('serti') else 45)+5*len(al)+rang*9+(5 if s.get('hausse') else 0)>d.h-19: d.add_page()
        y=d.get_y(); d.set_fill_color(232); d.set_font('helvetica','B',11); d.cell(0,7,t(f"Série {i} - {f['cartouche_nom']} - {f['arme_nom']}")[:88],fill=True,new_x='LMARGIN',new_y='NEXT'); d.ln(.8)
        ligne(f"{noms.get(r['calibre'],r['calibre'])} · {r['poudre']} {n(r['charge_g'],3)} g ({n(r['charge_g']/.06479891,1)} gr) · balle {f['balle_nom']} {n(r['balle_gr'])} gr · longueur {n(r['col_mm'],2)} mm{(' · jeu avant les rayures '+n(r['contact_mm']-r['col_mm'],2)+' mm') if r.get('contact_mm') else ''} · canon {n(r['canon_mm'],0)} mm{(' · amorce '+f['amorce']) if f.get('amorce') else ''}{(' · '+f['serti']) if f.get('serti') else ''} · cotes : schéma {lettres[i-1]}",9)
        m=z.get('mesures'); v=m or dict(v=z['vitesse'],v_min=z['v_min'],v_max=z['v_max'])
        ligne(f"Attendu : {v['v']} m/s, entre {v['v_min']} et {v['v_max']} m/s{' (recalé sur mesures)' if m else ''} · pression calculée {n(z['pression'],0)} bar, jusqu'à {n(max(z['p_max'],m['p_max']) if m else z['p_max'],0)} bar",9,'B')
        if s.get('hausse'): h=s['hausse']; ligne(f"Lunette : {'monter' if h['mrad']>=0 else 'descendre'} de {n(abs(h['mrad']),2)} mrad ou {n(abs(h['moa']),2)} MOA pour {n(p['cible_m'])} m (zéro à {n(p['zero_m'])} m)",9)
        for a in al: d.set_text_color(170,20,20); d.set_font('helvetica','B',8.8); d.multi_cell(0,4.4,t('DANGER : '+a),align='L',new_x='LMARGIN',new_y='NEXT'); d.set_text_color(0)
        d.ln(1); k=s['tirs']
        for a in range(0,k,5): champs([(f'Tir {b+1} (m/s)' if b<k else '',1) for b in range(a,min(k,a+5))]+([('',5-min(5,k-a))] if k-a<5 else []))
        champs([('Moyenne (m/s)',1),('Groupement : largeur (mm)',1.3),('Hauteur (mm)',1),('Lot de poudre',1.2)]); champs([('Observations',1)],9); d.ln(4)
    for i,(f,num) in enumerate(G):
        if f['recette']['calibre'] in cals: fiche(d,t,n,chr(65+i),f,cals[f['recette']['calibre']],num)
    return bytes(d.output())
