"""Comptes utilisateurs : inscription libre (ou sur invitation, INSCRIPTIONS=0), roles, sessions, recuperation par courriel, bibliotheques separees.
Administration : python comptes.py liste | python comptes.py superadmin NOM (un seul) | python comptes.py lien NOM   (lien de nouveau mot de passe, valable 1 h)"""
import hashlib,hmac,json,os,re,secrets,smtplib,sqlite3,ssl,sys,threading,time
from collections import defaultdict,deque
from contextlib import contextmanager
from contextvars import ContextVar
from email.message import EmailMessage
from email.utils import formatdate,make_msgid
from pathlib import Path
import demo,langue,stats
ICI=Path(__file__).resolve().parent
ADB=os.environ.get('ARMES_DB',str(ICI.parent/'base/utilisateur.db'))
LOCAL=os.environ.get('SANS_COMPTE')=='1'      # usage local sur 127.0.0.1 uniquement ; par defaut, un compte est exige
INVIT=[c.strip() for c in os.environ.get('INVITATIONS','').split(',') if c.strip()]   # la premiere reprend les donnees d'avant les comptes
LIBRE=os.environ.get('INSCRIPTIONS','1')=='1'; LIBRES_IP,LIBRES_JOUR=10,100      # comptes sans code, par jour : par connexion internet, pour tout le site. INSCRIPTIONS=0 dans .env : code exige
CALCULS={'/api/simuler','/api/vol','/api/geometrie','/api/correction','/api/conseil','/api/conseil/paliers'}; PAR_10MIN=600      # par compte : un seul compte ne peut pas occuper le serveur
ROLES=('utilisateur','contributeur','admin','superadmin'); PARTAGE=ROLES[1:]; URL=os.environ.get('URL_SITE','https://balistique-libre.fr')
SMTP={k:os.environ.get('SMTP_'+k,'') for k in('HOTE','PORT','UTILISATEUR','MOTDEPASSE','EXPEDITEUR')}
DISCORD=os.environ.get('DISCORD','')      # invitation du salon des membres : jamais dans le depot, envoyee aux comptes connectes seulement
DOSSIER=os.environ.get('COURRIEL_DOSSIER','')   # tests : ecrit les messages dans un dossier au lieu de les envoyer
COURRIEL=bool(DOSSIER) or all(SMTP.values()); DUREE=30*86400; COOKIE='__Host-session'
moi=ContextVar('moi',default=None); _pret=set(); _verrou=threading.Lock(); _calcul=threading.Semaphore(2)
def _h(x): return hashlib.sha256(x.encode()).hexdigest()
def _cree(c):
    c.executescript('''create table if not exists users(id integer primary key autoincrement,nom text not null unique collate nocase,mail text not null unique collate nocase,mdp text not null,invitation text not null unique,cree text default current_timestamp);
create table if not exists sessions(jeton text primary key,user integer not null references users(id) on delete cascade,expire real not null);
create table if not exists confirmations(jeton text primary key,user integer not null references users(id) on delete cascade,mail text not null,expire real not null);
create table if not exists invitations(id integer primary key autoincrement,code text not null unique,role text not null default 'utilisateur',note text not null default '',par integer,cree text default current_timestamp,expire real,utilise text);
create table if not exists retours(id integer primary key autoincrement,user integer not null references users(id) on delete cascade,type text not null,titre text not null,texte text not null,page text not null default '',navigateur text not null default '',simulation text not null default '',statut text not null default 'nouveau',reponse text not null default '',cree text default current_timestamp);
create table if not exists relances(jeton text primary key,user integer not null references users(id) on delete cascade,expire real not null);''')
    if 'role' not in [r[1] for r in c.execute('pragma table_info(users)')]: c.execute("alter table users add column role text not null default 'utilisateur'")
    c.execute("create unique index if not exists un_superadmin on users(role) where role='superadmin'")
    for k in INVIT: c.execute('insert or ignore into invitations(code,utilise) values(?,(select nom from users where invitation=?))',(_h(k),_h(k)))   # codes d'avant l'administration
    if 'verifie' not in [r[1] for r in c.execute('pragma table_info(users)')]: c.execute('alter table users add column verifie integer not null default 0')
    if 'averti' not in [r[1] for r in c.execute('pragma table_info(users)')]: c.execute('alter table users add column averti text')      # date d'acceptation de l'avertissement
    for t in('armes','cartouches','etuis','tirs','simulations','plans','balles','lunettes','cibles','configs'):
        c.execute(f'create table if not exists {t}(id integer primary key autoincrement,cree text default current_timestamp,donnees text not null)')
        if 'proprietaire' not in [r[1] for r in c.execute(f'pragma table_info({t})')]: c.execute(f'alter table {t} add column proprietaire integer not null default 0')
