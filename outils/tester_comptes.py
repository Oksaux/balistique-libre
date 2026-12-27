#!/usr/bin/env python3
"""Tests des comptes sur une instance jetable (base temporaire). Usage : .venv/bin/python outils/tester_comptes.py"""
import json,os,sqlite3,subprocess,sys,tempfile,time,urllib.request as u,urllib.error,re
from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=tempfile.mkdtemp(); DB=T+'/t.db'; B='http://127.0.0.1:8324'; ok=ko=0
A=dict(nom='AR',calibre='300blk',type='semi-auto',canon_mm=266.7,pas_mm=203.2,pas_source='cip')
os.mkdir(T+'/m'); c=sqlite3.connect(DB); [c.execute(f'create table {t}(id integer primary key autoincrement,cree text default current_timestamp,donnees text not null)') for t in('armes','cartouches','etuis')]; c.execute('insert into armes(donnees) values(?)',(json.dumps(dict(A,nom='ancienne')),)); c.commit(); c.close()
env=dict(os.environ,ARMES_DB=DB,INVITATIONS='code-un,code-deux,code-trois',COURRIEL_DOSSIER=T+'/m',PYTHONDONTWRITEBYTECODE='1'); env.pop('SANS_COMPTE',None)
p=subprocess.Popen([str(R/'.venv/bin/uvicorn'),'--app-dir',str(R/'app'),'serveur:app','--port','8324'],env=env,stderr=open(T+'/log','w'),stdout=subprocess.DEVNULL)
def q(m,x,b=None,j=None,ip='1.1.1.1',**h):
    H={'X-Forwarded-For':ip,**{k.replace('_','-'):v for k,v in h.items()}}
    if b is not None: H.setdefault('Content-Type','application/json')
    if j: H['Cookie']='__Host-session='+j
    try: r=u.urlopen(u.Request(B+x,None if b is None else json.dumps(b).encode(),H,method=m),timeout=20)
    except urllib.error.HTTPError as e: r=e
    t=r.read().decode(); s=re.search(r'__Host-session=([^;]*)',r.headers.get('set-cookie') or ''); q.cookie=r.headers.get('set-cookie')
    try: t=json.loads(t)
    except ValueError: pass
    return r.status if hasattr(r,'status') else r.code,t,s and s[1]
def v(n,x):
    global ok,ko
    if x: ok+=1
    else: ko+=1
    print('  ok ' if x else 'ECHEC',n)
def mails(n):
    for _ in range(40):
        F=sorted(Path(T+'/m').iterdir())
        if len(F)>=n: break
        time.sleep(.05)
    return [f.read_text() for f in F]
