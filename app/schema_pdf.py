"""Page de verification d'une cartouche : coupe a l'echelle cotee (meme dessin que static/schema.js) et tableau a remplir au pied a coulisse."""
from types import SimpleNamespace
from calcul import Refus,cle,geometrie,prepare
from langue import dec
def _interp(p,x):
    for (a,u),(c,v) in zip(p,p[1:]):
        if x<=c: return u+(v-u)*(x-a)/((c-a) or 1)
    return p[-1][1]
def balle(D,l,x0,v):
    '''Demi-profil de la balle : [(x, rayon)], du culot a la pointe.'''
    R=D/2; x1=x0+l; fu=(v.get('culot') or '') in('','fuyant','gradin'); h=min(v.get('cul_mm') or .78*D,l*.4) if fu else 0; b=min(v.get('cul_petit_mm') or .83*D,D)/2
    p=[(x0,b)]+([(x0+h,max(b,R*.92))] if v.get('culot')=='gradin' else [])+[(x0+h,R)] if fu else [(x0,R)]
    nez=v.get('nez') or ''; n=max(.3*D,min(l-h-v['portee_mm'] if v.get('portee_mm') else {'ronde':.33,'plate':.38,'semi':.45}.get(nez,.56)*l,l-h-.25*D)); xo=x1-n
    rt=.3*D if nez=='plate' else 0 if nez=='ronde' else {'creuse':.1,'polymere':.03,'plomb':.08,'blindee':.07,'metal':.04}.get(v.get('pointe') or '',.07)*D
    c={'ronde':(x1,R),'secante':(xo+.42*n,R*.92),'hybride':(xo+.46*n,R*.97)}.get(nez,(xo+.5*n,R))
    for i in range(25): t=i/24; u=1-t; p.append((u*u*xo+2*u*t*c[0]+t*t*x1,u*u*R+2*u*t*c[1]+t*t*rt))
    return p