@contextmanager
def base():
    c=sqlite3.connect(ADB,timeout=5); c.row_factory=sqlite3.Row; c.execute('pragma foreign_keys=on')
    try:
        with _verrou:
            if ADB not in _pret: _cree(c); c.commit(); _pret.add(ADB)
        with c: yield c
    finally: c.close()
def proprietaire():
    u=0 if LOCAL else moi.get()
    if u is None: raise RuntimeError('aucun utilisateur')
    return u
# --- mots de passe
def _scrypt(m,sel): 
    with _calcul: return hashlib.scrypt(m.encode(),salt=sel,n=2**15,r=8,p=3,maxmem=2**26,dklen=32)
def hache(m): s=secrets.token_bytes(16); return s.hex()+'$'+_scrypt(m,s).hex()
_FAUX=None
def verifie_mdp(m,h):
    global _FAUX
    if h is None: _FAUX=_FAUX or hache(secrets.token_hex(8))   # meme duree quand le compte n'existe pas
    s,k=(h or _FAUX).split('$'); return hmac.compare_digest(_scrypt(m,bytes.fromhex(s)).hex(),k) and h is not None
# --- limitation des essais, en memoire
_essais=defaultdict(deque)
def limite(cle,n,duree):
    t=time.time()
    with _verrou:
        if len(_essais)>5000: _essais.clear()
        q=_essais[cle]
        while q and q[0]<t-duree: q.popleft()
        if len(q)>=n: return False
        q.append(t); return True
def session(uid):
    j=secrets.token_urlsafe(32)
    with base() as c: c.execute('delete from sessions where expire<?',(time.time(),)); c.execute('insert into sessions values(?,?,?)',(_h(j),uid,time.time()+DUREE))
    return j
def utilisateur(j):
    if not j: return None
    with base() as c: r=c.execute('select user from sessions where jeton=? and expire>?',(_h(j),time.time())).fetchone()
    return r and r['user']
def lien(uid):
    j=secrets.token_urlsafe(32)
    with base() as c: c.execute('delete from relances where user=? or expire<?',(uid,time.time())); c.execute('insert into relances values(?,?,?)',(_h(j),uid,time.time()+3600))
    return f'{URL}/accueil.html#jeton={j}'      # apres le # : jamais transmis au serveur ni journalise
def lien_confirme(uid,mail):
    j=secrets.token_urlsafe(32)
    with base() as c: c.execute('delete from confirmations where user=? or expire<?',(uid,time.time())); c.execute('insert into confirmations values(?,?,?,?)',(_h(j),uid,mail,time.time()+7*86400))
    return f'{URL}/accueil.html#confirme={j}'
def envoie_confirme(uid,mail,nom,nouveau):
    l=lien_confirme(uid,mail)
    if langue.langue.get()=='en':
        debut=f"Your Balistique libre account has been created. Your username: {nom}\n\nTo" if nouveau else 'To'
        return poste(mail,'Balistique libre: '+('your account is ready' if nouveau else 'confirm your address'),f"Hello {nom},\n\n{debut} confirm your email address, open this link (valid for 7 days):\n{l}\n\nThis address is only used to recover your account if you forget your password.\n\nIf you did not ask for this account, ignore this message.\n")
    debut=f"Ton compte Balistique libre est créé. Ton nom d'utilisateur : {nom}\n\nPour" if nouveau else 'Pour'
    poste(mail,'Balistique libre : '+('ton compte est créé' if nouveau else 'confirme ton adresse'),f"Bonjour {nom},\n\n{debut} confirmer ton adresse mail, ouvre ce lien (valable 7 jours) :\n{l}\n\nCette adresse sert seulement à récupérer ton compte si tu oublies ton mot de passe.\n\nSi tu n'as pas demandé ce compte, ignore ce message.\n")
