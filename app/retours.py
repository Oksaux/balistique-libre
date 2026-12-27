"""Suggestions et signalements de bug des membres : chacun voit les siens, les administrateurs voient tout et repondent."""
from typing import Literal
from fastapi import BackgroundTasks,HTTPException
from pydantic import BaseModel,Field
import comptes
from comptes import LOCAL,base,limite,moi
STATUTS=('nouveau','etude','fait','refuse'); PAR_JOUR,OUVERTS=10,30
class Retour(BaseModel):
    type:Literal['bug','idee']; titre:str=Field(min_length=3,max_length=100); texte:str=Field(min_length=10,max_length=3000)
    page:str=Field('',max_length=60); navigateur:str=Field('',max_length=300); simulation:str=Field('',max_length=1500)      # joints seulement si l'utilisateur coche
class Suivi(BaseModel): statut:Literal['nouveau','etude','fait','refuse']; reponse:str=Field('',max_length=2000)
def installe(app):
    def ligne():
        if LOCAL: raise HTTPException(404,'Pas de compte en usage local.')
        with base() as c: return c.execute('select * from users where id=?',(moi.get(),)).fetchone()
    def admin():
        u=ligne()
        if u['role'] not in('admin','superadmin'): raise HTTPException(403,'Réservé aux administrateurs.')
    @app.get('/api/retours')
    def miens():
        u=ligne()
        with base() as c: return [dict(r) for r in c.execute('select id,type,titre,texte,page,navigateur,simulation,statut,reponse,substr(cree,1,10) cree from retours where user=? order by id desc',(u['id'],))]
    @app.post('/api/retours')
    def ajoute(d:Retour,fond:BackgroundTasks):
        u=ligne(); titre=' '.join(d.titre.split()); texte=d.texte.strip()
        if len(titre)<3 or len(texte)<10: raise HTTPException(422,'Écris un titre et quelques mots d’explication.')
        with base() as c:
            if c.execute("select count(*) from retours where user=? and statut in('nouveau','etude')",(u['id'],)).fetchone()[0]>=OUVERTS: raise HTTPException(422,'Tu as déjà beaucoup de messages en attente : laisse-nous le temps d’y répondre.')
        if not limite(('retour',u['id']),PAR_JOUR,86400): raise HTTPException(429,f'Limite de {PAR_JOUR} messages par jour atteinte. Reviens demain.')
        with base() as c:
            i=c.execute('insert into retours(user,type,titre,texte,page,navigateur,simulation) values(?,?,?,?,?,?,?)',(u['id'],d.type,titre,texte,d.page,d.navigateur,d.simulation)).lastrowid
            s=c.execute("select * from users where role='superadmin' and verifie=1").fetchone()
        if s and s['id']!=u['id'] and comptes.COURRIEL: fond.add_task(comptes.poste,s['mail'],'Balistique libre : '+('un bug signalé' if d.type=='bug' else 'une nouvelle idée'),f"{u['nom']} a envoyé un message : {titre}\n\n{texte}\n\nPour répondre : {comptes.URL}/admin.html\n")
        return dict(id=i)
    @app.delete('/api/retours/{i}')
    def retire(i:int):
        u=ligne()
        with base() as c:
            if not c.execute('delete from retours where id=? and user=?',(i,u['id'])).rowcount: raise HTTPException(404,'Message introuvable.')
        return dict(ok=True)
    @app.get('/api/admin/retours')
    def tous():
        admin()
        with base() as c: return [dict(r) for r in c.execute("select r.id,type,titre,texte,page,navigateur,simulation,statut,reponse,substr(r.cree,1,10) cree,u.nom par from retours r join users u on u.id=r.user order by statut in('fait','refuse'),r.id desc limit 500")]
    @app.put('/api/admin/retours/{i}')
    def suit(i:int,d:Suivi):
        admin()
        with base() as c:
            if not c.execute('update retours set statut=?,reponse=? where id=?',(d.statut,d.reponse.strip(),i)).rowcount: raise HTTPException(404,'Message introuvable : il a peut-être été retiré.')
        return dict(ok=True)