from calcul import nz
def fiche(d,t,n,lettre,f,cal,series):
    '''Une page : d document fpdf, t nettoie le texte, n met un nombre en forme.'''
    t0=t; t=lambda x:t0(nz(cal,x))
    mm=lambda x:f'{x:.2f}'.replace('.',dec(',')); r=f['recette']; v={**r,**(f.get('dessin') or {})}; Cm=cal['cotes']; me={k:x for k,x in(v.get('cotes') or {}).items() if x is not None}; C={**Cm,**me}; D=me.get('G1',cal['d']); L3=r.get('etui_mm') or cal['L3']; col=r['col_mm']; rs=SimpleNamespace(**r); geo=remp=None
    try: q=prepare(rs); geo,remp=q['geo'],q['remp']
    except Refus: pass
    ch=n(r['charge_g'],3) if not f.get('charges') else f"{n(f['charges'][0],3)} - {n(f['charges'][1],3)}"
    l=r.get('balle_mm') or (geo or {}).get('balle_mm'); est=not r.get('balle_mm'); x0=col-l if l else None
    d.add_page(); d.set_fill_color(232); d.set_font('helvetica','B',12); d.cell(0,8,t(f"Schéma {lettre} - {f['cartouche_nom']} - {cal['nom']}")[:85],fill=True,new_x='LMARGIN',new_y='NEXT'); d.ln(1)
    def texte(s,g='',c=9,h=4.6): d.set_font('helvetica',g,c); d.multi_cell(0,h,t(s),align='L',new_x='LMARGIN',new_y='NEXT')
    texte(f"Série{'s' if len(series)>1 else ''} {', '.join(map(str,series))} · {r['poudre']} {ch} g · balle {f['balle_nom']} {n(r['balle_gr'])} gr"+(f" · étui {f['etui']}" if f.get('etui') else '')+(f" · amorce {f['amorce']}" if f.get('amorce') else '')+(f" · {f['serti']}" if f.get('serti') else ''))
    texte("Coupe à l'échelle, dessinée avec les cotes C.I.P. et tes choix. Cotes en mm."+(" Longueur de balle non saisie : balle et siégeage sont estimés, mesure-les." if est and l else '')+('' if v.get('nez') else " Forme du nez non précisée : dessin indicatif."),'',8,4)
    # --- dessin
    long=max(C['L6'],col); s=min(4.,(d.epw-12)/long); gx=d.l_margin+(d.epw-long*s)/2; ray=max(C['R1'],C['P1'])/2; haut=d.get_y()+13; y0=haut+ray*s; X=lambda x:gx+x*s
    def sym(p,rgb,trait=True): d.set_fill_color(*rgb); d.polygon([(X(x),y0-y*s) for x,y in p]+[(X(x),y0+y*s) for x,y in reversed(p)],style='DF' if trait else 'F')
    d.set_line_width(.2); d.set_draw_color(60); ep=bool(C.get('L1')); ext=[(0,C['R1']/2),(C['R'],C['R1']/2)]; xp=C['R']
    if C.get('E1') and C.get('E'): xp=max(C['E'],C['R']+1.2); ext+=[(C['R'],C['E1']/2),(C['R']+(C.get('e') or .8),C['E1']/2),(xp,C['P1']/2)]
    else: ext.append((C['R'],C['P1']/2))
    if ep: ext+=[(C['L1'],C['P2']/2),(C['L2'],C['H1']/2)]
    ext.append((L3,C['H2']/2)); sym(ext,(232,212,150)); fond=max(C.get('E') or 0,C['R']+2)+1.2; e=max(.35,(C['H2']-C['G1'])/2)
    int_=[(fond,C['P1']/2-1.1),(fond+2,C['P1']/2-.8)]+([(C['L1'],C['P2']/2-e),(C['L2'],C['G1']/2)] if ep else [])+[(L3,C['G1']/2)]
    sym(int_,(255,255,255)); am=4.45 if C['R1']<9.7 else 5.33; sym([(0,am/2),(3,am/2)],(190,190,190)); sym([(3,.9),(fond,.9)],(255,255,255)); B=balle(D,l,x0,v) if l else None
    if remp and B:
        N=160; dx=(L3-fond)/N; rb=lambda x:_interp(B,x) if x>=x0 else 0; a=[]
        for i in range(N): x=fond+(i+.5)*dx; y=_interp(int_,x); a.append(max(0,y*y-min(rb(x),y)**2))
        but=sum(a)*min(1,remp/100); q=i=0
        while i<N and q<but: q+=a[i]; i+=1
        sym([(fond+j*dx,_interp(int_,fond+j*dx)-.05) for j in range(i+1)],(150,150,150),False)
    if B: sym(B,(170,170,175) if v.get('struct')=='plomb' else (214,150,110))
    d.set_draw_color(120); d.set_line_width(.1); d.set_dash_pattern(2,1); d.line(X(0)-3,y0,X(long)+3,y0); d.set_dash_pattern()
    # diametres : etiquettes reparties au-dessus, reliees au point mesure
    P=[('R1',C['R1'],C['R']/2,C['R1'])]+([('E1',C['E1'],C['R']+(C.get('e') or .8)/2,C['E1'])] if C.get('E1') and C.get('E') else [])+[('P1',C['P1'],xp,C['P1'])]+([('P2',C['P2'],C['L1'],C['P2']),('H1',C['H1'],C['L2'],C['H1'])] if ep else [])+[('H2',C['H2'],L3-.3,C['H2'])]
    if B: P.append(('balle',D,min(L3+1,col-.5),2*_interp(B,min(L3+1,col-.5))))
    d.set_font('helvetica','',7.5); E=[t(f'Ø {k} {mm(w)}') for k,w,_,_ in P]; W=[d.get_string_width(z)+3 for z in E]; pos=[]; g=d.l_margin
    for (_,_,x,_),w in zip(P,W): c=max(g+w/2,X(x)); pos.append(c); g=c+w/2
    lim=d.l_margin+d.epw
    for i in reversed(range(len(P))): pos[i]=min(pos[i],lim-W[i]/2); lim=pos[i]-W[i]/2
    d.set_draw_color(90)
    for (_,_,x,w),z,c in zip(P,E,pos): d.text(c-d.get_string_width(z)/2,haut-9,z); d.line(c,haut-8,X(x),haut-2.5); d.line(X(x),haut-2.5,X(x),y0-w/2*s)
    # longueurs : une ligne de cote chacune, en dessous
    LG=([('L1',0,C['L1'],C['L1']),('L2',0,C['L2'],C['L2'])] if ep else [])+[('L3 étui',0,L3,L3)]
    if l and L3>x0: LG.append(('siégeage'+(' estimé' if est else ''),x0,L3,L3-x0))
    if l: LG.append(('balle'+(' estimée' if est else ''),x0,col,l))
    LG+=[('L6 cartouche montée',0,col,col),('L6 maximum C.I.P.',0,C['L6'],C['L6'])]; y=y0+ray*s+6; bas=y+5.2*(len(LG)-1)
    d.set_draw_color(205)
    for i,(k,a,c,w) in enumerate(LG): [d.line(X(q),y0+ray*s*(.2 if q else 1),X(q),y+5.2*i) for q in(a,c)]
    for k,a,c,w in LG:
        trop=k in('L1','L2') and w>Cm[k]+.001 or k=='L6 cartouche montée' and col>C['L6']+.001 or k=='L3 étui' and L3>C['L3']+.001; A,Z=X(a),X(c)
        rgb=(170,20,20) if trop else (0,0,0); d.set_draw_color(*rgb); d.set_text_color(*rgb); d.line(A,y,Z,y); [d.line(x,y-1,x,y+1) for x in(A,Z)]
        z=t(f'{k} {mm(w)}'); w_=d.get_string_width(z); m=min(max((A+Z)/2 if w_+6<Z-A else A-w_/2-3,d.l_margin+w_/2+1),d.l_margin+d.epw-w_/2-1); d.set_fill_color(255); d.rect(m-w_/2-1,y-1.6,w_+2,3.2,style='F'); d.text(m-w_/2,y+1,z); y+=5.2
    d.set_text_color(0); d.set_draw_color(0); d.set_line_width(.2); d.set_y(bas+7)
    # --- tableau
    T=[('L6','Longueur montée',col,C['L6']),('L3',"Longueur d'étui"+('' if r.get('etui_mm') else ' (par défaut)'),L3,C['L3']),('','Longueur de balle'+(' (estimée)' if est else ''),l,None),('','Siégeage'+(' (estimé)' if est else ''),L3-x0 if l else None,None),('G1','Diamètre de balle',D,C['G1'])]
    if r.get('cul_mm'): T.append(('','Hauteur du culot',r['cul_mm'],None))
    if r.get('cul_petit_mm'): T.append(('','Petit diamètre du culot',r['cul_petit_mm'],None))
    if v.get('portee_mm'): T.append(('','Portée cylindrique de la balle',v['portee_mm'],None))
    T+=[('H2','Diamètre du collet, à la bouche',None,C['H2'])]+([('H1',"Diamètre du collet, à l'épaulement",None,C['H1']),('P2',"Diamètre du corps, à l'épaulement",None,C['P2'])] if ep else [])+[('P1','Diamètre du corps, à la base',None,C['P1']),('R1','Diamètre du bourrelet',None,C['R1'])]
    if ep: T+=[('L1',"Hauteur du début d'épaulement *",None,C['L1']),('L2','Hauteur du début de collet *',None,C['L2'])]
    T.append(('R','Épaisseur du bourrelet *',None,C['R']))
    if C.get('E1') and C.get('E'): T.append(('E1','Diamètre de la gorge *',None,C['E1']))
    T=[(k,q,me.get(k) if k in me else a,Cm[k] if k in me else m) for k,q,a,m in T]
    K=(13,72,30,30,d.epw-145)
    def rang(z,gras=False,fond_=False,h=5.1,rouge=False):
        if fond_: d.set_fill_color(232)
        for i,(x,w) in enumerate(zip(z,K)): d.set_font('helvetica','B' if gras or i==0 or rouge and i==2 else '',8.5); d.set_text_color(*((170,20,20) if rouge and i==2 else (0,0,0))); d.cell(w,h,t(x),border=1,fill=fond_,align='L' if i<2 else 'C')
        d.set_text_color(0); d.ln(h)
    rang(('Rep.','Cote (mm)','Prévu','C.I.P. maxi','Mesuré'),True,True)
    for k,nom,a,m in T: trop=a is not None and m is not None and a>m+.001; rang((k,nom,'-' if a is None else mm(a)+(' DÉPASSE' if trop else ''),'-' if m is None else mm(m),''),rouge=trop)
    rang(('','Charge de poudre (g)',ch,'-','')); rang(('','Masse de balle (gr)',n(r['balle_gr'],1),'-',''))
    if geo: rang(('',"Volume d'étui (gr d'eau)"+('' if r.get('etui_gr') else ' (référence)'),n(geo['etui_gr'],1),'-',''))
    d.ln(1.5)
    if geo: texte(f"Volume libre calculé sous la balle : {n(geo['libre_gr'])} gr d'eau"+(f", rempli à {n(remp,0)} %." if remp else '.'),'',8.5,4.2)
    texte("* Cotes du plan C.I.P. données comme repères : elles se contrôlent avec un calibre, pas au pied à coulisse. Respecter ces cotes ne prouve pas qu'une charge est sûre."+(f" Fiche complète : {cal['cip']['fiche']}" if (cal.get('cip') or {}).get('fiche') else ''),'',7.5,3.7)
def groupes(series):
    '''Une fiche par cartouche differente : [(fige, numeros de serie)] et la lettre de chaque serie.'''
    import json; G={}; L=[]
    for i,s in enumerate(series,1):
        f=s['fige']; q=f['recette']['charge_g']
        if f.get('palier'):      # un escalier : une seule fiche, dessinee avec la charge la plus forte
            k='escalier'; L.append(0); a=G.get(k); G[k]=(dict(f if not a or q>a[0]['charges'][1] else a[0],cartouche_nom=f['cartouche_base'],charges=(min(q,a[0]['charges'][0]),max(q,a[0]['charges'][1])) if a else (q,q)),(a[1] if a else [])+[i]); continue
        k=json.dumps([cle({**f['recette'],'canon_mm':0}),f['cartouche_nom'],f['balle_nom'],f.get('dessin')]); G.setdefault(k,(f,[]))[1].append(i); L.append(list(G).index(k))
    return list(G.values()),[chr(65+i) for i in L]
