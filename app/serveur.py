"""API du simulateur. FABRICANTS_DB (facultatif, usage local) active la comparaison aux tables des fabricants."""
import datetime,json,math,os,re,sys,sqlite3
from functools import lru_cache
from typing import Annotated,Literal
from pathlib import Path
import numpy as np
from fastapi import FastAPI,HTTPException
from fastapi.responses import JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
ICI=Path(__file__).resolve().parent
for p in(ICI,ICI.parent/'moteur'): sys.path.insert(0,str(p))
from calcul import SimpleNamespace,M,GR,POING,nz,MASSIVE86,COINCE,saisie_absurde,SURPRESSION,double_charge,epure,CANON_MIN,MP,poudres_poing,Refus,cle,domaine,geometrie,longueur_ref,noyau,lent_poing
import repartition as R_
import demandes,demo,retours
from vol import vol,air,trajectoire,pression_std
import carnet,amorces,langue,conseil,paliers
from comptes import base,proprietaire,installe,PARTAGE,LOCAL,URL
ETUIS=json.load(open(ICI/'etuis.json')); BALLES={b['id']:b for b in json.load(open(ICI/'balles.json'))}; LUNETTES=json.load(open(ICI/'lunettes.json'))['lunettes']+(json.load(open(ICI/'lunettes_vector.json')) if (ICI/'lunettes_vector.json').exists() else [])+(json.load(open(ICI/'lunettes_points.json')) if (ICI/'lunettes_points.json').exists() else []); MODELES=json.load(open(ICI/'armes_types.json')) if (ICI/'armes_types.json').exists() else []; DB=os.environ.get('FABRICANTS_DB')
# Limite americaine (SAAMI, psi) : affichage et avertissements ; la limite C.I.P. reste celle des controles
_us=ICI/'saami.json'; SAAMI={k:v for k,v in (json.loads(_us.read_text()) if _us.exists() else {}).items() if k in M['calibres'] and not M['calibres'][k]['cip'].get('norme')}
saami_bar=lambda k:round(SAAMI[k]*.0689476) if k in SAAMI else None
PUBLIQUES=('alternative-grt-quickload.html','calibres-poudres.html','verification.html','sources.html')      # avec l'accueil, seules pages visibles des moteurs de recherche
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
@app.middleware('http')
async def entetes(req,suite):
    # Visiteur sans session ni demo : la racine montre l'accueil
    nu=not LOCAL and req.url.path=='/' and not any(k in req.cookies for k in('__Host-session',demo.COOKIE))
    if nu: req.scope['path']='/accueil.html'; req.scope['raw_path']=b'/accueil.html'
    # Membre : la racine montre le ratelier ; la demo garde le simulateur
    membre=req.url.path=='/' and (LOCAL or '__Host-session' in req.cookies)
    if membre: req.scope['path']='/ratelier.html'; req.scope['raw_path']=b'/ratelier.html'
    r=await suite(req); public=not LOCAL and (nu or req.scope['path'] in('/accueil.html','/robots.txt','/sitemap.xml','/favicon.ico',*('/'+x for x in PUBLIQUES)) or req.scope['path'].startswith('/logo/'))
    r.headers.update({'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cache-Control':'no-cache'})
    if not public: r.headers['X-Robots-Tag']='noindex'
    if nu or membre or req.scope['path']=='/': r.headers['Vary']='Cookie'
    return r
@app.exception_handler(Refus)
async def refus(req,e): return JSONResponse({'detail':e.detail},422)
installe(app); R_.installe(app); retours.installe(app); demandes.installe(app)
class Geometrie(BaseModel):
    culot:Literal['','fuyant','gradin','plat','creux']=''; cul_mm:float|None=Field(None,gt=0,lt=30); cul_petit_mm:float|None=Field(None,gt=1,lt=14)
    etui_gr:float|None=Field(None,gt=3,lt=400); etui_mm:float|None=Field(None,gt=10,lt=130)
class Recette(Geometrie):
    calibre:str=Field(max_length=30); poudre:str=Field(max_length=60)
    balle_gr:float=Field(gt=10,lt=1000); charge_g:float=Field(gt=.05,lt=20); canon_mm:float=Field(ge=40,le=900)
    col_mm:float=Field(gt=20,lt=160)
    pas_mm:float|None=Field(None,ge=70,le=1200); balle_mm:float|None=Field(None,gt=5,lt=90); mag_mm:float|None=Field(None,gt=20,lt=160)
    struct:Literal['','chemisee','mono','plomb']=''      # matiere de la balle : calcul des armes de poing seulement
    pas_requis_mm:float|None=Field(None,ge=70,le=1500); arme_id:int|None=None; cartouche_id:int|None=None
    contact_mm:float|None=Field(None,gt=10,lt=180)      # longueur au contact des rayures : avertissement seulement, jamais le calcul
class Arme(BaseModel):
    nom:str=Field(min_length=1,max_length=60); calibre:str=Field(max_length=30)
    type:Literal['verrou','semi-auto','revolver','levier','basculant','autre']; canon_mm:float=Field(ge=40,le=900)
    pas_mm:float=Field(ge=70,le=1200); pas_source:Literal['cip','fabricant','mesure']
    rayures:int|None=Field(None,ge=2,le=16); mag_mm:float|None=Field(None,gt=20,lt=160)
    silencieux:bool=False; notes:str=Field('',max_length=500)
class Etui(BaseModel):
    nom:str=Field(min_length=1,max_length=80); calibre:str=Field(max_length=30); etui_gr:float=Field(gt=3,lt=400)
    etui_mm:float|None=Field(None,gt=10,lt=130); etui_masse_g:float|None=Field(None,gt=.5,lt=100); notes:str=Field('',max_length=300); partage:bool=False
class Mesures(BaseModel):
    '''Cotes relevees par l'utilisateur : controle et dessin seulement, jamais le calcul.'''
    R1:float|None=None; E1:float|None=None; P1:float|None=None; P2:float|None=None; H1:float|None=None; H2:float|None=None; G1:float|None=None; L1:float|None=None; L2:float|None=None
class Cartouche(Geometrie):
    cotes:Mesures|None=None; contacts:dict[Annotated[str,Field(pattern=r'^\d{1,9}$')],Annotated[float,Field(gt=10,lt=180)]]=Field(default_factory=dict,max_length=100)      # {arme : longueur au contact des rayures}, pour cette balle
    nez:Literal['','tangente','secante','hybride','pointue','semi','ronde','plate']=''; pointe:Literal['','creuse','polymere','plomb','blindee','metal']=''
    struct:Literal['','chemisee','mono','plomb']=''; portee_mm:float|None=Field(None,gt=0,lt=80); etui_masse_g:float|None=Field(None,gt=.5,lt=100)
    nom:str=Field(min_length=1,max_length=80); calibre:str=Field(max_length=30)
    balle_ref:str=Field('',max_length=120); balle_g1:float|None=Field(None,gt=0,lt=2); balle_g7:float|None=Field(None,gt=0,lt=2); balle_pas_mm:float|None=Field(None,ge=70,le=1500)
    balle_nom:str=Field('',max_length=80); balle_gr:float=Field(gt=10,lt=1000); balle_mm:float|None=Field(None,gt=5,lt=90)
    poudre:str=Field(max_length=60); charge_g:float=Field(gt=.05,lt=20); col_mm:float=Field(gt=20,lt=160)
    serti_type:Literal['','aucun','conique','roule','lateral','points']=''; serti_force:Literal['','leger','moyen','fort']=''; serti:str=Field('',max_length=80)      # serti : nom affiche, refait par le serveur
    etui:str=Field('',max_length=80); amorce:str=Field('',max_length=80); source:str=Field('',max_length=200); notes:str=Field('',max_length=500)
class Balle(BaseModel):
    '''Balle ajoutee par un membre. Memes cles que le catalogue ; la geometrie du culot compte dans le calcul.'''
    calibre:str=Field(max_length=30); fab:str=Field('',max_length=40); nom:str=Field(min_length=1,max_length=80); gr:float=Field(gt=10,lt=1000); d:float|None=Field(None,gt=4,lt=14); l:float|None=Field(None,gt=5,lt=90)
    culot:Literal['','fuyant','gradin','plat','creux']=''; cul:float|None=Field(None,gt=0,lt=30); cul_d:float|None=Field(None,gt=1,lt=14); portee:float|None=Field(None,gt=0,lt=80)
    nez:Literal['','tangente','secante','hybride','pointue','semi','ronde','plate']=''; pointe:Literal['','creuse','polymere','plomb','blindee','metal']=''; struct:Literal['','chemisee','mono','plomb']=''
    g1:float|None=Field(None,gt=0,lt=2); g7:float|None=Field(None,gt=0,lt=2); pas:float|None=Field(None,ge=70,le=1500); origine:Literal['','mesure','fabricant']=''; partage:bool=False
def va(b,c): return -.05<=b['d']-c['d']<=.03
poing_=lambda k:bool(M['calibres'].get(k,{}).get('poing'))
def verifie(a):
    if a.calibre not in M['calibres']: raise HTTPException(422,'Calibre inconnu.')
    poing=poing_(a.calibre)
    if isinstance(a,Arme) and a.canon_mm<CANON_MIN['poing' if poing else 'fusil']: raise HTTPException(422,f"La longueur du canon doit être entre {CANON_MIN['poing' if poing else 'fusil']} et 900 mm.")
    if isinstance(a,(Cartouche,Etui)):
        c=M['calibres'][a.calibre]
        if a.etui_gr and c['etui_gr'] and not .7<a.etui_gr/c['etui_gr']<1.3: raise HTTPException(422,f"Volume d'étui invraisemblable pour ce calibre (référence : {c['etui_gr']} grains d'eau).")
    if not a.nom.strip(): raise HTTPException(422,'Il manque un nom.')
    if isinstance(a,Cartouche):
        a.amorce=amorces.normalise(a.amorce)
        if a.serti_type in('','aucun'): a.serti_force=''
        a.serti=amorces.serti(a.serti_type,a.serti_force)
        if a.poudre not in(POING['poudres'] if poing else M['poudres']): raise HTTPException(422,'Poudre inconnue.')
        c=M['calibres'][a.calibre]
        for k,x in(a.cotes.model_dump(exclude_none=True) if a.cotes else {}).items():
            bas,haut=(.15,.1) if k=='G1' else (1.5,1.5) if k[0]=='L' else (.6,.4); m=c['cotes'].get(k)
            if not m or not m-bas<=x<=m+haut: raise HTTPException(422,nz(c,f'Cote {k} trop éloignée du plan C.I.P. : vérifie la mesure et le calibre.'))
        if any(not c['L3']<x<=c['cotes']['L6']+15 for x in a.contacts.values()): raise HTTPException(422,'Longueur au contact des rayures invraisemblable pour ce calibre.')
        domaine(c,a.balle_gr,a.col_mm,a.balle_mm); geometrie(c,a); b=trouve_balle(a.balle_ref)
        if b and not va(b,c): raise HTTPException(422,"Le diamètre de cette balle ne convient pas à ce calibre.")
        if b and abs(b['gr']-a.balle_gr)>.05: raise HTTPException(422,"La masse ne correspond pas à la balle choisie.")
    return a.model_dump_json()