def envoie(mail,nom,l):
    if langue.langue.get()=='en': return poste(mail,'Balistique libre: new password',f"Hello {nom},\n\nTo choose a new password, open this link (valid for 1 hour, once only):\n{l}\n\nIf you did not ask for this, ignore this message: your password does not change.\n")
    poste(mail,'Balistique libre : nouveau mot de passe',f"Bonjour {nom},\n\nPour choisir un nouveau mot de passe, ouvre ce lien (valable 1 heure, une seule fois) :\n{l}\n\nSi tu n'as rien demandé, ignore ce message : ton mot de passe ne change pas.\n")
def poste(mail,sujet,texte):
    m=EmailMessage(); m['Subject']=sujet; m['From']=SMTP['EXPEDITEUR'] or 'test@example.org'; m['To']=mail; m['Date']=formatdate(); m['Message-ID']=make_msgid(domain=m['From'].addresses[0].domain); m.set_content(texte)
    if DOSSIER: (Path(DOSSIER)/f'{time.time_ns()}.txt').write_text(f'{mail}\n{sujet}\n{texte}'); return True
    try:
        with smtplib.SMTP(SMTP['HOTE'],int(SMTP['PORT']),timeout=20) as s: s.starttls(context=ssl.create_default_context()); s.login(SMTP['UTILISATEUR'],SMTP['MOTDEPASSE']); s.send_message(m)
        return True
    except Exception as e: print('courriel non envoye :',type(e).__name__,flush=True)
ip=lambda r:(r.headers.get('x-forwarded-for') or (r.client.host if r.client else '?')).split(',')[-1].strip()
def mail_valide(v):
    v=v.strip()
    if not re.fullmatch(r'[^@\s<>",;:\\]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+',v): raise ValueError('mail')
    return v
def nouveau_code(c,role,note,par):
    a='abcdefghjkmnpqrstuvwxyz23456789'; k='-'.join(''.join(secrets.choice(a) for _ in range(4)) for _ in range(4))
    c.execute('insert into invitations(code,role,note,par,expire) values(?,?,?,?,?)',(_h(k),role,note,par,time.time()+30*86400)); return k      # seule l'empreinte est gardee
