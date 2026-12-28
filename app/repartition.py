"""Repartit les calculs : ouvrier distant (un PC volontaire) s'il est la, sinon processus locaux du serveur. Resultats gardes en memoire et en base.
L'ouvrier appelle POST /api/ouvrier en HTTPS avec un jeton : aucun port a ouvrir chez lui. Il ne recoit que des recettes, jamais d'identite."""
import asyncio,hmac,json,math,multiprocessing,os,threading,time
from collections import OrderedDict,deque
from concurrent.futures import Future,ProcessPoolExecutor,ThreadPoolExecutor,TimeoutError as Trop
from concurrent.futures.process import BrokenProcessPool
import calcul
from calcul import Refus,VERSION,cle
from comptes import base
JETON=os.environ.get('OUVRIER_JETON',''); PROCESSUS=int(os.environ.get('PROCESSUS','0'))   # 0 : calcul dans le processus du site (usage local)
ATTENTE,PATIENCE=20.,4.      # duree d'un appel en attente de l'ouvrier ; delai avant de calculer ici
LOT=100; _v=threading.Lock(); _un=threading.Lock(); _mem=OrderedDict(); _jobs={}; _n=0; _file=None; _boucle=None; _vu=0.; _panne=0.; _pool=None
stats=dict(distants=0,locaux=0,memoire=0,reprises=0); durees=dict(distant=deque(maxlen=50),local=deque(maxlen=50))
def present(): t=time.monotonic(); return bool(JETON) and _boucle is not None and _vu>0 and t-_vu<ATTENTE+5 and t>_panne
def _ici(j): return a_part(calcul.execute,j)
def a_part(f,*a):
    '''Execute f dans un processus de calcul du serveur : le site continue de repondre aux autres pendant ce temps.'''
    global _pool
    if not PROCESSUS: return f(*a)
    for _ in range(2):
        with _v:
            if _pool is None: _pool=ProcessPoolExecutor(PROCESSUS,mp_context=multiprocessing.get_context('spawn'))
            p=_pool
        try: return p.submit(f,*a).result(60)
        except BrokenProcessPool:
            with _v:
                if _pool is p: _pool=None
    return f(*a)
def _sain(j,d):
    '''Controle minimal d'un resultat venu d'ailleurs.'''
    if set(d)=={'refus'}: return isinstance(d['refus'],str) and len(d['refus'])<400
    f=lambda x,a,b:isinstance(x,(int,float)) and math.isfinite(x) and a<=x<=b; r=d.get('r')
    if j['t']=='attendus': return isinstance(r,list) and len(r)==len(j['l']) and all(x is None or (len(x)==3 and f(x[0],1,3000) and f(x[1],1,30000) and f(x[2],.01,.6)) for x in r)
    if j['t']=='conseil': return isinstance(r,list) and len(r)==len(j['l']) and all(x is None or (len(x)==7 and f(x[0],.01,40) and f(x[1],1,3000) and f(x[2],1,30000) and f(x[3],.01,.6) and f(x[4],.05,.9) and (x[5] is None or f(x[5],0,200)) and f(x[6],0,1.01)) for x in r)
    return isinstance(r,dict) and f(r.get('v'),1,3000) and f(r.get('P'),1,30000) and f(r.get('ev'),.01,.6) and f(r.get('ep'),.05,.9) and all(isinstance(r.get('courbe',{}).get(k),list) for k in 'xvp')
def execute(j):
    global _n,_panne
    t=time.monotonic()
    if present():
        with _v: _n+=1; i=_n; f=_jobs[i]=Future()
        try:
            _boucle.call_soon_threadsafe(_file.put_nowait,(i,j)); d=f.result(PATIENCE)
            if _sain(j,d): stats['distants']+=1; durees['distant'].append(time.monotonic()-t); return d
        except Trop: pass
        finally:
            with _v: _jobs.pop(i,None)
        _panne=time.monotonic()+15; stats['reprises']+=1      # PC endormi ou reponse douteuse : on s'en passe un moment
        t=time.monotonic()
    d=_ici(j); stats['locaux']+=1; durees['local'].append(time.monotonic()-t); return d