def liste(t):
    with base() as c: return [dict(json.loads(r['donnees']),id=r['id']) for r in c.execute(f'select * from {t} where proprietaire=? order by id',(proprietaire(),))]
def ajoute(t,a):
    d=verifie(a)
    with base() as c:
        if c.execute(f'select count(*) from {t} where proprietaire=?',(proprietaire(),)).fetchone()[0]>=1000: raise HTTPException(422,"Trop d'enregistrements.")
        return dict(id=c.execute(f'insert into {t}(donnees,proprietaire) values(?,?)',(d,proprietaire())).lastrowid)
def modifie(t,i,a):
    d=verifie(a)
    with base() as c:
        if not c.execute(f'update {t} set donnees=? where id=? and proprietaire=?',(d,i,proprietaire())).rowcount: raise HTTPException(404,'Enregistrement introuvable.')
    return dict(id=i)
def supprime(t,i):
    with base() as c:
        if not c.execute(f'delete from {t} where id=? and proprietaire=?',(i,proprietaire())).rowcount: raise HTTPException(404,'Enregistrement introuvable.')
    return dict(ok=True)
@app.get('/api/modeles')
def modeles():
    '''Armes courantes : canon et pas releves chez les fabricants. v : [calibre, canon mm, pas mm, 'cip' (standard) ou null (a lire sur l'arme)]'''
    return MODELES
@app.get('/api/armes')
def armes(): return liste('armes')
@app.post('/api/armes')
def arme_plus(a:Arme): return ajoute('armes',a)
@app.put('/api/armes/{i}')
def arme_mod(i:int,a:Arme): return modifie('armes',i,a)
@app.delete('/api/armes/{i}')
def arme_moins(i:int):
    r=supprime('armes',i)
    with base() as c: c.execute("delete from configs where proprietaire=? and json_extract(donnees,'$.arme_id')=?",(proprietaire(),i))
    return r
def role_():
    if LOCAL: return 'superadmin'
    with base() as c: x=c.execute('select role from users where id=?',(proprietaire(),)).fetchone()
    return x['role'] if x else ''
def des_membres(t):
    """Mes balles ou mes etuis, puis ceux de la base commune : [(fiche, numero, auteur, mien, commun)]. Un statut retire suspend les partages, comme pour les series de tir."""
    if demo.en_demo.get(): return []
    moi_=proprietaire(); o=[]
    with base() as c: L=c.execute(f"select b.*,u.nom,u.role from {t} b left join users u on u.id=b.proprietaire where b.proprietaire=? or json_extract(b.donnees,'$.partage')=1 order by b.proprietaire<>?,b.id",(moi_,moi_)).fetchall()
    for x in L:
        b=json.loads(x['donnees']); mien=x['proprietaire']==moi_; com=bool(b.get('partage') and (LOCAL or x['role'] in PARTAGE))
        if mien or com: o.append((b,x['id'],x['nom'] or 'un membre',mien,com))
    return o
def retire_membre(t,i):
    """La mienne : supprimee. Celle d'un autre : un administrateur la retire de la base commune, son auteur la garde."""
    adm=role_() in('admin','superadmin')
    with base() as c:
        if c.execute(f'delete from {t} where id=? and proprietaire=?',(i,proprietaire())).rowcount: return dict(ok=True)
        if adm and c.execute(f"update {t} set donnees=json_set(donnees,'$.partage',json('false')) where id=? and json_extract(donnees,'$.partage')=1",(i,)).rowcount: return dict(ok=True)
    raise HTTPException(404,'Enregistrement introuvable.')
def balles_membres():
    adm=role_() in('admin','superadmin') if not demo.en_demo.get() else False; o=[]
    for b,n,par,mien,com in des_membres('balles'):
        ori={'mesure':'cotes mesurées','fabricant':'cotes du fabricant'}.get(b['origine'],"origine des cotes non précisée")
        o.append(dict(b,id=f"membre:{n}",num=n,ref='',mien=mien,commun=com,retirable=mien or adm,src=("Ta base et la base commune, " if com else 'Ta base, ')+ori if mien else ori[0].upper()+ori[1:]+(f", par {par}" if adm else '')))
    return o
de_carabine=lambda b:not b.get('poing') or not b.get('lot')      # les premieres fiches de .41 et .44 servent aussi en carabine
def trouve_balle(i): return BALLES.get(i) or (next((b for b in balles_membres() if b['id']==i),None) if (i or '').startswith('membre:') else None)
def balle_valide(b):
    c=M['calibres'].get(b.calibre)
    if not c: raise HTTPException(422,'Calibre inconnu.')
    b.nom=b.nom.strip(); b.fab=b.fab.strip(); b.d=b.d or c['d']
    if not b.nom: raise HTTPException(422,'Il manque un nom.')
    if not va(dict(d=b.d),c): raise HTTPException(422,'Le diamètre de cette balle ne convient pas à ce calibre.')
    domaine(c,b.gr,None,b.l)
    if b.culot not in('fuyant','gradin'): b.cul=b.cul_d=None
    if b.l and not 4.6<=b.gr*64.79891/(math.pi/4*b.d**2*b.l)<=11.4: raise HTTPException(422,"La longueur ne va pas avec la masse et le diamètre de cette balle : vérifie la mesure et l'unité.")
    if b.cul and (not .1<=b.cul/b.d<=2 or b.l and b.cul>=.6*b.l): raise HTTPException(422,'Longueur de culot invraisemblable : mesure seulement la partie qui rétrécit.')
    if b.cul_d and not .5<=b.cul_d/b.d<.995: raise HTTPException(422,'Le diamètre au bout du culot doit être plus petit que celui de la balle, sans descendre sous la moitié.')
    if b.portee and b.l and b.portee+(b.cul or 0)>=b.l: raise HTTPException(422,'La portée et le culot dépassent la longueur de la balle.')
    if b.partage:
        if role_() not in PARTAGE: raise HTTPException(403,'Seuls les contributeurs certifiés peuvent ajouter une balle à la base commune.')
        if not b.fab: raise HTTPException(422,'Base commune : indique la marque de la balle.')
        if not b.l or not b.culot or b.culot in('fuyant','gradin') and not(b.cul and b.cul_d): raise HTTPException(422,'Base commune : il faut la longueur de la balle et la géométrie du culot (forme, et pour un culot fuyant sa longueur et son diamètre au bout).')
        if not b.origine: raise HTTPException(422,"Base commune : indique d'où viennent les cotes.")
    return b.model_dump_json()
def doublon(b,sauf=None):
    n=lambda x:(x['fab']+' '+x['nom']).casefold().split()
    for x in balles_membres():
        if x['num']!=sauf and (x['mien'] or b.partage) and abs(x['gr']-b.gr)<.05 and abs(x['d']-b.d)<.03 and n(x)==n(b.model_dump()): raise HTTPException(409,'Cette balle est déjà dans ta base.' if x['mien'] else 'Cette balle est déjà dans la base commune.')
@app.post('/api/balles')
def balle_plus(b:Balle):
    d=balle_valide(b); doublon(b)
    with base() as c:
        if c.execute('select count(*) from balles where proprietaire=?',(proprietaire(),)).fetchone()[0]>=500: raise HTTPException(422,"Trop d'enregistrements.")
        return dict(id=f"membre:{c.execute('insert into balles(donnees,proprietaire) values(?,?)',(d,proprietaire())).lastrowid}")
@app.put('/api/balles/{i}')
def balle_mod(i:int,b:Balle):
    d=balle_valide(b); doublon(b,i)
    with base() as c:
        if not c.execute('update balles set donnees=? where id=? and proprietaire=?',(d,i,proprietaire())).rowcount: raise HTTPException(404,'Enregistrement introuvable.')
    return dict(id=f'membre:{i}')
@app.delete('/api/balles/{i}')
def balle_moins(i:int): return retire_membre('balles',i)
@app.get('/api/balles')
def balles(calibre:str):
    c=M['calibres'].get(calibre)
    if not c: raise HTTPException(422,'Calibre inconnu.')
    l=[b for b in balles_membres()+[b for b in BALLES.values() if (b.get('poing') if c.get('poing') else de_carabine(b))] if va(b,c)]
    return dict(balles=[b for b in l if .85*c['gmin']<=b['gr']<=1.15*c['gmax']],hors=sum(not .85*c['gmin']<=b['gr']<=1.15*c['gmax'] for b in l))
def etui_valide(a,sauf=None):
    c=M['calibres'].get(a.calibre)
    if not c: raise HTTPException(422,'Calibre inconnu.')
    if a.etui_mm and abs(a.etui_mm-c['L3'])>2: raise HTTPException(422,nz(c,f"Longueur d'étui trop éloignée du maximum C.I.P. ({c['L3']} mm)."))
    if a.partage:
        if role_() not in PARTAGE: raise HTTPException(403,'Seuls les contributeurs certifiés peuvent ajouter un étui à la base commune.')
        if not a.etui_mm: raise HTTPException(422,"Base commune : indique aussi la longueur de l'étui mesuré.")
    n=lambda t:t.casefold().split()
    for e,i,_,mien,com in des_membres('etuis'):
        if i!=sauf and (mien or a.partage) and e['calibre']==a.calibre and n(e['nom'])==n(a.nom) and abs(e['etui_gr']-a.etui_gr)<.05: raise HTTPException(409,'Cet étui est déjà dans ta base.' if mien else 'Cet étui est déjà dans la base commune.')
