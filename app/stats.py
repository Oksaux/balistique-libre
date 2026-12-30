"""Statistiques de la page d'administration. Un compteur en panne ne bloque jamais le site.
Visiteurs uniques : empreinte de l'adresse IP avec un secret tire chaque jour ; empreintes et secret sont effaces le lendemain, seul le nombre reste. L'adresse n'est jamais ecrite."""
import datetime,hashlib,hmac,secrets,sys,threading
import demo
try:
    from zoneinfo import ZoneInfo; ZONE=ZoneInfo('Europe/Paris')
except Exception: ZONE=None      # heure de la machine
ESSAI="(u.mail like '%@balistique-libre.fr' or u.nom='claude-test')"      # comptes techniques et d'essai, comptes a part
_pret=set(); _verrou=threading.Lock(); _vus=(None,set())
def _jour(): return datetime.datetime.now(ZONE).strftime('%Y-%m-%d')
def _tables(c,adb):
    if adb in _pret: return
    c.execute('create table if not exists stats(jour text not null,cle text not null,n integer not null,primary key(jour,cle))'); c.execute('create table if not exists visites(jour text not null,empreinte text not null,primary key(jour,empreinte))'); c.execute('create table if not exists sel_du_jour(jour text primary key,sel text not null)'); _pret.add(adb)
def _plus(c,j,cle): c.execute('insert into stats values(?,?,1) on conflict(jour,cle) do update set n=n+1',(j,cle))
def _tente(f):
    try: f()
    except Exception as e: print('stats :',type(e).__name__,e,file=sys.stderr,flush=True)
def simulation(uid):
    def f():
        import comptes as K
        with K.base() as c: _tables(c,K.ADB); e=uid is not None and uid>0 and c.execute(f'select 1 from users u where u.id=? and {ESSAI}',(uid,)).fetchone(); _plus(c,_jour(),'essais' if e else 'simulations')
    _tente(f)
def visite(ip,cle='visiteurs'):
    '''Une adresse compte une fois par jour et par compteur ; une IPv6 compte pour son reseau /64.'''
    global _vus
    def f():
        global _vus
        import comptes as K
        j,g=_jour(),('' if cle=='visiteurs' else cle+':')+demo._groupe(ip)
        with _verrou:
            if _vus[0]!=j: _vus=(j,set())
            if g in _vus[1]: return
            with K.base() as c:
                _tables(c,K.ADB); c.execute('begin immediate'); c.execute('delete from visites where jour<>?',(j,)); c.execute('delete from sel_du_jour where jour<>?',(j,)); c.execute('insert or ignore into sel_du_jour values(?,?)',(j,secrets.token_hex(32)))
                s=c.execute('select sel from sel_du_jour where jour=?',(j,)).fetchone()[0]; h=hmac.new(bytes.fromhex(s),g.encode(),hashlib.sha256).hexdigest()[:32]
                if c.execute('insert or ignore into visites values(?,?)',(j,h)).rowcount: _plus(c,j,cle)
            if len(_vus[1])<20000: _vus[1].add(g)
    _tente(f)
def essai_demo(ip,simule):
    '''Demo sans compte : garde dans la base, pour survivre aux redemarrages.'''
    visite(ip,'demo_visiteurs')
    def f():
        import comptes as K
        with K.base() as c: _tables(c,K.ADB); _plus(c,_jour(),'demo_simulations')
    if simule: _tente(f)
def demo_jour():
    import comptes as K
    with K.base() as c: _tables(c,K.ADB); d=dict(c.execute("select cle,n from stats where jour=? and cle like 'demo%'",(_jour(),)).fetchall()); return dict(visiteurs=d.get('demo_visiteurs',0),simulations=d.get('demo_simulations',0))
def etat():
    '''Pour chaque ligne : aujourd'hui, total, dont comptes d'essai (dans le total).'''
    import comptes as K
    j=_jour(); deb=datetime.datetime.strptime(j,'%Y-%m-%d').replace(tzinfo=ZONE).astimezone(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    with K.base() as c:
        _tables(c,K.ADB); n=lambda cle,w='':c.execute(f'select coalesce(sum(n),0) from stats where cle=? {w}',(cle,)+((j,) if w else ())).fetchone()[0]
        L=[dict(cle='simulations',jour=n('simulations','and jour=?')+n('essais','and jour=?'),total=n('simulations')+n('essais'),essais=n('essais')),dict(cle='visiteurs',jour=n('visiteurs','and jour=?'),total=n('visiteurs'),essais=None)]
        for cle,q in(('series','from tirs t join users u on u.id=t.proprietaire'),('armes','from armes t join users u on u.id=t.proprietaire'),('cartouches','from cartouches t join users u on u.id=t.proprietaire'),('comptes','from users u')):
            k='u.cree' if cle=='comptes' else 't.cree'; r=c.execute(f'select count(*),coalesce(sum({k}>=?),0),coalesce(sum({ESSAI}),0) {q}',(deb,)).fetchone(); L.append(dict(cle=cle,jour=r[1],total=r[0],essais=r[2]))
        r=c.execute(f'select count(distinct t.proprietaire),count(distinct case when {ESSAI} then t.proprietaire end) from tirs t join users u on u.id=t.proprietaire').fetchone(); L.insert(2,dict(cle='carnets',jour=None,total=r[0],essais=r[1]))
        return dict(depuis=c.execute('select min(jour) from stats').fetchone()[0],lignes=L)