def complet(r):
    k=cle(r)
    with _v:
        d=_mem.get(k)
        if d: _mem.move_to_end(k); stats['memoire']+=1
    if not d:
        d=execute(dict(t='complet',r=json.loads(k)))
        with _v:
            _mem[k]=d
            if len(_mem)>500: _mem.popitem(last=False)
    if 'refus' in d: raise Refus(d['refus'])
    return d['r']
def conseil(L,vmax=None):
    '''Lots calcules en parallele, gardes en memoire.'''
    if not L: return []
    k='conseil'+json.dumps([L,vmax],sort_keys=True)
    with _v: o=_mem.get(k)
    if o: stats['memoire']+=1; return o
    n=max(1,min(max(PROCESSUS,4 if present() else 1),math.ceil(len(L)/12))); J=[dict(t='conseil',l=L[i::n],vmax=vmax) for i in range(n)]
    with ThreadPoolExecutor(n) as x: R=list(x.map(execute,J))
    o=[None]*len(L)
    for i,d in enumerate(R):
        if 'refus' in d: raise Refus(d['refus'])
        o[i::n]=d['r']
    with _v:
        _mem[k]=o
        if len(_mem)>500: _mem.popitem(last=False)
    return o
_connus={}
def attendus(L):
    '''Vitesses calculees d'une liste de recettes, gardees en base : un redemarrage ne refait rien, un nouveau modele refait tout.'''
    K=[cle(r) for r in L]; m=[k for k in dict.fromkeys(K) if k not in _connus]
    if m:
        with _un:      # un seul rattrapage a la fois
            with base() as c:
                c.execute('create table if not exists calculs(cle text primary key,version text not null,r text not null)')
                if not _connus: c.execute('delete from calculs where version<>?',(VERSION,)); _connus.update((x['cle'],json.loads(x['r'])) for x in c.execute('select cle,r from calculs'))
            m=[k for k in m if k not in _connus]
            for i in range(0,len(m),LOT):
                l=m[i:i+LOT]; w=execute(dict(t='attendus',l=[json.loads(k) for k in l]))['r']
                with base() as c: c.executemany('insert or replace into calculs values(?,?,?)',[(k,VERSION,json.dumps(x)) for k,x in zip(l,w)])
                _connus.update(zip(l,w))
    return [_connus[k] for k in K]
def installe(app):
    from fastapi import HTTPException,Request
    async def ouvrier(req:Request):
        global _vu,_boucle,_file
        a=req.headers.get('authorization','')
        if not JETON or not hmac.compare_digest(a.encode(),f'Bearer {JETON}'.encode()): raise HTTPException(403,'Refusé.')
        d=await req.json()
        if d.get('version')!=VERSION: raise HTTPException(409,'Version différente : mets l’ouvrier à jour.')
        if _boucle is None: _file=asyncio.Queue(); _boucle=asyncio.get_running_loop()
        _vu=time.monotonic()
        if d.get('id') is not None:
            with _v: f=_jobs.get(d['id'])
            if f and not f.done(): f.set_result(d.get('d') if isinstance(d.get('d'),dict) else {})
        fin=time.monotonic()+ATTENTE
        while (reste:=fin-time.monotonic())>0:
            try: i,j=await asyncio.wait_for(_file.get(),reste)
            except asyncio.TimeoutError: break
            if i in _jobs: _vu=time.monotonic(); return dict(id=i,j=j)      # sinon : demande deja abandonnee
        _vu=time.monotonic(); return {}
    app.post('/api/ouvrier')(ouvrier)
    if PROCESSUS: threading.Thread(target=lambda:_ici(dict(t='attendus',l=[])),daemon=True).start()      # prechauffe
def etat():
    m=lambda d:round(1000*sorted(d)[len(d)//2]) if d else None
    return dict(ouvrier=present(),**stats,ms_distant=m(durees['distant']),ms_local=m(durees['local']))