@app.get('/api/etuis')
def etuis(calibre:str):
    c=M['calibres'].get(calibre)
    if not c: raise HTTPException(422,'Calibre inconnu.')
    L=[(e,n,par,mien,com) for e,n,par,mien,com in des_membres('etuis') if e['calibre']==calibre]; adm=role_() in('admin','superadmin')
    return dict(miens=[dict(e,id=n,commun=com) for e,n,_,mien,com in L if mien],communs=[dict({k:e.get(k) for k in('nom','etui_gr','etui_mm','etui_masse_g')},id=n,par=par if adm else '',retirable=adm) for e,n,par,mien,_ in L if not mien],catalogue=[e for e in ETUIS if e['cal']==calibre],ref=dict(gr=c['etui_gr'],src=c['etui_src'],mm=c['L3']))
@app.post('/api/etuis')
def etui_plus(a:Etui): etui_valide(a); return ajoute('etuis',a)
@app.put('/api/etuis/{i}')
def etui_mod(i:int,a:Etui): etui_valide(a,i); return modifie('etuis',i,a)
@app.delete('/api/etuis/{i}')
def etui_moins(i:int): return retire_membre('etuis',i)
class Lunette(BaseModel):
    """Lunette ajoutee par un membre. gref : grossissement ou les graduations sont justes (second plan focal seulement)."""
    marque:str=Field('',max_length=40); nom:str=Field(min_length=1,max_length=80); gmin:float=Field(ge=1,le=100); gmax:float=Field(ge=1,le=100); plan:Literal['ffp','sfp']; gref:float|None=Field(None,ge=1,le=100)
    unite:Literal['mrad','moa']; clic:float=Field(ge=.01,le=5); ret_nom:str=Field('',max_length=60); ret_unite:Literal['mrad','moa']='mrad'; ret_forme:Literal['croix','sapin','fer','grille','points','simple','point','cercle']='croix'
    ret_pas:float=Field(.5,ge=.1,le=10); ret_bas:float=Field(10,ge=1,le=120); partage:bool=False
def lunette_valide(a,sauf=None):
    a.nom=a.nom.strip(); a.marque=a.marque.strip(); a.ret_nom=a.ret_nom.strip()
    if not a.nom: raise HTTPException(422,'Il manque un nom.')
    if a.gmax<a.gmin: raise HTTPException(422,'Le grossissement maximal est plus petit que le minimal.')
    if a.plan=='ffp': a.gref=None
    elif a.gref and not a.gmin<=a.gref<=a.gmax: raise HTTPException(422,'Le grossissement où le réticule est juste doit être dans la plage de la lunette.')
    if a.ret_bas<a.ret_pas or a.ret_bas/a.ret_pas>200: raise HTTPException(422,'Réticule : le pas ne va pas avec la hauteur graduée.')
    if a.partage:
        if role_() not in PARTAGE: raise HTTPException(403,'Seuls les contributeurs certifiés peuvent ajouter une lunette à la base commune.')
        if not a.marque: raise HTTPException(422,'Base commune : indique la marque de la lunette.')
        if not a.ret_nom: raise HTTPException(422,'Base commune : indique le nom du réticule.')
        if a.plan=='sfp' and not a.gref: raise HTTPException(422,'Base commune : indique à quel grossissement le réticule est juste.')
    n=lambda e:(e['marque']+' '+e['nom']+' '+e['ret_nom']).casefold().split()
    for e,i,_,mien,_ in des_membres('lunettes'):
        if i!=sauf and (mien or a.partage) and n(e)==n(a.model_dump()) and (e['unite'],e['clic'])==(a.unite,a.clic): raise HTTPException(409,'Cette lunette est déjà dans ta base.' if mien else 'Cette lunette est déjà dans la base commune.')
    return a.model_dump_json()
@app.get('/api/lunettes')
def lunettes():
    adm=not demo.en_demo.get() and role_() in('admin','superadmin')
    return dict(membres=[dict(e,id=f'membre:{n}',num=n,mien=mien,commun=com,par=par if adm else '',retirable=mien or adm) for e,n,par,mien,com in des_membres('lunettes')],catalogue=LUNETTES)
@app.post('/api/lunettes')
def lunette_plus(a:Lunette):
    d=lunette_valide(a)
    with base() as c:
        if c.execute('select count(*) from lunettes where proprietaire=?',(proprietaire(),)).fetchone()[0]>=200: raise HTTPException(422,"Trop d'enregistrements.")
        return dict(id=f"membre:{c.execute('insert into lunettes(donnees,proprietaire) values(?,?)',(d,proprietaire())).lastrowid}")
@app.put('/api/lunettes/{i}')
def lunette_mod(i:int,a:Lunette):
    d=lunette_valide(a,i)
    with base() as c:
        if not c.execute('update lunettes set donnees=? where id=? and proprietaire=?',(d,i,proprietaire())).rowcount: raise HTTPException(404,'Enregistrement introuvable.')
    return dict(id=f'membre:{i}')
@app.delete('/api/lunettes/{i}')
def lunette_moins(i:int): return retire_membre('lunettes',i)
def plausible(a):
    '''Refuse d'enregistrer une charge physiquement invraisemblable (faute d'unite ou de virgule).'''
    c=M['calibres'].get(a.calibre)
    try: f=c and saisie_absurde(c,a)
    except Refus: f=None      # cotes refusees ailleurs
    if f: raise HTTPException(422,f[0])
@app.get('/api/cartouches')
def cartouches(): return liste('cartouches')
@app.post('/api/cartouches')
def cart_plus(a:Cartouche): plausible(a); return ajoute('cartouches',a)
@app.put('/api/cartouches/{i}')
def cart_mod(i:int,a:Cartouche): plausible(a); return modifie('cartouches',i,a)
@app.delete('/api/cartouches/{i}')
def cart_moins(i:int): return supprime('cartouches',i)
def association(arme_id,cartouche_id,calibre):
    '''Refuse une cartouche dont le calibre n'est pas exactement celui de l'arme.'''
    for t,i in(('armes',arme_id),('cartouches',cartouche_id)):
        if i is None: continue
        o=next((x for x in liste(t) if x['id']==i),None)
        if not o: raise HTTPException(404,'Arme ou cartouche introuvable : recharge la page.')
        if calibre and o['calibre']!=calibre: raise HTTPException(422,"Cartouche incompatible avec le calibre de l'arme.")
def jeu_rayures(col,contact):
    '''(jeu avant les rayures en mm, avertissement ou None). Seuils prudents choisis a la main : une mesure de contact est juste a 0,1 ou 0,2 mm pres.'''
    if not col or not contact: return None,None
    j=round(contact-col,2); s="la pression peut monter nettement et le calcul n'en tient pas compte. Raccourcis la cartouche et repars de la charge de départ du fabricant de ta poudre."
    if j<0: return j,dict(niveau='critique',texte=f"Balle enfoncée de {-j:g} mm dans les rayures : {s}")
    if j<=.2: return j,dict(niveau='critique',texte=f"Balle au contact des rayures, ou presque (jeu de {j:g} mm) : {s}")
    if j<.5: return j,dict(niveau='attention',texte=f"Balle très près des rayures (jeu de {j:g} mm) : un petit écart de longueur suffit à la mettre au contact, où la pression monte. Le calcul n'en tient pas compte.")
    return j,None
def stabilite(gr,dmm,lmm,pas,v):
    '''Formule de Miller (2005) ; vitesse bornee a 1120 pieds/s comme dans la formule.'''
    d=dmm/25.4; l=lmm/dmm; t=pas/dmm
    return 30*gr/(t*t*d**3*l*(1+l*l))*(max(v/.3048,1120)/2800)**(1/3)
@app.get('/api/options')
def options():
    return dict(calibres={k:{x:v[x] for x in('nom','gmin','gmax','col','pmax','cip','cotes','L3','d')}|dict(saami=saami_bar(k),saami_psi=SAAMI.get(k))|({'poing':True,'calcul':poudres_poing(k)} if v.get('poing') else {}) for k,v in M['calibres'].items() if not demo.en_demo.get() or k in demo.CALIBRES},poudres=list(M['poudres']),poudres_poing=POING['poudres'],amorces=dict(types=amorces.TYPES,marques=amorces.CATALOGUE),sertis=dict(types=amorces.SERTIS,forces=amorces.FORCES),fabricants=bool(DB))
class Cotes(Geometrie):
    calibre:str=Field(max_length=30); balle_gr:float=Field(gt=10,lt=1000); balle_mm:float|None=Field(None,gt=5,lt=90); col_mm:float|None=Field(None,gt=20,lt=160)
    poudre:str=Field('',max_length=60); charge_g:float|None=Field(None,gt=.05,lt=20); contact_mm:float|None=Field(None,gt=10,lt=180); struct:Literal['','chemisee','mono','plomb']=''
@app.post('/api/geometrie')
def api_geometrie(r:Cotes):
    '''Cotes pour le schema : longueur de balle de reference, siegeage, volume libre, remplissage.'''
    c=M['calibres'].get(r.calibre)
    if not c: raise HTTPException(422,'Calibre inconnu.')
    domaine(c,r.balle_gr,None,None); o=dict(balle_ref=round(longueur_ref(c,r.balle_gr,r.struct),1),geo=None,remplissage=None,erreur=None); o['jeu'],o['alerte']=jeu_rayures(r.col_mm,r.contact_mm)
    if r.col_mm:
        try:
            domaine(c,r.balle_gr,r.col_mm,r.balle_mm); k,o['geo']=geometrie(c,r); p=M['poudres'].get(r.poudre)
            if p and p['dens'] and r.charge_g and not c.get('poing'): o['remplissage']=round(100*r.charge_g/(p['dens']*(c['a']*r.balle_gr*GR+c['b'])*k*1e3))
        except Refus as e: o['erreur']=e.detail
    return o
def ouvert(calibre):
    if demo.en_demo.get() and calibre not in demo.CALIBRES: raise HTTPException(403,"Ce calibre n'est pas dans la démo : il faut un compte.")
