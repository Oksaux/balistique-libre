"""Demandes d'acces envoyees depuis l'accueil par des personnes sans code. Un administrateur accepte (un code part par mail) ou refuse (la demande est effacee).
Rien n'est envoye a l'adresse saisie avant l'accord d'un administrateur : le formulaire ne peut pas servir a ecrire a quelqu'un d'autre."""
import time
from fastapi import BackgroundTasks,HTTPException,Request
from pydantic import BaseModel,Field,field_validator
import comptes,langue
from comptes import LOCAL,base,limite,moi
PAR_IP,PAR_JOUR,ATTENTE=3,40,200; GARDE=90      # par adresse et par jour ; pour tout le site ; demandes en attente ; jours de conservation
class Demande(BaseModel):
    nom:str=Field(min_length=2,max_length=40); mail:str=Field(max_length=200); texte:str=Field(min_length=20,max_length=1000)
    site:str=Field('',max_length=200)      # champ cache : seul un robot le remplit
    @field_validator('mail')
    @classmethod
    def _m(cls,v): return comptes.mail_valide(v)
def _table(c): c.execute("create table if not exists demandes(id integer primary key autoincrement,nom text not null,mail text not null unique collate nocase,texte text not null,langue text not null default 'fr',cree real not null,acceptee real)"); c.execute('delete from demandes where cree<?',(time.time()-GARDE*86400,))
def installe(app):
    def admin():
        if LOCAL: raise HTTPException(404,"Pas d'administration en usage local.")
        with base() as c: u=c.execute('select * from users where id=?',(moi.get(),)).fetchone()
        if not u or u['role'] not in('admin','superadmin'): raise HTTPException(403,'Réservé aux administrateurs.')
        return u
    @app.post('/api/compte/demande')
    def demande(d:Demande,req:Request,fond:BackgroundTasks):
        if LOCAL: raise HTTPException(404,'Pas de compte en usage local.')
        nom,texte=' '.join(d.nom.split()),d.texte.strip(); ok=dict(ok=True)      # meme reponse dans tous les cas : ne dit pas si une adresse est connue
        if len(nom)<2 or len(texte)<20: raise HTTPException(422,'Indique un prénom ou un pseudo, et présente-toi en quelques mots (20 caractères au moins).')
        if d.site: return ok
        if not limite(('dem',comptes.ip(req)),PAR_IP,86400): raise HTTPException(429,'Tu as déjà envoyé plusieurs demandes aujourd’hui. Réessaie demain.')
        if not limite(('dem-tout',),PAR_JOUR,86400): raise HTTPException(429,'Beaucoup de demandes aujourd’hui. Réessaie demain.')
        with base() as c:
            _table(c)
            if c.execute('select count(*) from demandes where acceptee is null').fetchone()[0]>=ATTENTE: raise HTTPException(429,'Trop de demandes sont en attente. Réessaie dans quelques jours.')
            if c.execute('select 1 from users where mail=?',(d.mail,)).fetchone() or not c.execute('insert or ignore into demandes(nom,mail,texte,langue,cree) values(?,?,?,?,?)',(nom,d.mail,texte,langue.langue.get(),time.time())).rowcount: return ok
            s=c.execute("select * from users where role='superadmin' and verifie=1").fetchone()
        if s and comptes.COURRIEL: fond.add_task(comptes.poste,s['mail'],"Balistique libre : une demande d'accès",f"{nom} demande un accès.\n\n{texte}\n\nPour accepter ou refuser : {comptes.URL}/admin.html\n")
        return ok
    @app.get('/api/admin/demandes')
    def liste():
        admin(); j=lambda t:t and time.strftime('%Y-%m-%d',time.localtime(t))
        with base() as c: _table(c); return [dict(id=r['id'],nom=r['nom'],mail=r['mail'],texte=r['texte'],cree=j(r['cree']),acceptee=j(r['acceptee'])) for r in c.execute('select * from demandes order by acceptee is not null,id')]
    @app.post('/api/admin/demandes/{i}/accepter')
    def accepte(i:int):
        u=admin()
        with base() as c:
            c.execute('begin immediate'); r=c.execute('select * from demandes where id=? and acceptee is null',(i,)).fetchone()
            if not r: raise HTTPException(404,'Demande introuvable ou déjà traitée.')
            k=comptes.nouveau_code(c,'utilisateur',r['nom'],u['id']); c.execute('update demandes set acceptee=? where id=?',(time.time(),i))
        l=f'{comptes.URL}/accueil.html#code={k}'      # apres le # : jamais transmis au serveur ni journalise
        if r['langue']=='en': s,t='Balistique libre: your access',f"Hello {r['nom']},\n\nYour access request has been accepted. To create your account, open this link (valid for 30 days, once only):\n{l}\n\nYour invitation code: {k}\n\nIf you did not ask for this, ignore this message.\n"
        else: s,t='Balistique libre : ton accès',f"Bonjour {r['nom']},\n\nTa demande d'accès est acceptée. Pour créer ton compte, ouvre ce lien (valable 30 jours, une seule fois) :\n{l}\n\nTon code d'invitation : {k}\n\nSi tu n'as rien demandé, ignore ce message.\n"
        return dict(code=k,mail=r['mail'],envoye=bool(comptes.COURRIEL and comptes.poste(r['mail'],s,t)))
    @app.delete('/api/admin/demandes/{i}')
    def efface(i:int):
        admin()
        with base() as c:
            _table(c)
            if not c.execute('delete from demandes where id=?',(i,)).rowcount: raise HTTPException(404,'Demande introuvable ou déjà traitée.')
        return dict(ok=True)