def installe(app):
    from fastapi import BackgroundTasks,HTTPException,Request,Response
    from fastapi.responses import JSONResponse
    from typing import Literal
    from pydantic import BaseModel,Field,field_validator
    LIBRES={'/api/compte/'+x for x in('etat','demo','inscription','connexion','oubli','nouveau','confirmer','demande')}
    def trop(): raise HTTPException(429,'Trop de tentatives. Réessaie dans quelques minutes.')
    def compte(req,r,uid):
        '''Statistiques : seulement ce qui a reussi. L'etat du compte est demande par chaque page ouverte.'''
        if getattr(r,'status_code',0)!=200: return
        if uid==demo.PERSONNE and req.method=='POST': stats.essai_demo(ip(req),req.url.path=='/api/simuler')
        if req.url.path=='/api/simuler': stats.simulation(uid)
        elif req.url.path=='/api/compte/etat' and not re.search(r'bot|crawl|spider|slurp|lighthouse',req.headers.get('user-agent',''),re.I): stats.visite(ip(req))      # robots des moteurs : pas des visiteurs
    @app.middleware('http')
    async def garde(req,suite):
        if req.url.path.startswith('/api/'):
            langue.choisit(req.cookies)
            o=req.headers.get('origin')
            if req.method not in('GET','HEAD') and o and o.split('://')[-1]!=req.headers.get('host'): return JSONResponse({'detail':'Origine refusée.'},403)
            if not LOCAL:
                u=utilisateur(req.cookies.get(COOKIE)); moi.set(u)
                if u is None and demo.ACTIVE and req.cookies.get(demo.COOKIE) and req.url.path not in LIBRES and req.url.path!='/api/ouvrier':
                    moi.set(demo.PERSONNE); r=await demo.passe(req,suite,ip(req)); compte(req,r,demo.PERSONNE)
                    return JSONResponse({'detail':r[0]},r[1]) if isinstance(r,tuple) else r
                if u is None and req.url.path not in LIBRES and req.url.path!='/api/ouvrier': return JSONResponse({'detail':'Connecte-toi pour continuer.'},401)
                if u is not None and req.url.path in CALCULS and not limite(('calc',u),PAR_10MIN,600): return JSONResponse({'detail':'Beaucoup de calculs en peu de temps. Réessaie dans quelques minutes.'},429)
        r=await suite(req)
        if not LOCAL: compte(req,r,moi.get())
        return r
    _mail=mail_valide
    class Inscription(BaseModel):
        nom:str=Field(pattern=r'^[A-Za-zÀ-ÖØ-öø-ÿ0-9_.-]{3,30}$'); mail:str=Field(max_length=200); mdp:str=Field(min_length=10,max_length=128); invitation:str=Field('',max_length=60); averti:Literal[True]
        site:str=Field('',max_length=200)      # champ cache : seul un robot le remplit
        _m=field_validator('mail')(_mail)
    class Averti(BaseModel): averti:Literal[True]      # avertissement de securite accepte
    class Connexion(BaseModel): nom:str=Field(min_length=1,max_length=200); mdp:str=Field(min_length=1,max_length=128)
    class Oubli(BaseModel): nom:str=Field(min_length=1,max_length=200)
    class Nouveau(BaseModel): jeton:str=Field(min_length=20,max_length=100); mdp:str=Field(min_length=10,max_length=128)
    class Change(BaseModel):
        actuel:str=Field(min_length=1,max_length=128); mail:str|None=Field(None,max_length=200); mdp:str|None=Field(None,min_length=10,max_length=128)
        @field_validator('mail')
        @classmethod
        def m(cls,v): return _mail(v) if v else None
    class Confirme(BaseModel): jeton:str=Field(min_length=20,max_length=100)
    class Suppression(BaseModel): actuel:str=Field(min_length=1,max_length=128)
    class Role(BaseModel): role:Literal['utilisateur','contributeur','admin']
    class Invitation(BaseModel): role:Literal['utilisateur','contributeur']='utilisateur'; note:str=Field('',max_length=60)
    def pose(rep,uid): rep.set_cookie(COOKIE,session(uid),max_age=DUREE,path='/',secure=True,httponly=True,samesite='strict')
    def moi_ligne(): 
        with base() as c: return c.execute('select * from users where id=?',(moi.get(),)).fetchone()
    def exige(actuel):
        if LOCAL: raise HTTPException(400,'Pas de compte en usage local.')
        u=moi_ligne()
        if not limite(('mdp',u['id']),10,900): trop()
        if not verifie_mdp(actuel,u['mdp']): raise HTTPException(403,'Mot de passe actuel incorrect.')
        return u
    def efface(c,i):
        for t in('armes','cartouches','etuis','tirs','simulations','plans','balles','lunettes','cibles','configs'): c.execute(f'delete from {t} where proprietaire=?',(i,))
        c.execute('delete from invitations where par=? and utilise is null',(i,)); c.execute('delete from users where id=?',(i,))
    def admin(super_=False):
        '''Le role est relu dans la base a chaque requete : un changement agit tout de suite.'''
        if LOCAL: raise HTTPException(404,"Pas d'administration en usage local.")
        u=moi_ligne()
        if u['role'] not in(('superadmin',) if super_ else('admin','superadmin')): raise HTTPException(403,'Réservé au super administrateur.' if super_ else 'Réservé aux administrateurs.')
        return u
    def cible(c,i,u):
        x=c.execute('select * from users where id=?',(i,)).fetchone()
        if not x: raise HTTPException(404,'Utilisateur introuvable.')
        if x['id']==u['id'] or x['role']=='superadmin': raise HTTPException(403,'Ce compte ne peut pas être modifié ici.')
        return x
    @app.get('/api/admin/utilisateurs')
    def utilisateurs():
        admin()
        with base() as c: return [dict(id=r['id'],nom=r['nom'],role=r['role'],cree=r['cree'][:10],verifie=bool(r['verifie']),series=r['n'],partagees=r['p'] or 0) for r in c.execute("select u.*,count(t.id) n,sum(json_extract(t.donnees,'$.partage')) p from users u left join tirs t on t.proprietaire=u.id group by u.id order by u.id")]
    @app.put('/api/admin/utilisateurs/{i}/role')
    def role(i:int,d:Role):
        u=admin()
        with base() as c:
            c.execute('begin immediate'); x=cible(c,i,u)
            if u['role']!='superadmin' and 'admin' in(x['role'],d.role): raise HTTPException(403,'Seul le super administrateur peut nommer ou retirer un administrateur.')
            c.execute('update users set role=? where id=?',(d.role,i))
            if x['role']=='admin' and d.role!='admin': c.execute('delete from invitations where par=? and utilise is null',(i,))
        return dict(ok=True)
    @app.post('/api/admin/utilisateurs/{i}/virer')
    def virer(i:int,d:Suppression):
        u=admin(True); exige(d.actuel)
        with base() as c: c.execute('begin immediate'); cible(c,i,u); efface(c,i)
        return dict(ok=True)
    @app.get('/api/admin/calcul')
    def calcul_():
        admin(); import repartition; return dict(repartition.etat(),demo=demo.etat()|stats.demo_jour())
    @app.get('/api/admin/stats')
    def stats_():
        admin(); return stats.etat()
    @app.get('/api/admin/invitations')
    def invitations():
        admin()
        with base() as c: return [dict(id=r['id'],role=r['role'],note=r['note'],par=r['nom'],cree=r['cree'][:10],expire=r['expire'] and time.strftime('%Y-%m-%d',time.localtime(r['expire'])),perime=bool(r['expire'] and r['expire']<time.time()),utilise=r['utilise']) for r in c.execute('select i.*,u.nom from invitations i left join users u on u.id=i.par order by i.id desc')]
    @app.post('/api/admin/invitations')
    def invite(d:Invitation):
        u=admin()
        with base() as c:
            if c.execute('select count(*) from invitations where utilise is null').fetchone()[0]>=50: raise HTTPException(422,'Trop de codes en attente : annule ceux qui ne servent plus.')
            k=nouveau_code(c,d.role,d.note.strip(),u['id'])
        return dict(code=k)      # montre une seule fois : seule l'empreinte est gardee
    @app.delete('/api/admin/invitations/{i}')
    def annule(i:int):
        admin()
        with base() as c:
            if not c.execute("update invitations set utilise='' where id=? and utilise is null",(i,)).rowcount: raise HTTPException(404,'Code introuvable ou déjà utilisé.')
        return dict(ok=True)
    @app.get('/api/compte/etat')
    def etat(req:Request):
        if LOCAL: return dict(local=True,connecte=True,partage=True,discord=DISCORD)
        u=moi_ligne() if moi.get() else None
        return dict(local=False,connecte=bool(u),nom=u and u['nom'],mail=u and u['mail'],verifie=bool(u and u['verifie']),role=u and u['role'],partage=bool(u and u['role'] in PARTAGE),discord=DISCORD if u else '',courriel=COURRIEL,inscription_libre=LIBRE,demo_ouverte=demo.ACTIVE,demo=bool(demo.ACTIVE and not u and req.cookies.get(demo.COOKIE)),demo_reste=demo.reste(ip(req)),demo_max=demo.PAR_IP['/api/simuler'])
    @app.post('/api/compte/demo')
    def ouvre_demo(d:Averti,rep:Response):
        if LOCAL or not demo.ACTIVE: raise HTTPException(404,'La démo est fermée pour le moment.')
        rep.set_cookie(demo.COOKIE,'1',path='/',secure=True,httponly=True,samesite='strict'); return dict(ok=True)      # aucune valeur secrete : la limite porte sur l'adresse IP
    @app.post('/api/compte/inscription')
    def inscription(d:Inscription,req:Request,rep:Response,fond:BackgroundTasks):
        if LOCAL: raise HTTPException(400,'Pas de compte en usage local.')
        if not limite(('ins',ip(req)),15,3600): trop()
        if d.site: return dict(ok=True)
        code=d.invitation.strip().lower(); libre=LIBRE and not code; k='libre:'+secrets.token_hex(16) if libre else _h(code)
        with base() as c:
            if libre:
                if c.execute('select 1 from users where nom=? or mail=?',(d.nom,d.mail)).fetchone(): raise HTTPException(409,"Ce nom d'utilisateur ou cette adresse est déjà pris.")
            elif not c.execute('select 1 from invitations where code=?',(k,)).fetchone(): raise HTTPException(403,"Code d'invitation inconnu.")
        if libre and not limite(('libre',demo._groupe(ip(req))),LIBRES_IP,86400): raise HTTPException(429,'Plusieurs comptes ont déjà été créés aujourd’hui depuis cette connexion. Réessaie demain.')
        if libre and not limite(('libre-tout',),LIBRES_JOUR,86400): raise HTTPException(429,'Beaucoup d’inscriptions aujourd’hui. Réessaie demain.')
        h=hache(d.mdp)
        with base() as c:
            c.execute('begin immediate')
            i=dict(utilise=None,expire=None,role='utilisateur',id=0) if libre else c.execute('select * from invitations where code=?',(k,)).fetchone()
            if not i or i['utilise'] is not None: raise HTTPException(403,"Ce code d'invitation a déjà servi.")
            if i['expire'] and i['expire']<time.time(): raise HTTPException(403,"Ce code d'invitation a expiré. Demandes-en un autre.")
            if c.execute('select 1 from users where nom=? or mail=?',(d.nom,d.mail)).fetchone(): raise HTTPException(409,"Ce nom d'utilisateur ou cette adresse est déjà pris.")
            u=c.execute('insert into users(nom,mail,mdp,invitation,role,averti) values(?,?,?,?,?,current_timestamp)',(d.nom,d.mail,h,k,i['role'])).lastrowid
            c.execute('update invitations set utilise=? where id=?',(d.nom,i['id']))      # definitif : un compte vire ne peut pas revenir avec son code
            if INVIT and k==_h(INVIT[0]):
                for t in('armes','cartouches','etuis','tirs','simulations','plans','balles','lunettes','cibles','configs'): c.execute(f'update {t} set proprietaire=? where proprietaire=0',(u,))
        if COURRIEL: fond.add_task(envoie_confirme,u,d.mail,d.nom,True)
        pose(rep,u); return dict(ok=True)
    @app.post('/api/compte/connexion')
    def connexion(d:Connexion,req:Request,rep:Response):
        if LOCAL: raise HTTPException(400,'Pas de compte en usage local.')
        n=d.nom.strip()
        if not limite(('ip',ip(req)),20,900) or not limite(('nom',n.lower()),20,900): trop()
        with base() as c: u=c.execute('select * from users where nom=? or mail=?',(n,n)).fetchone()
        if not verifie_mdp(d.mdp,u['mdp'] if u else None): raise HTTPException(403,"Nom d'utilisateur ou mot de passe incorrect.")
        pose(rep,u['id']); return dict(ok=True)
    @app.post('/api/compte/deconnexion')
    def deconnexion(req:Request,rep:Response):
        with base() as c: c.execute('delete from sessions where jeton=?',(_h(req.cookies.get(COOKIE) or ''),))
        [rep.delete_cookie(k,path='/',secure=True,httponly=True,samesite='strict') for k in(COOKIE,demo.COOKIE)]; return dict(ok=True)
    @app.post('/api/compte/oubli')
    def oubli(d:Oubli,req:Request,fond:BackgroundTasks):
        if not limite(('oubli',ip(req)),6,3600): trop()
        if not COURRIEL: raise HTTPException(503,"L'envoi de courriel n'est pas encore activé. Demande un lien à l'administrateur du site.")
        n=d.nom.strip()
        with base() as c: u=c.execute('select * from users where nom=? or mail=?',(n,n)).fetchone()
        if u and limite(('oubli-u',u['id']),3,3600): fond.add_task(lambda:envoie(u['mail'],u['nom'],lien(u['id'])))
        return dict(ok=True)      # meme reponse que le compte existe ou non
    @app.post('/api/compte/nouveau')
    def nouveau(d:Nouveau,req:Request):
        if not limite(('nouv',ip(req)),15,3600): trop()
        h=hache(d.mdp)
        with base() as c:
            c.execute('begin immediate'); r=c.execute('select user from relances where jeton=? and expire>?',(_h(d.jeton),time.time())).fetchone()
            if not r: raise HTTPException(403,'Ce lien a expiré ou a déjà servi. Demandes-en un nouveau.')
            c.execute('update users set mdp=? where id=?',(h,r['user'])); c.execute('delete from relances where user=?',(r['user'],)); c.execute('delete from sessions where user=?',(r['user'],))
        return dict(ok=True)
    @app.post('/api/compte/confirmer')
    def confirmer(d:Confirme,req:Request):
        if not limite(('conf',ip(req)),15,3600): trop()
        with base() as c:
            r=c.execute('select user,mail from confirmations where jeton=? and expire>?',(_h(d.jeton),time.time())).fetchone()
            n=c.execute('update users set verifie=1 where id=? and mail=?',(r['user'],r['mail'])).rowcount if r else 0
            if not n: raise HTTPException(403,'Ce lien a expiré ou a déjà servi. Connecte-toi pour en demander un autre.')
            c.execute('delete from confirmations where user=?',(r['user'],))
        return dict(ok=True)
    @app.post('/api/compte/renvoyer')
    def renvoyer(fond:BackgroundTasks):
        if LOCAL: raise HTTPException(400,'Pas de compte en usage local.')
        u=moi_ligne()
        if u['verifie']: return dict(ok=True)
        if not COURRIEL: raise HTTPException(503,"L'envoi de courriel n'est pas activé.")
        if not limite(('renv',u['id']),3,3600): trop()
        fond.add_task(envoie_confirme,u['id'],u['mail'],u['nom'],False); return dict(ok=True)
    @app.post('/api/compte/modifier')
    def modifier(d:Change,rep:Response,fond:BackgroundTasks):
        u=exige(d.actuel); h=hache(d.mdp) if d.mdp else u['mdp']
        with base() as c:
            if d.mail and c.execute('select 1 from users where mail=? and id<>?',(d.mail,u['id'])).fetchone(): raise HTTPException(409,'Cette adresse est déjà utilisée.')
            neuf=bool(d.mail) and d.mail.lower()!=u['mail'].lower()
            if neuf and not limite(('adresse',u['id']),5,86400): raise HTTPException(429,'Tu as déjà changé plusieurs fois d’adresse aujourd’hui. Réessaie demain.')      # chaque changement envoie un mail
            c.execute('update users set mail=?,mdp=?,verifie=? where id=?',(d.mail or u['mail'],h,0 if neuf else u['verifie'],u['id'])); c.execute('delete from relances where user=?',(u['id'],))
            if d.mdp: c.execute('delete from sessions where user=?',(u['id'],))
        if neuf and COURRIEL: fond.add_task(envoie_confirme,u['id'],d.mail,u['nom'],False)
        if d.mdp: pose(rep,u['id'])      # les autres appareils sont deconnectes
        return dict(ok=True)
    @app.post('/api/compte/supprimer')
    def supprimer(d:Suppression,rep:Response):
        u=exige(d.actuel)
        if u['role']=='superadmin': raise HTTPException(403,'Le super administrateur ne peut pas supprimer son compte : le site resterait sans responsable.')
        with base() as c: efface(c,u['id'])
        rep.delete_cookie(COOKIE,path='/',secure=True,httponly=True,samesite='strict'); return dict(ok=True)