def bc_de(r,c):
    if r.get('balle_g7'): return r['balle_g7'],'G7'
    return r.get('balle_g1') or r['balle_gr']/7000/(c['d']/25.4)**2/(.52 if r.get('culot') in('fuyant','gradin') else .63),'G1'
class Tir(BaseModel):
    arme_id:int; cartouche_id:int; date:datetime.date; chrono:Literal['radar','magnetique','optique','autre']; distance_m:float=Field(0,ge=0,le=50)
    vitesses:list[float]=Field(min_length=1,max_length=100); temp:float|None=Field(None,ge=-40,le=55); alt:float=Field(0,ge=-400,le=5000)
    cible_m:float|None=Field(None,ge=5,le=2000); grp_l:float|None=Field(None,ge=0,le=3000); grp_h:float|None=Field(None,ge=0,le=3000); grp_cm2:float|None=Field(None,ge=0,le=90000)   # groupement : largeur et hauteur en mm, surface en cm2
    lot:str=Field('',max_length=60); notes:str=Field('',max_length=500); partage:bool=False; reprendre:bool=False
    plan_id:int|None=None; serie:int|None=Field(None,ge=0,lt=20)      # serie d'un plan de mesure
def fige(a):
    '''Copie de la recette et du canon au moment du tir : modifier la cartouche ensuite ne change pas la mesure.'''
    association(a.arme_id,a.cartouche_id,None); x=next(o for o in liste('armes') if o['id']==a.arme_id); k=next(o for o in liste('cartouches') if o['id']==a.cartouche_id)
    if x['calibre']!=k['calibre']: raise HTTPException(422,"Cartouche incompatible avec le calibre de l'arme.")
    r={c:k.get(c) for c in Recette.model_fields if c in k}; r['canon_mm']=x['canon_mm']; r['contact_mm']=(k.get('contacts') or {}).get(str(a.arme_id))
    Recette(**r)
    if poing_(x['calibre']): domaine(M['calibres'][x['calibre']],r['balle_gr'],r['col_mm'],r.get('balle_mm'))
    elif not R_.attendus([r])[0]: R_.complet(r)      # renvoie la vraie raison du refus
    return dict(recette=r,balle_nom=k.get('balle_nom',''),balle_g1=k.get('balle_g1'),balle_g7=k.get('balle_g7'),etui=k.get('etui',''),amorce=k.get('amorce',''),serti=k.get('serti',''),silencieux=x.get('silencieux',False),arme_nom=x['nom'],cartouche_nom=k['nom'],dessin={c:k.get(c) for c in('nez','pointe','struct','portee_mm','cotes')})
def tir_valide(a,ancien=None):
    if a.partage and not LOCAL:
        with base() as c: x=c.execute('select role from users where id=?',(proprietaire(),)).fetchone()
        if not x or x['role'] not in PARTAGE: raise HTTPException(403,'Seuls les contributeurs certifiés peuvent partager une série.')
    if not all(50<=v<=1500 for v in a.vitesses): raise HTTPException(422,'Une vitesse est hors limites (50 à 1 500 m/s) : vérifie les valeurs et leur unité.')
    if not a.cible_m and any(x is not None for x in(a.grp_l,a.grp_h,a.grp_cm2)): raise HTTPException(422,'Indique la distance de tir pour ce groupement.')
    if a.grp_l is not None and a.grp_h is not None: a.grp_cm2=round(a.grp_l*a.grp_h/100,2)
    if a.date>datetime.date.today()+datetime.timedelta(days=1): raise HTTPException(422,'La date est dans le futur.')
    if ancien: a.plan_id,a.serie=ancien.get('plan_id'),ancien.get('serie')
    prevu=serie_prevue(a) if a.plan_id is not None and not ancien else None
    g=prevu['fige'] if prevu else ancien['fige'] if ancien and (not a.reprendre or ancien['fige'].get('palier')) and (ancien['arme_id'],ancien['cartouche_id'])==(a.arme_id,a.cartouche_id) else fige(a)
    return json.dumps(dict(a.model_dump(mode='json',exclude={'reprendre'}),fige=g),ensure_ascii=False)
@lru_cache(20000)
def mesure(donnees):
    '''Partie d'une serie qui ne depend pas du modele : (vitesse a la bouche, statistiques, variance).'''
    t=json.loads(donnees); g=t['fige']; r=g['recette']; s=carnet.stats(t['vitesses'])
    return carnet.bouche(s['moy'],t['distance_m'],*bc_de({**r,**g},M['calibres'][r['calibre']]),15. if t['temp'] is None else t['temp'],t['alt']),s,carnet.bruit(s,t['chrono'],t['temp'])
def toutes(prives=True,combi=None,poing=False):
    '''Series partagees par tous, plus les miennes (meme non partagees) : [(serie, reference)]. combi : (calibre, poudre) seulement. poing : a la place, les series d'arme de poing, sans comparaison au calcul.'''
    if demo.en_demo.get(): return []      # les mesures des membres ne servent pas aux visiteurs
    moi_=proprietaire(); q="select t.*,u.nom,u.role from tirs t left join users u on u.id=t.proprietaire where (json_extract(t.donnees,'$.partage')=1 or t.proprietaire=?)"; a=[moi_]
    if combi: q+=" and json_extract(t.donnees,'$.fige.recette.calibre')=? and json_extract(t.donnees,'$.fige.recette.poudre')=?"; a+=combi
    with base() as c: L=c.execute(q+' order by t.id',a).fetchall()
    N=[]
    for x in L:
        t=dict(json.loads(x['donnees']),id=x['id'],par=x['nom'] or 'local',mien=x['proprietaire']==moi_); t['partage']=t['partage'] and (LOCAL or x['role'] in PARTAGE)      # un role retire suspend les partages
        if (t['partage'] or (prives and t['mien'])) and t['fige']['recette']['calibre'] in M['calibres'] and poing_(t['fige']['recette']['calibre'])==poing: N.append((t,x))
    if poing: return [(t,mesure(x['donnees'])) for t,x in N]
    o=[]
    for (t,x),w in zip(N,R_.attendus([t['fige']['recette'] for t,_ in N])):
        if not w: continue
        r=t['fige']['recette']; v0,s,b=mesure(x['donnees']); o.append((t,dict(id=t['id'],u=x['proprietaire'],calibre=r['calibre'],poudre=r['poudre'],gr=r['balle_gr'],charge=r['charge_g'],canon=r['canon_mm'],col=r['col_mm'],am=amorces.normalise(t['fige'].get('amorce')),se=t['fige'].get('serti',''),jumeau=(t['arme_id'],r['canon_mm'],r['balle_gr'],t['fige']['balle_nom'],t['fige'].get('etui','')),d=math.log(v0/w[0]),s2=b,sm=w[2]/1.645,v0=v0,calc=w[0],ev=w[2],**{k:s[k] for k in('n','et','etendue')})))
    return o
class Impact(BaseModel):
    x:float=Field(ge=-14,le=14,allow_inf_nan=False); y:float=Field(ge=-14,le=14,allow_inf_nan=False)      # en largeurs de zone depuis le centre, y vers le bas
class Cible(BaseModel):
    '''Une serie relevee sur une photo de cible. La photo reste sur l'appareil : seules les positions arrivent ici.'''
    date:datetime.date; arme:str=Field('',max_length=60); munition:str=Field('',max_length=80); distance_m:float|None=Field(None,ge=1,le=300)
    balle_mm:float=Field(ge=4,le=13); zone_mm:Literal[25]=25; impacts:list[Impact]=Field(min_length=1,max_length=60); anciens:list[Impact]=Field([],max_length=300); notes:str=Field('',max_length=300)
def cible_ok(a):
    if a.date>datetime.date.today()+datetime.timedelta(1): raise HTTPException(422,'La date est dans le futur.')
    return a.model_dump_json()
class Config(BaseModel):
    '''Une place du ratelier : une arme, sa lunette et sa cartouche habituelle.'''
    arme_id:int; lunette:str=Field('',max_length=120); cartouche_id:int|None=None; zero_m:float|None=Field(None,ge=10,le=1000); haut_mm:float|None=Field(None,ge=0,le=200)
def config_ok(a):
    x=next((x for x in liste('armes') if x['id']==a.arme_id),None)
    if not x: raise HTTPException(404,'Arme ou cartouche introuvable : recharge la page.')
    association(a.arme_id,a.cartouche_id,x['calibre'])
    if a.lunette:
        l=lunettes()
        if not any(e['id']==a.lunette for e in l['membres']+l['catalogue']): raise HTTPException(404,'Lunette introuvable : recharge la page.')
    return a.model_dump_json()
@app.get('/api/configs')
def configs(): return liste('configs')
@app.post('/api/configs')
def config_plus(a:Config):
    d=config_ok(a)
    with base() as c:
        if c.execute('select count(*) from configs where proprietaire=?',(proprietaire(),)).fetchone()[0]>=200: raise HTTPException(422,"Trop d'enregistrements.")
        return dict(id=c.execute('insert into configs(donnees,proprietaire) values(?,?)',(d,proprietaire())).lastrowid)
@app.put('/api/configs/{i}')
def config_mod(i:int,a:Config):
    d=config_ok(a)
    with base() as c:
        if not c.execute('update configs set donnees=? where id=? and proprietaire=?',(d,i,proprietaire())).rowcount: raise HTTPException(404,'Enregistrement introuvable.')
    return dict(id=i)
@app.delete('/api/configs/{i}')
def config_moins(i:int): return supprime('configs',i)
@app.get('/api/cibles')
def cibles(): return liste('cibles')
@app.post('/api/cibles')
def cible_plus(a:Cible):
    d=cible_ok(a)
    with base() as c:
        if c.execute('select count(*) from cibles where proprietaire=?',(proprietaire(),)).fetchone()[0]>=1000: raise HTTPException(422,"Trop d'enregistrements.")
        return dict(id=c.execute('insert into cibles(donnees,proprietaire) values(?,?)',(d,proprietaire())).lastrowid)
@app.put('/api/cibles/{i}')
def cible_mod(i:int,a:Cible):
    d=cible_ok(a)
    with base() as c:
        if not c.execute('update cibles set donnees=? where id=? and proprietaire=?',(d,i,proprietaire())).rowcount: raise HTTPException(404,'Enregistrement introuvable.')
    return dict(id=i)