conf=lambda m,**k:q('POST','/api/compte/confirmer',dict(jeton=m.split('#confirme=')[1].split()[0]),**k)[0]
ins=lambda n,k,ip='1.1.1.1',**d:q('POST','/api/compte/inscription',{**dict(nom=n,mail=n+'@example.org',mdp='motdepasse-'+n,invitation=k,averti=True),**d},ip=ip)
try:
    for _ in range(60):
        try: q('GET','/api/compte/etat'); break
        except Exception: time.sleep(.15)
    routes=['armes','cartouches','etuis?calibre=300blk','options','balles?calibre=300blk','tirs','references','simulations','plans']
    v('tout est ferme sans compte',all(q('GET','/api/'+r)[0]==401 for r in routes) and all(q('POST','/api/'+r,{})[0]==401 for r in('simuler','geometrie','vol','armes','tirs','correction','simulations','plans')))
    dm=lambda m,x,b=None,ip='9.9.9.9',**h:q(m,x,b,ip=ip,Cookie='__Host-demo=1',**h); ds=dict(calibre='308win',poudre='Vihtavuori N140',balle_gr=168,charge_g=2.7,canon_mm=600,col_mm=71)
    v('demo : cookie pose sans compte',q('POST','/api/compte/demo',{})[0]==422 and q('POST','/api/compte/demo',dict(averti=False))[0]==422 and q('POST','/api/compte/demo',dict(averti=True))[0]==200 and '__Host-demo=1' in q.cookie and 'HttpOnly' in q.cookie)
    n0=lambda:[sqlite3.connect(DB).execute(f'select count(*),max(rowid) from {t}').fetchone() for t in('armes','cartouches','etuis','tirs','simulations','plans','users','sessions')]; q('GET','/api/armes',j='x'*43); av=n0()
    r=dm('POST','/api/simuler',ds); v('demo : simulation, options reduites, bibliotheque vide',r[0]==200 and r[1]['mesures'] is None and len(dm('GET','/api/options')[1]['calibres'])==4 and dm('GET','/api/armes')[1]==[] and dm('POST','/api/vol',dict(calibre='308win',balle_gr=168,v=800,v_min=780,v_max=820))[0]==200)
    v('demo : tout le reste est ferme',all(dm(m,x,b)[0]==403 for m,x,b in[('POST','/api/armes',A),('POST','/api/cartouches',{}),('POST','/api/simulations',dict(ds,nom='x')),('POST','/api/plans',{}),('POST','/api/tirs',{}),('GET','/api/tirs',None),('GET','/api/references',None),('GET','/api/plans/1/pdf',None),('GET','/api/balles?calibre=308win',None),('GET','/api/etuis?calibre=308win',None),('PUT','/api/armes/1',A),('DELETE','/api/armes/1',None),('GET','/api/admin/utilisateurs',None),('GET','/api/admin/calcul',None),('POST','/api/compte/modifier',{}),('POST','/api/compte/supprimer',{}),('POST','/api/compte/renvoyer',{}),('POST','/api/simuler',dict(ds,calibre='3006spring')),('POST','/api/vol',dict(calibre='3006spring',balle_gr=168,v=800,v_min=780,v_max=820)),('POST','/api/correction',dict(v=800,calibre='3006spring',balle_gr=168,zero=100,dist=200))]))
    v('demo : arme d un membre inaccessible',dm('POST','/api/simuler',dict(ds,arme_id=1))[0] in(404,422)); v('demo : ouvrier et autre origine refuses',dm('POST','/api/ouvrier',{})[0]==403 and dm('POST','/api/simuler',ds,Origin='https://mal.example')[0]==403)
    with ThreadPoolExecutor(8) as x: L=[z[0] for z in x.map(lambda _:dm('POST','/api/simuler',ds,ip='9.9.9.8'),range(26))]
    v('demo : 20 par adresse, meme en rafale',L.count(200)==20 and L.count(429)==6); v('demo : une autre adresse passe, adresse inventee devant ignoree',dm('POST','/api/simuler',ds,ip='9.9.9.7')[0]==200 and dm('POST','/api/simuler',ds,ip='5.5.5.5, 9.9.9.8')[0]==429)
    L=[dm('POST','/api/simuler',ds,ip=f'2001:db8:1:2::{i:x}')[0] for i in range(1,23)]; v('demo : un reseau IPv6 compte pour un',L.count(200)==20); v('demo : aucune ecriture',n0()==av); v('demo : etat',(lambda e:e['demo'] and not e['connecte'] and e['demo_reste']==0)(dm('GET','/api/compte/etat',ip='9.9.9.8')[1]))
    v('session inventee refusee',q('GET','/api/armes',j='x'*43)[0]==401)
    v('mauvais code',ins('zoe','faux')[0]==403); v('mot de passe court',ins('zoe','code-un',mdp='court')[0]==422); v('mail invalide',ins('zoe','code-un',mail='a@b')[0]==422 and ins('zoe','code-un',mail='a@b.fr\nBcc: x@y.fr')[0]==422); v('nom invalide',ins('<b>x','code-un')[0]==422)
    v('inscription sans accepter l avertissement refusee',ins('zoe','code-un',averti=False)[0]==422 and ins('zoe','code-un',averti=None)[0]==422)
    s,_,a=ins('Alpha','code-un'); v('date d acceptation gardee',sqlite3.connect(DB).execute("select averti from users where nom='Alpha'").fetchone()[0]); v('compte 1',s==200 and a); v('cookie protege',all(w in q.cookie for w in('HttpOnly','Secure','SameSite=strict','Path=/')))
    v('le compte 1 reprend les anciennes donnees',[x['nom'] for x in q('GET','/api/armes',j=a)[1]]==['ancienne'])
    m=mails(1); v('mail de creation envoye a la bonne adresse',len(m)==1 and m[0].startswith('Alpha@example.org\n') and 'compte est créé' in m[0] and 'motdepasse' not in m[0]); et=lambda:q('GET','/api/compte/etat',j=a)[1]['verifie']
    v('confirmation, sans etre connecte',et() is False and conf(m[0])==200 and et() is True); v('lien de confirmation a usage unique',conf(m[0])==403)
    v('renvoi inutile si deja confirme',q('POST','/api/compte/renvoyer',{},j=a)[0]==200 and len(mails(1))==1); v('renvoi exige une connexion',q('POST','/api/compte/renvoyer',{})[0]==401)
    q('POST','/api/compte/modifier',dict(actuel='motdepasse-Alpha',mail='faute@example.org'),j=a); m=mails(2); q('POST','/api/compte/modifier',dict(actuel='motdepasse-Alpha',mail='alpha@example.org'),j=a); n=mails(3)
    v('changement d adresse : a reconfirmer, ancien lien sans effet',len(n)==3 and n[1].startswith('faute@') and et() is False and conf(n[1])==403 and et() is False and conf(n[2])==200 and et() is True)
    v('code deja utilise',ins('autre','code-un')[0]==403); v('nom deja pris (casse)',ins('alpha','code-deux',mail='z@example.org')[0]==409); v('mail deja pris',ins('beta','code-deux',mail='ALPHA@example.org')[0]==409)
    subprocess.run([sys.executable,str(R/'app/comptes.py'),'superadmin','Alpha'],env=env,capture_output=True); v('super admin nomme depuis le serveur',q('GET','/api/compte/etat',j=a)[1]['role']=='superadmin')
    s,_,b=ins('beta','code-deux'); v('compte 2, bibliotheque vide',s==200 and q('GET','/api/armes',j=b)[1]==[])
    i=q('POST','/api/armes',A,j=a)[1]['id']; car=dict(nom='c',calibre='300blk',balle_gr=220,poudre='Vihtavuori N110',charge_g=.5,col_mm=55); k=q('POST','/api/cartouches',car,j=a)[1]['id']; e=q('POST','/api/etuis',dict(nom='e',calibre='300blk',etui_gr=24),j=a)[1]['id']
    v('B ne voit rien de A',q('GET','/api/armes',j=b)[1]==[] and q('GET','/api/cartouches',j=b)[1]==[] and q('GET','/api/etuis?calibre=300blk',j=b)[1]['miens']==[])
    v('B ne peut ni modifier ni supprimer',q('PUT',f'/api/armes/{i}',A,j=b)[0]==404 and q('DELETE',f'/api/armes/{i}',j=b)[0]==404 and q('PUT',f'/api/cartouches/{k}',car,j=b)[0]==404 and q('DELETE',f'/api/cartouches/{k}',j=b)[0]==404 and q('DELETE',f'/api/etuis/{e}',j=b)[0]==404)
    sim=dict(calibre='300blk',poudre='Vihtavuori N110',balle_gr=220,charge_g=.5,canon_mm=267,col_mm=55); v("B ne peut pas simuler avec l'arme de A",q('POST','/api/simuler',dict(sim,arme_id=i),j=b)[0]==404 and q('POST','/api/simuler',dict(sim,arme_id=i,cartouche_id=k),j=a)[0]==200)
    v('A a toujours tout',len(q('GET','/api/armes',j=a)[1])==2 and len(q('GET','/api/cartouches',j=a)[1])==1)
    tir=dict(arme_id=i,cartouche_id=k,date='2026-12-20',chrono='radar',vitesses=[300,302,298,301,299],temp=15,notes='secret-note',lot='secret-lot',partage=False)
    s,d,_=q('POST','/api/tirs',tir,j=a); tid=d.get('id'); z=q('GET','/api/tirs',j=a)[1]; v('serie enregistree et analysee',s==200 and len(z)==1 and z[0]['analyse']['v0']==300 and z[0]['analyse']['n']==5)
    ms=lambda j,**e:q('POST','/api/simuler',dict(sim,**e),j=j)[1]['mesures']; base_=q('POST','/api/simuler',sim,j=b)[1]
    v('serie privee : utile a A, invisible et sans effet pour B',ms(a)['series']==1 and ms(b) is None and q('GET','/api/tirs',j=b)[1]==[] and q('GET','/api/references',j=b)[1]==[])
    v('B ne peut ni modifier ni supprimer la serie de A',q('PUT',f'/api/tirs/{tid}',tir,j=b)[0]==404 and q('DELETE',f'/api/tirs/{tid}',j=b)[0]==404 and q('POST','/api/tirs',tir,j=b)[0]==404)
    # armes de poing : fiches et carnet, aucun calcul
    kc=dict(car,contacts={str(i):55.1}); C=lambda x,j=a:q('PUT',f'/api/cartouches/{k}',x,j=j)[0]; jr=lambda x:q('POST','/api/simuler',dict(sim,contact_mm=x),j=a)[1]; N0=jr(None)
    r=[jr(x) for x in(54.7,55.1,55.3,55.8)]; niv=lambda z:[y['niveau'] for y in z['alertes'] if 'des rayures (jeu' in y['texte'] or 'contact des rayures' in y['texte'] or 'dans les rayures' in y['texte']]
    v('rayures : jeu et avertissements, calcul inchange',[z['jeu'] for z in r]==[-.3,.1,.3,.8] and [niv(z) for z in r]==[['critique'],['critique'],['attention'],[]] and N0['jeu'] is None and niv(N0)==[] and all((z['vitesse'],z['pression'],z['p_max'])==(N0['vitesse'],N0['pression'],N0['p_max']) for z in r))
    v('rayures : longueur ou arme absurde refusee',C(dict(car,contacts={str(i):30}))==422 and C(dict(car,contacts={str(i):90}))==422 and C(dict(car,contacts={'x':55.1}))==422 and C(kc)==200)
    s,d,_=q('POST','/api/simulations',dict(sim,nom='ray',arme_id=i,cartouche_id=k),j=a); z=next(x for x in q('GET','/api/simulations',j=a)[1] if x['id']==d['id']); v('rayures : la simulation gardee reprend la mesure de cette arme',s==200 and z['recette']['contact_mm']==55.1 and any('contact des rayures' in y['texte'] for y in z['resume']['alertes']))
    a2=q('POST','/api/armes',A,j=a)[1]['id']; s,d2,_=q('POST','/api/simulations',dict(sim,nom='ray2',arme_id=a2,cartouche_id=k,contact_mm=55.1),j=a); z=next(x for x in q('GET','/api/simulations',j=a)[1] if x['id']==d2['id']); v("rayures : la mesure d'une arme ne sert jamais a une autre",z['recette']['contact_mm'] is None and not any('contact des rayures' in y['texte'] for y in z['resume']['alertes']))
    [q('DELETE',f"/api/simulations/{x}",j=a) for x in(d['id'],d2['id'])]; q('DELETE',f'/api/armes/{a2}',j=a); C(car)
    pa=dict(A,nom='poing',calibre='9luger',canon_mm=102,type='semi-auto'); pc=dict(nom='pc',calibre='9luger',balle_gr=124,poudre='Vihtavuori N340',charge_g=.2,col_mm=29); P=lambda r,x,m='POST':q(m,'/api/'+r,x,j=a)
    s,d,_=P('armes',pa); pi=d.get('id'); v('poing : canon court accepte, refuse pour un fusil',s==200 and P('armes',dict(pa,canon_mm=30))[0]==422 and P('armes',dict(A,canon_mm=102))[0]==422 and P('armes',dict(pa,type='revolver',calibre='357mag'))[0]==200)
    s,d,_=P('cartouches',pc); pk=d.get('id'); v('poing : cartouche acceptee, poudres separees, longueur absurde refusee',s==200 and P('cartouches',dict(pc,poudre='Vihtavuori N140'))[0]==422 and P('cartouches',dict(car,poudre='Vectan A1'))[0]==422 and P('cartouches',dict(pc,col_mm=40))[0]==422 and P('cartouches',dict(pc,balle_gr=300))[0]==422)
    ps=dict(calibre='9luger',poudre='Vihtavuori N340',balle_gr=124,charge_g=.2,canon_mm=102,col_mm=29); r=[P('simuler',dict(ps,**e)) for e in({},dict(canon_mm=267),dict(poudre='Vihtavuori N110',canon_mm=267),dict(arme_id=pi,cartouche_id=pk))]; v('poing : tout calcul refuse, avec la raison',all(x[0]==422 and 'arme de poing' in x[1]['detail'] for x in r)); v('fusil : canon trop court refuse',P('simuler',dict(sim,canon_mm=102))[0]==422)
    r=P('simulations',dict(ps,nom='x')); v('poing : ni simulation gardee, ni plan',r[0]==422 and len(q('GET','/api/simulations',j=a)[1])==0)
    pt=dict(tir,arme_id=pi,cartouche_id=pk,vitesses=[340,342,338]); s,d,_=P('tirs',pt); z=next(x for x in q('GET','/api/tirs',j=a)[1] if x['id']==d.get('id')); v('poing : serie notee, mesure sans comparaison',s==200 and z['analyse']['v0']==340 and z['analyse']['n']==3 and 'calc' not in z['analyse'])
    v('poing : privee par defaut, partagee sur demande',len(q('GET','/api/references',j=b)[1])==0 and P(f"tirs/{d['id']}",dict(pt,partage=True),'PUT')[0]==200 and [(x['calibre'],x['calc']) for x in q('GET','/api/references',j=b)[1]]==[('9luger',None)] and 'secret' not in json.dumps(q('GET','/api/references',j=b)[1]))
    v('poing : amorces, geometrie et correcteur repondent',q('GET','/api/amorces',j=a)[0]==200 and P('geometrie',dict(calibre='9luger',balle_gr=124,col_mm=29))[0]==200 and q('GET','/api/etuis?calibre=9luger',j=a)[0]==200 and P('vol',dict(calibre='9luger',balle_gr=124,v=340,v_min=335,v_max=345,bc=.15,loi='G1'))[0]==200)
    P(f"tirs/{d['id']}",None,'DELETE'); P(f'cartouches/{pk}',None,'DELETE'); [P(f"armes/{x['id']}",None,'DELETE') for x in q('GET','/api/armes',j=a)[1] if x['calibre'] in('9luger','357mag')]
    ub=next(x['id'] for x in q('GET','/api/admin/utilisateurs',j=a)[1] if x['nom']=='beta'); ua=next(x['id'] for x in q('GET','/api/admin/utilisateurs',j=a)[1] if x['nom']=='Alpha'); role=lambda i_,r_,j:q('PUT',f'/api/admin/utilisateurs/{i_}/role',dict(role=r_),j=j)[0]
    v('nouvel inscrit : simple utilisateur, aucun acces admin',q('GET','/api/compte/etat',j=b)[1]['role']=='utilisateur' and [q('GET','/api/admin/utilisateurs',j=b)[0],q('GET','/api/admin/invitations',j=b)[0],q('POST','/api/admin/invitations',{},j=b)[0],q('DELETE','/api/admin/invitations/3',j=b)[0],role(ub,'admin',b),q('POST',f'/api/admin/utilisateurs/{ua}/virer',dict(actuel='motdepasse-beta'),j=b)[0]]==[403]*6 and q('GET','/api/admin/utilisateurs')[0]==401)
    v('partage : B voit la reference et son calcul est recale',q('PUT',f'/api/tirs/{tid}',dict(tir,partage=True),j=a)[0]==200 and len(q('GET','/api/references',j=b)[1])==1 and abs(ms(b)['v']-300)<8 and ms(b)['v_max']-ms(b)['v_min']<base_['v_max']-base_['v_min'])
    v('ni notes, ni lot, ni arme, ni jour dans les references',not any(w in json.dumps(q('GET','/api/references',j=b)[1]) for w in('secret','AR','2026-12-20')))
    v('mesure plus rapide : pression relevee',ms(b)['p']>base_['pression'] and ms(b)['releve']); q('PUT',f'/api/tirs/{tid}',dict(tir,partage=True,vitesses=[260,261,259,260,260]),j=a); v('mesure plus lente : pression jamais abaissee',ms(b)['v']<base_['vitesse'] and ms(b)['p']==base_['pression'] and not ms(b)['releve']); q('PUT',f'/api/tirs/{tid}',dict(tir,partage=True),j=a)
    i2=q('POST','/api/armes',A,j=b)[1]['id']; k0=q('POST','/api/cartouches',car,j=b)[1]['id']; v('simple utilisateur : serie perso oui, partage non',q('POST','/api/tirs',dict(tir,arme_id=i2,cartouche_id=k0,partage=True),j=b)[0]==403); x0=q('POST','/api/tirs',dict(tir,arme_id=i2,cartouche_id=k0),j=b); q('DELETE',f"/api/tirs/{x0[1]['id']}",j=b); v('contributeur : partage permis',x0[0]==200 and role(ub,'contributeur',a)==200)
    k2=q('POST','/api/cartouches',car,j=b)[1]['id']; tb=dict(tir,arme_id=i2,cartouche_id=k2,partage=True); t2=q('POST','/api/tirs',dict(tb,vitesses=[303,301,305]),j=b)[1]['id']; sa=lambda:q('GET','/api/tirs',j=a)[1][0]['analyse']['statut']
    v('deux personnes concordantes : confirmee',sa()=='confirmee' and ms(a)['personnes']==2); q('PUT',f'/api/tirs/{t2}',dict(tb,vitesses=[345,346,344]),j=b); v('deux personnes en desaccord : signale',sa()=='desaccord'); q('PUT',f'/api/tirs/{t2}',dict(tb,vitesses=[930,931]),j=b); v('valeur aberrante ecartee',q('GET','/api/tirs',j=b)[1][0]['analyse']['statut']=='aberrante' and ms(a)['personnes']==1 and sa()=='seule')
    q('PUT',f'/api/tirs/{t2}',dict(tb,vitesses=[303,301,305]),j=b); role(ub,'utilisateur',a); v('statut retire : ses references ne comptent plus, puis reviennent',ms(a)['personnes']==1 and len(q('GET','/api/references',j=a)[1])==1 and role(ub,'contributeur',a)==200 and ms(a)['personnes']==2)
    rt=dict(type='bug',titre='Courbe <b>vide</b>',texte='La courbe reste vide apres un calcul.',page='Simulateur'); nm=len(list(Path(T+'/m').iterdir())); r1=q('POST','/api/retours',rt,j=b); v('retour envoye',r1[0]==200); time.sleep(.3); x=sorted(Path(T+'/m').iterdir()); v('super admin prevenu par mail',len(x)==nm+1 and x[-1].read_text().startswith('alpha@example.org\n') and 'Courbe' in x[-1].read_text())
    ri=r1[1]['id']; v('retour : visible de son auteur et des admins seulement',[z['id'] for z in q('GET','/api/retours',j=b)[1]]==[ri] and q('GET','/api/retours',j=a)[1]==[] and [z['id'] for z in q('GET','/api/admin/retours',j=a)[1]]==[ri]); av_=q('GET','/api/compte/etat',j=b)[1]['role']
    v('retour : suivi reserve aux admins',(av_ in('admin','superadmin')) or (q('GET','/api/admin/retours',j=b)[0]==403 and q('PUT',f'/api/admin/retours/{ri}',dict(statut='fait'),j=b)[0]==403)); v('retour : reponse vue par son auteur',q('PUT',f'/api/admin/retours/{ri}',dict(statut='fait',reponse='Corrigé'),j=a)[0]==200 and (lambda z:(z['statut'],z['reponse']))(q('GET','/api/retours',j=b)[1][0])==('fait','Corrigé'))
    v('retour : saisies fausses, autre auteur, sans compte et demo refuses',[q('POST','/api/retours',dict(rt,type='x'),j=b)[0],q('POST','/api/retours',dict(rt,texte=' '*20),j=b)[0],q('POST','/api/retours',dict(rt,texte='x'*3001),j=b)[0],q('DELETE',f'/api/retours/{ri}',j=a)[0],q('POST','/api/retours',rt)[0],q('POST','/api/retours',rt,Cookie='__Host-demo=1')[0]]==[422,422,422,404,401,403])
    L=[q('POST','/api/retours',rt,j=b)[0] for _ in range(11)]; v('retour : 10 par jour',L.count(200)==9 and L[-1]==429); v('retour retire par son auteur',q('DELETE',f'/api/retours/{ri}',j=b)[0]==200)
    v('roles invalides refuses',role(ub,'superadmin',a)==422 and role(ua,'utilisateur',a)==403)
    q('PUT',f'/api/cartouches/{k}',dict(car,charge_g=.45),j=a); v('recette figee au moment du tir',q('GET','/api/tirs',j=a)[1][0]['fige']['recette']['charge_g']==.5); q('PUT',f'/api/cartouches/{k}',car,j=a)
    q('PUT',f'/api/tirs/{tid}',dict(tir,partage=True,cible_m=100,grp_l=30,grp_h=25,grp_cm2=999),j=a); z=q('GET','/api/tirs',j=a)[1][0]; v('groupement : surface recalculee et partagee',z['grp_cm2']==7.5 and [x['grp_cm2'] for x in q('GET','/api/references',j=b)[1] if x['par']=='Alpha']==[7.5])
    v('groupement : surface seule acceptee, distance exigee',q('PUT',f'/api/tirs/{tid}',dict(tir,partage=True,cible_m=50,grp_cm2=4),j=a)[0]==200 and q('PUT',f'/api/tirs/{tid}',dict(tir,partage=True,grp_cm2=4),j=a)[0]==422); q('PUT',f'/api/tirs/{tid}',dict(tir,partage=True),j=a)
    cor=lambda **e:q('POST','/api/correction',{**dict(v=865.6,bc=.523,loi='G1',zero=182.88,dist=457.2,hauteur_mm=38.1),**e},j=a); z=cor()[1]['point']; v('correcteur : conforme a la fiche Hornady 308 (-42 pouces a 500 yards)',abs(z['cm']/2.54+42)<.5 and abs(z['mrad']-2.33)<.03 and abs(z['moa']/z['mrad']-3.4377)<.02)
    v('correcteur : nul au zero, vent de gauche a corriger vers la gauche',abs(cor(dist=182.88)[1]['point']['mrad'])<.01 and cor(vent_ms=5)[1]['point']['vmrad']<0<cor(vent_ms=-5)[1]['point']['vmrad'])
    v('correcteur : saisies refusees',[cor(**e)[0] for e in(dict(bc=None),dict(dist=5000),dict(zero=0),dict(v=0))]==[422]*4)
    mc=q('POST','/api/cartouches',dict(car,cotes=dict(H2=8.45,P1=9.7)),j=a); v('cotes mesurees gardees, valeur absurde refusee',mc[0]==200 and next(x for x in q('GET','/api/cartouches',j=a)[1] if x['id']==mc[1]['id'])['cotes']['P1']==9.7 and q('POST','/api/cartouches',dict(car,cotes=dict(H2=9.5)),j=a)[0]==422 and q('POST','/api/cartouches',dict(car,cotes=dict(H2='x')),j=a)[0]==422); q('DELETE',f"/api/cartouches/{mc[1]['id']}",j=a)
    si=lambda ch,**e:q('POST','/api/simulations',{**dict(sim,nom='S%s'%ch,arme_id=i,cartouche_id=k,charge_g=ch),**e},j=a); s1=si(.5); fort=q('POST','/api/cartouches',dict(car,nom='forte é œ ’ →',charge_g=.55),j=a)[1]['id']; s2=si(.55,cartouche_id=fort); s3=si(.5,arme_id=None,cartouche_id=None); v('simulations sauvegardees',[x[0] for x in(s1,s2,s3)]==[200]*3 and len(q('GET','/api/simulations',j=a)[1])==3 and q('GET','/api/simulations',j=b)[1]==[])
    pl=dict(nom='Séance “test” ’→œ',date='2027-01-10',cible_m=100,zero_m=50,series=[dict(simulation_id=s2[1]['id'],tirs=7),dict(simulation_id=s1[1]['id'])]); pi=q('POST','/api/plans',pl,j=a); z=q('GET','/api/plans',j=a)[1][0]; v('plan : pression croissante, hausse calculee',pi[0]==200 and [x['fige']['recette']['charge_g'] for x in z['series']]==[.5,.55] and z['series'][0]['hausse']['mrad']>0)
    v('plan : simulation sans arme ou d un autre refusee',q('POST','/api/plans',dict(pl,series=[dict(simulation_id=s3[1]['id'])]),j=a)[0]==422 and q('POST','/api/plans',pl,j=b)[0]==404)
    P_=f"/api/plans/{pi[1]['id']}"; rq=u.urlopen(u.Request(B+P_+'/pdf',headers={'Cookie':'__Host-session='+a})); d_=rq.read(); v('PDF : une page de schema cote par cartouche',d_.count(b'/Type /Page\n')==3); v('PDF produit, prive',d_[:5]==b'%PDF-' and rq.headers['content-type']=='application/pdf' and q('GET',P_+'/pdf',j=b)[0]==404 and q('GET',P_+'/pdf')[0]==401 and q('DELETE',P_,j=b)[0]==404)
    q('PUT',f'/api/cartouches/{k}',dict(car,charge_g=.47),j=a); tp=dict(tir,plan_id=pi[1]['id'],serie=0); r1=q('POST','/api/tirs',tp,j=a); w=q('GET','/api/plans',j=a)[1][0]['series']; v('serie notee depuis le plan : recette du plan, etat fait',r1[0]==200 and w[0]['fait']['n']==5 and w[1]['fait'] is None and next(x for x in q('GET','/api/tirs',j=a)[1] if x['id']==r1[1]['id'])['fige']['recette']['charge_g']==.5)
    v('serie deja notee, mauvaise cartouche ou plan d un autre refuses',[q('POST','/api/tirs',tp,j=a)[0],q('POST','/api/tirs',dict(tp,serie=1),j=a)[0],q('POST','/api/tirs',dict(tp,serie=9),j=a)[0],q('POST','/api/tirs',tp,j=b)[0]]==[409,422,404,404])
    v('plan supprime : les tirs restent',q('DELETE',P_,j=a)[0]==200 and any(x['id']==r1[1]['id'] for x in q('GET','/api/tirs',j=a)[1])); q('DELETE',f"/api/tirs/{r1[1]['id']}",j=a); q('PUT',f'/api/cartouches/{k}',car,j=a); q('DELETE',f'/api/cartouches/{fort}',j=a)
    am=lambda j:q('GET','/api/amorces',j=j)[1]; v('amorces : rien a comparer sans amorce notee',am(a)['groupes']==[] and am(a)['sans']>=1)
    ka,kz=[q('POST','/api/cartouches',dict(car,nom='am '+x,amorce=x),j=a)[1]['id'] for x in('cci  400','Fed. GM205M')]; v('amorce : marque et modele reconnus',{x['amorce'] for x in q('GET','/api/cartouches',j=a)[1]}>={'CCI 400','Federal 205M'})
    ta=[q('POST','/api/tirs',dict(tir,cartouche_id=c_,vitesses=w,partage=False),j=a)[1]['id'] for c_,w in((ka,[300,301,299,300,300,301,299,300]),(kz,[309,310,308,309,309,310,308,309]))]; g=am(a)['groupes'][0]; p_=g['paires'][0]
    v('amorces : 3 % d ecart demontre, dans le bon sens',len(g['paires'])==1 and p_['net'] and p_['direct'] and p_['rapide']=='Federal 205M' and abs(p_['ecart']-3)<.3 and 0<p_['marge']<2)
    v('amorces : series privees invisibles pour B, ferme sans compte',am(b)['groupes']==[] and q('GET','/api/amorces')[0]==401)
    q('PUT',f'/api/tirs/{ta[1]}',dict(tir,cartouche_id=kz,vitesses=[301,302,300,301,301],partage=False),j=a); p_=am(a)['groupes'][0]['paires'][0]; v('amorces : petit ecart non demontre',not p_['net'] and p_['ecart']<1)
    for x in ta: q('DELETE',f'/api/tirs/{x}',j=a)
    for x in(ka,kz): q('DELETE',f'/api/cartouches/{x}',j=a)
    kc_=[q('POST','/api/cartouches',dict(car,nom='se '+x,amorce=y,serti_type=x,serti_force=z,serti='triche'),j=a)[1]['id'] for x,y,z in(('aucun','CCI 400','fort'),('conique','CCI 400','leger'),('conique','CCI 450','leger'))]; w={x['nom']:x['serti'] for x in q('GET','/api/cartouches',j=a)[1]}
    v('sertissage : nom fait par le serveur, type inconnu refuse',w['se aucun']=='sans sertissage' and w['se conique']=='sertissage conique léger' and q('POST','/api/cartouches',dict(car,serti_type='x'),j=a)[0]==422)
    ta=[q('POST','/api/tirs',dict(tir,cartouche_id=c_,vitesses=V_,partage=False),j=a)[1]['id'] for c_,V_ in((kc_[0],[300,301,299,300,300,301,299,300]),(kc_[1],[309,310,308,309,309,310,308,309]))]; g=am(a); p_=g['sertis']['groupes'][0]['paires'][0]
    v('sertissage : ecart demontre, meme amorce',p_['net'] and p_['direct'] and p_['rapide']=='sertissage conique léger' and abs(p_['ecart']-3)<.3 and len(g['groupes'][0]['amorces'])==1)
    q('PUT',f'/api/tirs/{ta[1]}',dict(tir,cartouche_id=kc_[2],vitesses=[309,310,308,309],partage=False),j=a); v('sertissage : amorce differente, comparaison seulement indicative',not am(a)['sertis']['groupes'][0]['paires'][0]['direct'])
    for x in ta: q('DELETE',f'/api/tirs/{x}',j=a)
    for x in kc_: q('DELETE',f'/api/cartouches/{x}',j=a)
    v('saisies fausses refusees',[q('POST','/api/tirs',dict(tir,**x),j=a)[0] for x in(dict(vitesses=[]),dict(vitesses=[2800]),dict(date='2030-01-01'),dict(chrono='x'),dict(vitesses=['a']))]==[422]*5)
    for x,y in(('tirs',t2),('armes',i2),('cartouches',k2)): q('DELETE',f'/api/{x}/{y}',j=b)
    v('origine etrangere refusee',q('POST','/api/armes',A,j=a,Origin='https://mechant.example')[0]==403); v('corps non JSON refuse',q('POST','/api/armes',A,j=a,Content_Type='text/plain')[0]==422)
    with ThreadPoolExecutor(6) as x: r=[z[0] for z in x.map(lambda n:ins('c%d_x'%n,'code-trois',ip='2.2.2.%d'%n),range(6))]
    v('6 inscriptions simultanees pour 1 place : une seule passe',sorted(r).count(200)==1); v('4e compte refuse',ins('quatre','code-trois',ip='3.3.3.3')[0]==403)
    v('connexion par nom et par mail',q('POST','/api/compte/connexion',dict(nom='ALPHA',mdp='motdepasse-Alpha'))[0]==200 and q('POST','/api/compte/connexion',dict(nom='alpha@example.org',mdp='motdepasse-Alpha'))[0]==200)
    m1=q('POST','/api/compte/connexion',dict(nom='alpha',mdp='faux')); m2=q('POST','/api/compte/connexion',dict(nom='inconnu',mdp='faux')); v('meme message, compte existant ou non',m1[:2]==m2[:2] and m1[0]==403)
    N=len(mails(0)); v('oubli : mail au titulaire, rien si inconnu',q('POST','/api/compte/oubli',dict(nom='alpha'))[1]==q('POST','/api/compte/oubli',dict(nom='inconnu'))[1] and len(mails(N+1))==N+1 and mails(0)[-1].startswith('alpha@') and '#jeton=' in mails(0)[-1])
    L=subprocess.run([sys.executable,str(R/'app/comptes.py'),'lien','alpha'],env=env,capture_output=True,text=True).stdout; j=L.strip().split('jeton=')[1]
    v('nouveau mot de passe par lien',q('POST','/api/compte/nouveau',dict(jeton=j,mdp='tout-nouveau-mdp'))[0]==200); v('lien a usage unique',q('POST','/api/compte/nouveau',dict(jeton=j,mdp='encore-un-autre'))[0]==403); v('anciennes sessions coupees',q('GET','/api/armes',j=a)[0]==401)
    v('ancien mot de passe refuse, nouveau accepte',q('POST','/api/compte/connexion',dict(nom='alpha',mdp='motdepasse-Alpha'))[0]==403); a=q('POST','/api/compte/connexion',dict(nom='alpha',mdp='tout-nouveau-mdp'))[2]; v('bibliotheque intacte apres recuperation',len(q('GET','/api/armes',j=a)[1])==2)
    j2=subprocess.run([sys.executable,str(R/'app/comptes.py'),'lien','alpha'],env=env,capture_output=True,text=True).stdout.strip().split('jeton=')[1]; c=sqlite3.connect(DB); c.execute('update relances set expire=1'); c.commit(); c.close(); v('lien expire refuse',q('POST','/api/compte/nouveau',dict(jeton=j2,mdp='tout-nouveau-mdp2'))[0]==403)
    v('modifier exige le mot de passe',q('POST','/api/compte/modifier',dict(actuel='faux',mail='n@example.org'),j=a)[0]==403 and q('POST','/api/compte/modifier',dict(actuel='tout-nouveau-mdp',mail='n@example.org'),j=a)[0]==200 and q('POST','/api/compte/modifier',dict(actuel='tout-nouveau-mdp',mail='beta@example.org'),j=a)[0]==409)
    q('POST','/api/compte/deconnexion',{},j=a); v('deconnexion effective',q('GET','/api/armes',j=a)[0]==401)
    a=q('POST','/api/compte/connexion',dict(nom='alpha',mdp='tout-nouveau-mdp'),ip='9.9.9.9')[2]; role(ub,'admin',a); inv=lambda j,**d:q('POST','/api/admin/invitations',d,j=j)
    kb=inv(b,note='x')[1]['code']; s,_,g=ins('gamma',kb,ip='4.4.4.4'); L=q('GET','/api/admin/utilisateurs',j=b)[1]; ug=next(x['id'] for x in L if x['nom']=='gamma')
    v('admin : cree un code qui marche, et change un statut',s==200 and role(ug,'contributeur',b)==200 and q('GET','/api/compte/etat',j=g)[1]['partage']); v('liste sans adresse mail','@' not in json.dumps(L))
    v('admin : ne peut ni nommer admin, ni toucher au super admin, ni virer',role(ug,'admin',b)==403 and role(ua,'utilisateur',b)==403 and role(ub,'utilisateur',b)==403 and q('POST',f'/api/admin/utilisateurs/{ug}/virer',dict(actuel='motdepasse-beta'),j=b)[0]==403)
    kc=inv(a,role='contributeur')[1]['code']; idc=q('GET','/api/admin/invitations',j=a)[1][0]['id']; v('code annule refuse',q('DELETE',f'/api/admin/invitations/{idc}',j=a)[0]==200 and ins('delta',kc,ip='4.4.4.5')[0]==403)
    kd=inv(b)[1]['code']; role(ub,'contributeur',a); v('admin destitue : acces coupe et codes en attente annules',q('GET','/api/admin/invitations',j=b)[0]==403 and ins('delta',kd,ip='4.4.4.5')[0]==403)
    ke=inv(a)[1]['code']; c=sqlite3.connect(DB); c.execute('update invitations set expire=1 where utilise is null and expire>1'); c.commit(); c.close(); v('code expire refuse',ins('delta',ke,ip='4.4.4.5')[0]==403)
    v('virer exige le mot de passe',q('POST',f'/api/admin/utilisateurs/{ug}/virer',dict(actuel='faux'),j=a)[0]==403); v('super admin vire : session coupee, connexion et ancien code refuses',q('POST',f'/api/admin/utilisateurs/{ug}/virer',dict(actuel='tout-nouveau-mdp'),j=a)[0]==200 and q('GET','/api/armes',j=g)[0]==401 and q('POST','/api/compte/connexion',dict(nom='gamma',mdp='motdepasse-gamma'),ip='4.4.4.6')[0]==403 and ins('gamma',kb,ip='4.4.4.7')[0]==403)
    v('super admin : ne peut ni se virer ni supprimer son compte',q('POST',f'/api/admin/utilisateurs/{ua}/virer',dict(actuel='tout-nouveau-mdp'),j=a)[0]==403 and q('POST','/api/compte/supprimer',dict(actuel='tout-nouveau-mdp'),j=a)[0]==403)
    v('suppression de son propre compte',q('POST','/api/compte/supprimer',dict(actuel='motdepasse-beta'),j=b)[0]==200 and q('GET','/api/armes',j=b)[0]==401 and ins('beta','code-deux',ip='4.4.4.8')[0]==403)
    r=[q('POST','/api/compte/connexion',dict(nom='gamma',mdp='faux'),ip='5.5.5.5')[0] for _ in range(22)]; v('blocage apres 20 essais',r[-1]==429 and r[0]==403)
    c=sqlite3.connect(DB); t=json.dumps([list(map(str,x)) for x in c.execute('select * from users').fetchall()+c.execute('select * from sessions').fetchall()]); v('ni mot de passe, ni jeton, ni code en clair dans la base','tout-nouveau' not in t and 'motdepasse' not in t and 'code-' not in t)
    v('aucune erreur interne','Traceback' not in open(T+'/log').read())
finally: p.terminate(); p.wait()
print(ok,'reussis,',ko,'echecs'); sys.exit(bool(ko))