if __name__=='__main__':
    with base() as c: L=c.execute('select * from users order by id').fetchall()
    if sys.argv[1:]==['liste']: [print(u['id'],u['nom'],u['role'],u['cree']) for u in L]; print(len(L),'compte(s)')
    elif len(sys.argv)==3 and sys.argv[1]=='superadmin':
        with base() as c:
            c.execute("update users set role='admin' where role='superadmin' and nom<>?",(sys.argv[2],)); print('ok' if c.execute("update users set role='superadmin' where nom=?",(sys.argv[2],)).rowcount else sys.exit('Compte introuvable'))
    elif len(sys.argv)==3 and sys.argv[1]=='inviter':      # code de simple utilisateur, 30 jours, une fois ; l'argument est la note visible dans l'administration
        a='abcdefghjkmnpqrstuvwxyz23456789'; k='-'.join(''.join(secrets.choice(a) for _ in range(4)) for _ in range(4)); par=next((u['id'] for u in L if u['role']=='superadmin'),None)
        with base() as c: c.execute('insert into invitations(code,note,par,expire) values(?,?,?,?)',(_h(k),sys.argv[2][:80],par,time.time()+30*86400))
        print(k)
    elif len(sys.argv)==3 and sys.argv[1]=='lien':
        u=next((u for u in L if u['nom'].lower()==sys.argv[2].lower()),None); print(lien(u['id']) if u else 'Compte introuvable')
    else: print(__doc__)