@app.delete('/api/cibles/{i}')
def cible_moins(i:int): return supprime('cibles',i)
@app.get('/api/tirs')
def tirs():
    T=toutes(); H={t['id']:(t,m) for t,m in toutes(poing=True)}; P=[r for t,r in T if t['partage']]; mi=[r for t,r in T if t['mien']]; vus={r['id']:(r,a) for r,a in zip(mi,carnet.accords(mi,P))}; eff={t['id'] for t,_ in T if t['partage']}; o=[]
    for t in liste('tirs'):
        if t['id'] in H:
            h,(v0,s,_)=H[t['id']]; t['partage']=h['partage']; o.append(dict(t,analyse=dict(v0=round(v0,1),et=s['et'] and round(s['et'],1),etendue=round(s['etendue'],1),n=s['n'],statut='seule',autres=0))); continue
        r,a=vus.get(t['id'],(None,None)); t['partage']=t['id'] in eff; o.append(dict(t,analyse=r and dict(v0=round(r['v0'],1),calc=round(r['calc']),ecart=round(100*(math.exp(r['d'])-1),1),et=r['et'] and round(r['et'],1),etendue=round(r['etendue'],1),n=r['n'],dans_marge=abs(math.exp(r['d'])-1)<=r['ev'],**a)))
    return o[::-1]
@app.get('/api/references')
def references():
    '''Series partagees, sans nom d'arme, ni notes, ni lot, ni jour exact.'''
    T=toutes(False); P=[r for _,r in T]; o=[]
    for (t,r),ac in zip(T,carnet.accords(P,P)):
        q=t['fige']['recette']; o.append(dict(par=t['par'],mien=t['mien'],mois=t['date'][:7],calibre=q['calibre'],poudre=q['poudre'],charge_g=q['charge_g'],balle=t['fige']['balle_nom'],balle_gr=q['balle_gr'],amorce=r['am'],serti=r['se'],canon_mm=q['canon_mm'],col_mm=q['col_mm'],chrono=t['chrono'],temp=t['temp'],cible_m=t.get('cible_m'),grp_cm2=t.get('grp_cm2'),n=r['n'],v0=round(r['v0']),et=r['et'] and round(r['et'],1),calc=round(r['calc']),ecart=round(100*(math.exp(r['d'])-1),1),**ac))
    for t,(v0,s,_) in toutes(False,poing=True):
        q=t['fige']['recette']; o.append(dict(par=t['par'],mien=t['mien'],mois=t['date'][:7],calibre=q['calibre'],poudre=q['poudre'],charge_g=q['charge_g'],balle=t['fige']['balle_nom'],balle_gr=q['balle_gr'],amorce=amorces.normalise(t['fige'].get('amorce')),serti=t['fige'].get('serti',''),canon_mm=q['canon_mm'],col_mm=q['col_mm'],chrono=t['chrono'],temp=t['temp'],cible_m=t.get('cible_m'),grp_cm2=t.get('grp_cm2'),n=s['n'],v0=round(v0),et=s['et'] and round(s['et'],1),calc=None,ecart=None,statut='seule',autres=0))
    return o[::-1]
@app.get('/api/amorces')
def amorces_comparees():
    '''Vitesse et regularite d'une amorce a l'autre, sur mes series et celles qui sont partagees.'''
    T=toutes(); L=[r for _,r in T]; g=lambda k,x:dict(groupes=amorces.compare(L,k,x),sans=sum(t['mien'] and not r[k] for t,r in T)); return dict(g('am','se'),sertis=g('se','am'))
def serie_prevue(a):
    '''La recette vient du plan : c'est celle qui etait imprimee et chargee, meme si la cartouche a change depuis.'''
    p=next((x for x in liste('plans') if x['id']==a.plan_id),None)
    if not p or a.serie is None or a.serie>=len(p['series']): raise HTTPException(404,'Plan de mesure introuvable.')
    s=p['series'][a.serie]
    if (s['arme_id'],s['cartouche_id'])!=(a.arme_id,a.cartouche_id): raise HTTPException(422,"L'arme et la cartouche ne sont pas celles du plan.")
    if any(t.get('plan_id')==a.plan_id and t.get('serie')==a.serie for t in liste('tirs')): raise HTTPException(409,'Cette série du plan est déjà notée : modifie-la dans le carnet.')
    return s
def insere(t,d):
    with base() as c:
        if c.execute(f'select count(*) from {t} where proprietaire=?',(proprietaire(),)).fetchone()[0]>=500: raise HTTPException(422,"Trop d'enregistrements : supprime les anciens.")
        return dict(id=c.execute(f'insert into {t}(donnees,proprietaire) values(?,?)',(json.dumps(d,ensure_ascii=False),proprietaire())).lastrowid)
class Simulation(Recette): nom:str=Field(min_length=1,max_length=80)
@app.get('/api/simulations')
def simulations(): return liste('simulations')[::-1]
@app.post('/api/simulations')
def simulation_plus(r:Simulation):
    if not r.nom.strip(): raise HTTPException(422,'Il manque un nom.')
    f=None; q=r.model_dump(exclude={'nom'})
    if r.arme_id is not None and r.cartouche_id is not None: f=fige(r); q.update(f['recette'])
    z=simuler(Recette(**q)); k=('vitesse','v_min','v_max','pression','p_min','p_max','energie','fiabilite')
    return insere('simulations',dict(nom=r.nom.strip(),date=datetime.date.today().isoformat(),arme_id=r.arme_id if f else None,cartouche_id=r.cartouche_id if f else None,recette=q,fige=f,resume=dict({x:z[x] for x in k},mesures=z['mesures'],alertes=z['alertes'])))
@app.delete('/api/simulations/{i}')
def simulation_moins(i:int): return supprime('simulations',i)
class Conseil(BaseModel):
    arme_id:int; usage:Literal['precision','chasse','loisir','subsonique']; dist:int=Field(ge=25,le=1500); poudre:str|None=Field(None,max_length=60); balle:str|None=Field(None,max_length=120)
def mon_arme(i):
    a=next((x for x in liste('armes') if x['id']==i),None)
    if not a: raise HTTPException(404,'Arme introuvable : recharge la page.')
    return a
@app.get('/api/conseil/poudres')
def conseil_poudres(calibre:str): return dict(poudres=list(conseil.COUPLES.get(calibre,{})),subsonique=conseil.lent(calibre))
@app.post('/api/conseil')
def conseiller(d:Conseil):
    a=mon_arme(d.arme_id)
    b=trouve_balle(d.balle) if d.balle else None      # sans choix explicite : catalogue seulement, jamais les balles des membres
    if b and b.get('cuivree'): raise HTTPException(422,'Balle seulement cuivrée : suis la table de charges de son fabricant.')      # le calcul ne connait que les balles chemisees ou massives
    if not conseil.un.acquire(timeout=15): raise HTTPException(429,'Beaucoup de demandes en ce moment : réessaie dans un instant.')
    try: return conseil.propose(a,[b] if b else [x for x in BALLES.values() if not x.get('lot')],d.usage,d.dist,d.poudre or None,d.balle or None)
    finally: conseil.un.release()
class Paliers(BaseModel):
    arme_id:int; balle:str=Field(max_length=120); poudre:str=Field(max_length=60); depart_g:float=Field(gt=.05,lt=20); max_g:float=Field(gt=.05,lt=20)
    col_mm:float=Field(gt=20,lt=160); source:str=Field(min_length=3,max_length=150); n:int=Field(5,ge=3,le=8)
@app.post('/api/conseil/paliers')
def conseil_paliers(d:Paliers):
    '''Cartouches et simulations des paliers, entre les deux charges lues dans la table du fabricant.'''
    a=mon_arme(d.arme_id); b=trouve_balle(d.balle); c=M['calibres'][a['calibre']]
    if c.get('poing') or not b or not va(b,c) or d.poudre not in conseil.COUPLES.get(a['calibre'],{}): raise HTTPException(422,'Balle ou poudre inconnue pour ce calibre.')
    if not d.source.strip(): raise HTTPException(422,'Indique la table utilisée.')
    if not .45<=d.depart_g/d.max_g<1: raise HTTPException(422,'La charge de départ doit être plus petite que la charge maximale, sans en être trop loin : vérifie les valeurs et leur unité (grammes).')
    L=conseil.paliers(d.depart_g,d.max_g,d.n); r=dict(conseil.recette(a['calibre'],a['canon_mm'],b,d.poudre,None),col_mm=d.col_mm); N=[]
    for i,q in enumerate(L):
        z=R_.complet(Recette(**r,charge_g=q).model_dump())
        if z['P']>c['pmax']: break
        N.append(q)
    if not N: raise HTTPException(422,"Même la charge de départ dépasse la pression maximale selon le calcul : vérifie la table, la balle, la longueur et l'unité. Aucun palier n'est créé.")
    o=[]
    for i,q in enumerate(N,1):
        nom=f"{d.poudre[:30]} {b['gr']:g} gr · {q:.2f} g".replace('.',',') ; k=cart_plus(Cartouche(nom=nom,calibre=a['calibre'],balle_ref=b['id'],balle_nom=b['nom'][:80],balle_gr=b['gr'],balle_mm=b['l'],balle_g1=b['g1'],balle_g7=b['g7'],balle_pas_mm=b['pas'],culot=r['culot'],poudre=d.poudre,charge_g=q,col_mm=d.col_mm,source=d.source.strip(),notes=f'Palier {i} sur {len(N)}. Table : de {d.depart_g:g} à {d.max_g:g} g.'))['id']
        s=simulation_plus(Simulation(nom=nom,**r,charge_g=q,arme_id=d.arme_id,cartouche_id=k,pas_mm=a['pas_mm'],mag_mm=a.get('mag_mm'),pas_requis_mm=b['pas'])); o.append(dict(charge_g=q,cartouche_id=k,simulation_id=s['id']))
    return dict(paliers=o,coupe=len(L)-len(N))
class SeriePlan(BaseModel): simulation_id:int; tirs:int=Field(5,ge=1,le=30)
class Escalier(BaseModel): depart_g:float=Field(gt=.05,lt=20); max_g:float=Field(gt=.05,lt=20); source:str=Field(min_length=3,max_length=150); n:int=Field(6,ge=3,le=8)
class Plan(BaseModel):
    nom:str=Field(min_length=1,max_length=80); date:datetime.date; lieu:str=Field('',max_length=80); chrono:Literal['radar','magnetique','optique','autre']='radar'; distance_m:float=Field(0,ge=0,le=50)
    cible_m:float|None=Field(None,ge=10,le=1500); zero_m:float|None=Field(None,ge=10,le=600); hauteur_mm:float=Field(45,ge=0,le=200); notes:str=Field('',max_length=300); series:list[SeriePlan]=Field(min_length=1,max_length=20); escalier:Escalier|None=None
def marches(x,e):
    '''Une simulation gardee, declinee du depart de la table jusqu'a sa charge. Jamais hors de la table ; arret avant la pression maximale calculee.'''
    f=x['fige']; vise=f['recette']['charge_g']; c=M['calibres'][f['recette']['calibre']]
    if c.get('poing'): raise HTTPException(422,"Pas d'escalier de charge pour les calibres d'arme de poing : le calcul y est encore à l'essai.")
    if not e.source.strip(): raise HTTPException(422,'Indique la table utilisée.')
    if not .45<=e.depart_g/e.max_g<1: raise HTTPException(422,'La charge de départ doit être plus petite que la charge maximale, sans en être trop loin : vérifie les valeurs et leur unité (grammes).')
    if vise<=e.depart_g: raise HTTPException(422,f"La charge simulée ({vise:g} g) ne dépasse pas la charge de départ de la table ({e.depart_g:g} g) : il n'y a pas d'escalier à faire.")
    L=conseil.escalier(e.depart_g,min(vise,e.max_g),e.n); o=[]
    if len(L)<3: raise HTTPException(422,"La charge simulée est trop proche de la charge de départ pour faire un escalier.")
    for q in L:
        z=simuler(Recette(**{**x['recette'],**f['recette'],'charge_g':q,'arme_id':None,'cartouche_id':None}))
        if c['pmax'] and max(z['pression'],(z['mesures'] or {}).get('p',0))>c['pmax']: break
        o.append((q,z))
    if len(o)<2: raise HTTPException(422,"Dès les premières charges, le calcul dépasse la pression maximale : vérifie la table, la balle, la longueur et l'unité. Aucun plan n'est créé.")
    k=('vitesse','v_min','v_max','pression','p_min','p_max','energie','fiabilite'); n=len(o)
    return [dict(x,fige=dict(f,recette=dict(f['recette'],charge_g=q),cartouche_base=f['cartouche_nom'],palier=i,cartouche_nom=f"{f['cartouche_nom']}, palier {i} sur {n}"),resume=dict({a:z[a] for a in k},mesures=z['mesures'],alertes=z['alertes'])) for i,(q,z) in enumerate(o,1)],dict(depart_g=e.depart_g,max_g=e.max_g,source=e.source.strip(),vise_g=vise,charges=[q for q,_ in o],table=vise>e.max_g,coupe=len(L)-n)
@app.get('/api/plans')
def plans():
    faits={(t.get('plan_id'),t.get('serie')):t for t in liste('tirs') if t.get('plan_id') is not None}; o=liste('plans')[::-1]
    for p in o:
        for i,s in enumerate(p['series']):
            t=faits.get((p['id'],i)); s['fait']=t and dict(id=t['id'],n=(m:=(w:=mesure(json.dumps(t)))[1])['n'],moy=round(m['moy'],1),v0=round(w[0],1),et=m['et'] and round(m['et'],1),bas=min(t['vitesses']),haut=max(t['vitesses']),grp_cm2=t.get('grp_cm2'),cible_m=t.get('cible_m'),et95=[round(x,1) for x in paliers.intervalle_et(m['et'],m['n'])] if m['et'] and m['n']>2 else None,temp=t['temp'],alt=t['alt'])
        p['analyses']=paliers.du_plan(p)
    return o
@app.post('/api/plans')
def plan_plus(p:Plan):
    if not p.nom.strip(): raise HTTPException(422,'Il manque un nom.')
    S={x['id']:x for x in liste('simulations')}; o=[]; E=None
    if p.escalier:
        if len(p.series)>1: raise HTTPException(422,"Un escalier de charge part d'une seule simulation : n'en coche qu'une.")
        x=S.get(p.series[0].simulation_id)
        if x and x['fige']: L,E=marches(x,p.escalier); S={i:y for i,y in enumerate(L)}; p.series=[SeriePlan(simulation_id=i,tirs=p.series[0].tirs) for i in S]
    for q in p.series:
        x=S.get(q.simulation_id)
        if not x: raise HTTPException(404,'Simulation introuvable : recharge la page.')
        if not x['fige']: raise HTTPException(422,f"« {x['nom']} » n'est pas liée à une arme et une cartouche enregistrées.")
        f=x['fige']; z=x['resume']; h=None
        if p.cible_m and p.zero_m:
            bc,loi=bc_de({**f['recette'],**f},M['calibres'][f['recette']['calibre']]); v=(z['mesures'] or dict(v=z['vitesse']))['v']
            c=correction(Correction(v=v,bc=min(1.5,max(.03,bc)),loi=loi,zero=p.zero_m,dist=p.cible_m,hauteur_mm=p.hauteur_mm))['point']; h=dict(mrad=c['mrad'],moa=c['moa'])
        o.append(dict(arme_id=x['arme_id'],cartouche_id=x['cartouche_id'],fige=f,resume=z,tirs=q.tirs,hausse=h))
    ordre={}; [ordre.setdefault(s['arme_id'],len(ordre)) for s in o]; o.sort(key=lambda s:(ordre[s['arme_id']],s['resume']['pression']))      # par arme, puis pression croissante
    return insere('plans',dict(p.model_dump(mode='json',exclude={'series','escalier'}),nom=p.nom.strip(),series=o,escalier=E))|dict(escalier=E)
@app.delete('/api/plans/{i}')
def plan_moins(i:int): return supprime('plans',i)
@app.get('/api/plans/{i}/pdf')
def plan_en_pdf(i:int):
    p=next((x for x in liste('plans') if x['id']==i),None)
    if not p: raise HTTPException(404,'Plan introuvable.')
    from plan_pdf import pdf_langue
    return Response(R_.a_part(pdf_langue,p,{k:M['calibres'][k] for k in {s['fige']['recette']['calibre'] for s in p['series']} if k in M['calibres']},langue.langue.get()),media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{"measurement-plan" if langue.langue.get()=="en" else "plan-de-mesure"}-{p["date"]}-{i}.pdf"'})
@app.post('/api/tirs')
def tir_plus(a:Tir):
    d=tir_valide(a); u=proprietaire()
    with base() as c:
        if c.execute('select count(*) from tirs where proprietaire=?',(u,)).fetchone()[0]>=1000: raise HTTPException(422,"Trop d'enregistrements.")
        return dict(id=c.execute('insert into tirs(donnees,proprietaire) values(?,?)',(d,u)).lastrowid)
@app.put('/api/tirs/{i}')
def tir_mod(i:int,a:Tir):
    o=next((t for t in liste('tirs') if t['id']==i),None)
    if not o: raise HTTPException(404,'Série introuvable.')
    d=tir_valide(a,o)
    with base() as c: c.execute('update tirs set donnees=? where id=? and proprietaire=?',(d,i,proprietaire()))
    return dict(id=i)
@app.delete('/api/tirs/{i}')
def tir_moins(i:int): return supprime('tirs',i)
def recalage(r,n):
    '''Vitesse recalee sur les mesures proches. La pression n'est jamais abaissee ; elle est relevee si les mesures vont plus vite que le calcul.'''
    z=carnet.recale(dict(calibre=r.calibre,poudre=r.poudre,gr=r.balle_gr,charge=r.charge_g,canon=r.canon_mm),[x for _,x in toutes(combi=(r.calibre,r.poudre))],n['ev']/1.645)
    if not z: return None
    d,s,nb,qui=z; f=math.exp(d); e=min(n['ev'],1.645*s); pres=n['P']
    if f>1: pres*=f**3      # exposant verifie sur les tables des fabricants : moteur/valider_recalage.py
    return dict(v=round(n['v']*f),v_min=round(n['v']*f*(1-e)),v_max=round(n['v']*f*(1+e)),ecart=round(100*(f-1),1),series=nb,personnes=qui,p=round(pres,-1),p_max=round(pres*(1+n['ep']),-1),releve=f>1.005)
@app.post('/api/simuler')
def simuler(r:Recette):
    ouvert(r.calibre); association(r.arme_id,r.cartouche_id,r.calibre); n=R_.complet(r.model_dump()); c=M['calibres'][r.calibre]; pg=n.get('poing')
    k,geo,remp,v,P,hors,ev,ep,niv,culots=(n[x] for x in('k','geo','remp','v','P','hors','ev','ep','niv','culots')); rec=recalage(r,n)
    al=[]
    if pg and P<=c['pmax']<P*(1+ep): al.append(dict(niveau='attention',texte=f"Avec la marge d'erreur, la pression pourrait dépasser le maximum C.I.P. de {c['pmax']:g} bar."))
    elif pg and P>c['pmax']: al.append(dict(niveau='critique',texte=f"La pression calculée dépasse le maximum C.I.P. de {c['pmax']:g} bar."))
    if pg and lent_poing(r,v): al.append(dict(niveau='attention',texte='Vitesse sans doute trop haute : avec une balle chemisée ou en cuivre lente, la vitesse réelle peut être bien plus basse que ce calcul. Ne descends jamais sous la charge minimale du fabricant : la balle peut rester dans le canon.'))
    if pg and pg['hors']: al.append(dict(niveau='critique' if pg['hors']<0 else 'attention',texte="Charge plus faible que toutes celles qui ont servi à vérifier le calcul : la balle peut rester dans le canon." if pg['hors']<0 else "Charge plus forte que toutes celles qui ont servi à vérifier le calcul : marge d'erreur élargie."))
    if pg and not pg['longueur']: al.append(dict(niveau='attention',texte="Longueur de balle estimée : mesure ta balle et note-la. Une balle plus longue s'enfonce plus et fait monter la pression."))
    if pg and not pg['longueur'] and r.struct=='mono': al.append(dict(niveau='attention',texte="Balle en cuivre massif : elle est souvent plus longue que cette estimation. La vraie pression peut donc être plus haute que le calcul."))
    if pg and r.calibre=='38special': al.append(dict(niveau='attention',texte="Revolver : du gaz s'échappe entre le barillet et le canon. La vitesse réelle peut être nettement plus basse que le calcul."))
    if pg and r.calibre=='44mag': al.append(dict(niveau='attention',texte="Carabine : le calcul n'a été comparé qu'à des vitesses publiées, jamais à des pressions mesurées en carabine." if r.canon_mm>330 else "Revolver : la vitesse réelle peut s'écarter nettement du calcul, dans un sens comme dans l'autre."))
    if c['pmax'] and not pg and P*(1+ep)>c['pmax']: al.append(dict(niveau='critique',texte=nz(c,f"La pression pourrait dépasser le maximum C.I.P. de {c['pmax']:g} bar.")))
    if not c['pmax']: al.append(dict(niveau='attention',texte="Pression maximale C.I.P. inconnue de l'outil pour ce calibre : aucun contrôle de dépassement n'est fait."))
    if rec and c['pmax'] and rec['releve'] and rec['p_max']>c['pmax']>=P*(1+ep): al.append(dict(niveau='critique',texte=nz(c,f"Les mesures sont plus rapides que le calcul : la pression pourrait dépasser le maximum C.I.P. de {c['pmax']:g} bar.")))
    if (us:=saami_bar(r.calibre)) and c['pmax'] and us>c['pmax'] and P*(1+ep)>c['pmax']: al.append(dict(niveau='info',texte=f"La limite américaine (SAAMI) est plus haute : {us} bar. Une table américaine peut donc dépasser la limite européenne (C.I.P.) de {c['pmax']:g} bar."))
    elif us and c['pmax'] and us<c['pmax'] and P*(1+ep)>us: al.append(dict(niveau='info',texte=f"La limite américaine (SAAMI) est plus basse : {us} bar. Avec la marge d'erreur, la pression pourrait la dépasser."))
    if min(v*(1-ev),rec['v_min'] if rec else 9999)<(150 if pg else 250): al.append(dict(niveau='critique',texte="Vitesse très faible possible : risque de balle coincée dans le canon. Le modèle ne sait pas prédire ce cas."))
    if remp and remp>105: al.append(dict(niveau='attention',texte=f"Charge comprimée : remplissage estimé à {remp:.0f} %."))
    if (f:=saisie_absurde(c,r)): al.append(dict(niveau='critique',texte=f[0]))
    if hors: al.append(dict(niveau='attention',texte=hors))
    if r.calibre=='86blk' and v<420: al.append(dict(niveau='attention',texte=MASSIVE86))      # le simulateur ne connait pas la structure de la balle
    if not c['gmin']<=r.balle_gr<=c['gmax']: al.append(dict(niveau='attention',texte="Masse de balle légèrement hors des données de calage."))
    sg=None
    if r.pas_mm and r.balle_mm:
        sg=stabilite(r.balle_gr,c['d'],r.balle_mm,r.pas_mm,v)
        if sg<1: al.append(dict(niveau='critique',texte=f"Balle probablement instable avec ce pas de rayure (Sg {sg:.2f}) : elle peut basculer, voire toucher un silencieux ou un frein de bouche.".replace('.',',',1)))
        elif sg<1.5: al.append(dict(niveau='attention',texte=f"Stabilité de la balle limite avec ce pas de rayure (Sg {sg:.2f}, 1,5 conseillé).".replace('.',',',1)))
    if r.pas_mm and (tr:=v/r.pas_mm*6e4)>350000: al.append(dict(niveau='attention',texte=f"Rotation très élevée ({round(tr,-3):.0f} tours/min) avec ce pas : une balle chemisée peut se désintégrer en vol. Vérifie que son fabricant l'accepte."))
    if r.pas_mm and r.pas_requis_mm and r.pas_mm>r.pas_requis_mm*1.01: al.append(dict(niveau='critique',texte=f"Pas de rayure trop lent pour cette balle : son fabricant demande un tour en {r.pas_requis_mm:g} mm ou moins, le canon fait un tour en {r.pas_mm:g} mm."))
    L=r.col_mm or c['col']
    if L and L>c['cip']['col_max']: al.append(dict(niveau='attention',texte=nz(c,f"Cartouche plus longue que le maximum C.I.P. ({c['cip']['col_max']} mm) : vérifie la distance aux rayures, le contact fait monter la pression.")))
    jeu,q=jeu_rayures(L,r.contact_mm); al+=[q] if q else []
    if L and r.mag_mm and L>r.mag_mm: al.append(dict(niveau='attention',texte=f"Cartouche trop longue pour le chargeur de cette arme ({r.mag_mm:g} mm)."))
    return dict(mesures=rec,geo=geo,jeu=jeu,culots=culots,stabilite=sg and round(sg,2),vitesse=round(v),v_min=round(v*(1-ev)),v_max=round(v*(1+ev)),pression=round(P,-1),p_min=round(P*(1-ep),-1),p_max=round(P*(1+ep),-1),pmax_cip=c['pmax'],pmax_saami=saami_bar(r.calibre),p_bouche=round(n['p_bouche']/1e5),energie=round(.5*r.balle_gr*GR*v*v),brule=round(100*n['z']),remplissage=remp and round(remp),fiabilite=niv,ev=ev,ep=ep,alertes=al,
      courbe=n['courbe'])
class Charge(Recette): charge_g:float=Field(gt=0,lt=3000); unite:Literal['','g','gr']=''
@app.post('/api/charge')
def api_charge(r:Charge):
    '''Controle pendant la saisie : bloque l'invraisemblable, signale le reste. Ne propose jamais de charge.'''
    ouvert(r.calibre); c=M['calibres'].get(r.calibre)
    if not c or r.poudre not in(POING['poudres'] if c.get('poing') else M['poudres']): raise HTTPException(422,'Calibre ou poudre inconnu.')
    domaine(c,r.balle_gr,r.col_mm,r.balle_mm); sans=lambda t:dict(bloque=False,texte='',aide='',simulation=None,alertes=[dict(niveau='attention',texte=t)]); non=lambda t,a='':dict(bloque=True,texte=t,aide=a,corrige='gr' if 'grains (gr) ?' in a else 'g' if 'grammes (g) ?' in a else None,simulation=None,alertes=[])
    if (f:=saisie_absurde(c,r,r.unite)): return non(*f)
    if c.get('poing') and f'{r.calibre}|{r.poudre}' not in MP['couples']: return dict(bloque=False,texte='',aide='',simulation=None,alertes=[dict(niveau='attention',texte="Aucun calcul pour ce calibre avec cette poudre : l'outil ne vérifie ni la pression ni la vitesse. Contrôle cette charge dans la table du fabricant de ta poudre.")])
    trop=non(nz(c,f"Charge dangereuse : même en comptant la marge d'erreur, la pression calculée dépasse nettement le maximum C.I.P. ({c['pmax']:.0f} bar)."),"Vérifie la charge, l'unité et la poudre choisie.")
    try: z=simuler(Recette(**r.model_dump(exclude={'unite','arme_id','cartouche_id'})))
    except Refus as e:
        if e.detail==COINCE: return non(COINCE,"Vérifie la virgule et l'unité.")
        if 'ne tient pas' in e.detail and double_charge(SimpleNamespace(**epure(r.model_dump()))): return trop
        if 'ne tient pas' in e.detail: return dict(bloque=False,texte='',aide='',simulation=None,alertes=[dict(niveau='critique',texte="L'outil ne sait pas calculer une charge aussi comprimée. Contrôle-la dans la table du fabricant de ta poudre.")])
        if c.get('poing'): return sans(e.detail)
        raise
    if c['pmax'] and z['p_min']>SURPRESSION*c['pmax']: return trop
    return dict(bloque=False,texte='',aide='',alertes=z['alertes'],simulation={k:z[k] for k in('vitesse','v_min','v_max','pression','p_min','p_max','pmax_cip','remplissage')})
if DB:
    from donnees import cle,poudre
    @app.get('/api/fabricants')
    def fabricants(calibre:str,poudre_:str,balle_gr:float):
        q=poudre(re.sub(r' \(Hodgdon\)$','',poudre_)); o=[]
        c=sqlite3.connect(f'file:{DB}?mode=ro',uri=True); c.row_factory=sqlite3.Row
        for r in c.execute("select * from charges where statut!='client' and balle_gr between ? and ? order by source,balle_gr,charge_g",(balle_gr*.95,balle_gr*1.05)):
            if cle(re.sub(r'%2.','',r['calibre']))==calibre and poudre(r['poudre'])==q:
                f=1 if r['pression_unite']=='bar' else .0689476 if r['pression_unite']=='PSI' else None
                o.append(dict(source=r['source'].split('/')[0],page=r['page'],balle=r['balle_gr'],type=(r['balle_type'] or '')[:60],niveau=r['niveau'],charge=round(r['charge_g'],2),vitesse=round(r['vitesse_ms']),pression=round(r['pression']*f) if r['pression'] and f else None,canon=r['canon_mm'],col=r['col_mm']))
        return o[:80]
class Vol(BaseModel):
    calibre:str=Field(max_length=30); balle_gr:float=Field(gt=10,lt=1000); v:float=Field(gt=30,lt=1800); v_min:float=Field(gt=20,lt=1800); v_max:float=Field(gt=30,lt=2500)
    bc:float|None=Field(None,ge=.03,le=1.5); loi:Literal['G1','G7']='G1'; culot:Literal['','fuyant','gradin','plat','creux']=''
    temp:float=Field(15,ge=-40,le=55); alt:float=Field(0,ge=-400,le=5000); dist:int=Field(300,ge=50,le=1500); silencieux:bool=False
@app.post('/api/vol')
def en_vol(r:Vol):
    ouvert(r.calibre)
    c=M['calibres'].get(r.calibre)
    if not c: raise HTTPException(422,'Calibre inconnu.')
    if not r.v_min<=r.v<=r.v_max: raise HTTPException(422,'Vitesses incohérentes.')
    estime=not r.bc; loi='G1' if estime else r.loi
    bc=r.bc or r.balle_gr/7000/(c['d']/25.4)**2/(.52 if r.culot in('fuyant','gradin') else .63)   # facteurs de forme medians du catalogue
    x,V=vol([r.v,r.v_min,r.v_max],bc,loi,r.dist,r.temp,r.alt); a,_=air(r.temp,r.alt); v=V[:,0]; m0=r.v/a; f=.5*r.balle_gr*GR
    ou=lambda m:next((int(d) for d,w in zip(x,v) if w<m*a),None) if r.v>=m*a else None
    p12,p1,p08=ou(1.2),ou(1.),ou(.8); al=[]; t=lambda n,s:al.append(dict(niveau=n,texte=s)); mm=f'{m0:.2f}'.replace('.',',')
    if m0>=1.2:
        t('info',f'Supersonique à la bouche (Mach {mm}).')
        if p12 is not None: t('attention',f"Entrée en zone transsonique vers {p12} m"+(f", passage sous la vitesse du son vers {p1} m" if p1 is not None else '')+". La balle y est moins stable et la précision peut se dégrader.")
        else: t('info',f'La balle reste supersonique jusqu\'à {r.dist} m.')
    elif m0>=1: t('attention',f"Transsonique dès la bouche, au-dessus de la vitesse du son (Mach {mm})"+(f" ; passage sous le son vers {p1} m" if p1 is not None else '')+". C'est la zone la moins régulière : claquement et stabilité changent d'un tir à l'autre.")
    elif m0>=.8: t('attention',f"Sous la vitesse du son (Mach {mm}), donc sans claquement, mais encore en zone transsonique (Mach 0,8 à 1,2).")
    else: t('info',f'Subsonique (Mach {mm}).')
    if r.v_min<a<r.v_max: t('attention',f"La marge d'erreur ({r.v_min:.0f} à {r.v_max:.0f} m/s) chevauche la vitesse du son ({a:.0f} m/s) : seul un chronographe dira de quel côté tu es.")
    if r.silencieux and r.v_max>a: t('attention',"Avec un silencieux : au-dessus de la vitesse du son, le claquement de la balle reste audible.")
    i=np.unique(np.linspace(0,len(x)-1,121).round().astype(int)); L=lambda z,n=1:np.round(z,n).tolist(); pas=max(10,round(r.dist/10/5)*5); j=[k for k in range(0,len(x),pas)]
    return dict(son=round(a,1),mach=round(m0,2),bc=round(bc,3),loi=loi,estime=estime,alertes=al,passages=dict(m12=p12,m1=p1,m08=p08),
      courbe=dict(x=L(x[i],0),v=L(v[i]),v_min=L(V[i,1]),v_max=L(V[i,2]),e=L(f*v[i]**2,0),e_min=L(f*V[i,1]**2,0),e_max=L(f*V[i,2]**2,0)),
      table=[dict(x=int(x[k]),v=round(float(v[k])),mach=round(float(v[k]/a),2),e=round(float(f*v[k]**2)),regime='supersonique' if v[k]>=1.2*a else 'subsonique' if v[k]<.8*a else 'transsonique, au-dessus du son' if v[k]>=a else 'transsonique, sous le son') for k in j])
class Correction(BaseModel):
    v:float=Field(ge=50,le=1500); v_min:float|None=Field(None,ge=30,le=1500); v_max:float|None=Field(None,ge=50,le=2000)
    bc:float|None=Field(None,ge=.03,le=1.5); loi:Literal['G1','G7']='G1'; calibre:str=Field('',max_length=30); balle_gr:float|None=Field(None,gt=10,lt=1000); culot:Literal['','fuyant','gradin','plat','creux']=''
    zero:float=Field(100,ge=10,le=600); dist:float=Field(ge=10,le=1500); hauteur_mm:float=Field(45,ge=0,le=200); temp:float=Field(15,ge=-40,le=55); alt:float=Field(0,ge=-400,le=5000)
    vent_ms:float=Field(0,ge=-30,le=30); face_ms:float=Field(0,ge=-30,le=30); pression:float|None=Field(None,ge=400,le=1100); pression_mer:bool=False      # hPa, mesuree sur place ou ramenee au niveau de la mer
    zero_temp:float|None=Field(None,ge=-40,le=55); zero_alt:float|None=Field(None,ge=-400,le=5000); zero_pression:float|None=Field(None,ge=400,le=1100); zero_mer:bool=False      # air du jour du reglage ; vide : comme aujourd'hui
    pas:Literal[10,25,50,100]=50
    dists:list[Annotated[float,Field(ge=10,le=1500)]]=Field(default_factory=list,max_length=12); tourelle:float|None=Field(None,ge=10,le=1500)      # contre-visees : distances a montrer, distance pour laquelle les tourelles sont reglees
@app.post('/api/correction')
def correction(r:Correction):
    '''Corrections de lunette. Site positif : monter. Derive positive : corriger vers la droite (vent venant de la droite).'''
    if r.calibre: ouvert(r.calibre)
    c=M['calibres'].get(r.calibre); estime=not r.bc
    if estime and not(c and r.balle_gr): raise HTTPException(422,'Indique le coefficient balistique de la balle, ou choisis une cartouche.')
    bc,loi=(bc_de(dict(balle_gr=r.balle_gr,culot=r.culot),c)) if estime else (r.bc,r.loi)
    def ici(p,mer,alt):
        if p and mer and not 930<=p<=1070: raise HTTPException(422,"Une pression ramenée au niveau de la mer est entre 930 et 1070 hPa : vérifie la valeur, ou choisis « mesurée sur place ».")
        return pression_std(alt,p) if p and mer else p
    P=ici(r.pression,r.pression_mer,r.alt); Z=None; zal=r.alt if r.zero_alt is None else r.zero_alt
    if any(q is not None for q in(r.zero_temp,r.zero_alt,r.zero_pression)): Z=(r.temp if r.zero_temp is None else r.zero_temp,zal,ici(r.zero_pression,r.zero_mer,zal) if r.zero_pression else P if r.zero_alt is None else None)
    g=lambda v,d,w=r.vent_ms:trajectoire(v,bc,loi,d,r.zero,r.hauteur_mm/1000,r.temp,r.alt,w,face=r.face_ms,hpa=P,air_zero=Z)
    D=max(r.dist,r.pas); x,y,z,v,t=g(r.v,math.ceil(max([D,*r.dists,r.tourelle or 0]))); a,rho=air(r.temp,r.alt,P)
    if x[-1]<r.dist: raise HTTPException(422,"La balle n'atteint pas cette distance de façon exploitable.")
    def point(d,X=x,Y=y):
        i=lambda q:float(np.interp(d,x,q)); h,w,s=i(y),i(z),i(v); m=lambda q:-math.atan(q/d)
        return dict(x=round(d),mrad=round(m(h)*1000,2),moa=round(math.degrees(m(h))*60,2),cm=round(h*100,1),vmrad=round(m(w)*1000,2),vmoa=round(math.degrees(m(w))*60,2),vcm=round(w*100,1),v=round(s),mach=round(s/a,2),e=round(.5*r.balle_gr*GR*s*s) if r.balle_gr else None,t=round(i(t),3))
    p=point(r.dist); p['x']=r.dist; b=None
    if r.v_min and r.v_max and r.v_min<r.v_max:
        b=[]
        for w in(r.v_max,r.v_min):
            X,Y,*_=g(w,math.ceil(r.dist))
            if X[-1]<r.dist: b=None; break
            q=-math.atan(float(np.interp(r.dist,X,Y))/r.dist); b.append(dict(mrad=round(q*1000,2),moa=round(math.degrees(q)*60,2)))
    al=[]; m0,m1=r.v/a,p['mach']; X,_,W,*_=g(r.v,math.ceil(r.dist),r.vent_ms+5/3.6); q=float(np.interp(r.dist,X,W))*100-p['vcm']; s5=dict(cm=round(abs(q),1),mrad=round(abs(math.atan(q/100/r.dist))*1000,2),moa=round(math.degrees(abs(math.atan(q/100/r.dist)))*60,2))
    for h,mer,al_ in((r.pression,r.pression_mer,r.alt),(r.zero_pression,r.zero_mer,zal)):
        if h and not mer and al_>=300 and h>pression_std(al_)+40: al.append(dict(niveau='attention',texte=f"{h:g} hPa est trop élevé pour une pression mesurée à {al_:g} m : c'est sans doute une valeur de météo, ramenée au niveau de la mer.")); break
    if m0>=1.2>m1: al.append(dict(niveau='attention',texte=f"La balle passe en zone transsonique avant {r.dist:g} m : au-delà, la correction réelle peut s'écarter du calcul."))
    if r.dist>500: al.append(dict(niveau='attention',texte="Au-delà de 500 m, le calcul n'a pas été comparé à des données publiées. La dérive gyroscopique n'est pas comptée."))
    return dict(bc=round(bc,3),loi=loi,estime=estime,point=p,marge=b,air=dict(rho=round(rho,3),ecart=round((rho/air()[1]-1)*100),hpa=round(P or pression_std(r.alt))),vent5=s5,alertes=al,table=[point(d) for d in range(r.pas,int(D)+1,r.pas)],
      contre=[dict(point(d),x=d) if d<=x[-1] else dict(x=d,hors=True) for d in sorted(set(r.dists))],tourelle=(dict(point(r.tourelle),x=r.tourelle) if r.tourelle<=x[-1] else dict(x=r.tourelle,hors=True)) if r.tourelle else None)
import mimetypes; mimetypes.add_type('font/woff2','.woff2'); mimetypes.add_type('application/manifest+json','.webmanifest')      # absent de l'image Docker allegee
@app.get('/robots.txt')
def robots(): return Response(f'User-agent: *\nAllow: /api/compte/etat\nDisallow: /api/\nSitemap: {URL}/sitemap.xml\n',media_type='text/plain')
@app.get('/sitemap.xml')
def plan_du_site(): return Response('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{URL}/{x}</loc></url>' for x in('',*PUBLIQUES))+'</urlset>\n',media_type='application/xml')
app.mount('/',StaticFiles(directory=ICI/'static',html=True))
