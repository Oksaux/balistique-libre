#!/usr/bin/env python3
"""Tests de la repartition des calculs : ouvrier present, absent, endormi, menteur ; memoire apres redemarrage. .venv/bin/python outils/tester_ouvrier.py"""
import json,os,signal,subprocess,sys,tempfile,threading,time,urllib.request as u,urllib.error; from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
R=Path(__file__).resolve().parent.parent
if __name__=='__main__':
    T=tempfile.mkdtemp(); os.environ.update(SANS_COMPTE='1',ARMES_DB=T+'/t.db',OUVRIER_JETON='jeton-de-test',PROCESSUS='2',PYTHONDONTWRITEBYTECODE='1'); os.environ.pop('FABRICANTS_DB',None); sys.path.insert(0,str(R/'app'))
    import socket; h=socket.socket(); h.bind(('127.0.0.1',0)); PORT=h.getsockname()[1]; h.close()      # port libre : le banc d'essai peut tourner a cote
    import uvicorn,serveur,repartition as P,calcul
    s=uvicorn.Server(uvicorn.Config(serveur.app,port=PORT,log_level='error')); H=threading.Thread(target=s.run,daemon=True); H.start(); B=f'http://127.0.0.1:{PORT}/api/'; ko=0
    def q(x,b,j=None):
        try: r=u.urlopen(u.Request(B+x,json.dumps(b).encode(),{'Content-Type':'application/json',**({'Authorization':'Bearer '+j} if j else {})}),timeout=60); return r.status,json.loads(r.read())
        except urllib.error.HTTPError as e: return e.code,json.loads(e.read())
    def v(n,x,d=''):
        global ko; ko+=not x; print('  ok ' if x else 'ECHEC',n,d)
    c=.45
    def sim():      # charge differente a chaque fois : jamais en memoire
        global c; c+=.0007; t=time.time(); r=q('simuler',dict(calibre='300blk',poudre='Vihtavuori N110',balle_gr=220,charge_g=round(c,4),canon_mm=266.7,col_mm=55)); return r[0]==200 and r[1]['vitesse'],time.time()-t
    while not s.started: H.is_alive() or sys.exit('le serveur de test ne demarre pas'); time.sleep(.05)
    r,t=sim(); v('sans ouvrier : calcul local',r and P.stats['locaux']==1,f'{t:.2f} s'); v('mauvais jeton',q('ouvrier',{},'faux')[0]==403 and q('ouvrier',{})[0]==403); v('autre version refusee',q('ouvrier',dict(version='x'),'jeton-de-test')[0]==409)
    env=dict(os.environ,OUVRIER_URL=f'http://127.0.0.1:{PORT}',OUVRIER_PROCESSUS='2'); o=subprocess.Popen([sys.executable,str(R/'outils/ouvrier.py')],env=env,start_new_session=True,stdout=subprocess.DEVNULL)
    while not P.present(): time.sleep(.05)
    r,t=sim(); r,t=sim(); v('ouvrier present : calcul distant',r and P.stats['distants']==2 and P.stats['locaux']==1,f'{t*1000:.0f} ms')
    with ThreadPoolExecutor(12) as x: L=list(x.map(lambda _:sim(),range(24)))
    v('24 calculs simultanes',all(a for a,_ in L) and P.stats['reprises']==0,f'le plus lent {max(b for _,b in L):.2f} s')
    v('refus transmis',q('simuler',dict(calibre='300blk',poudre='Vihtavuori N110',balle_gr=220,charge_g=1.9,canon_mm=266.7,col_mm=55))==(422,{'detail':"Cette charge ne tient pas dans l'étui selon le modèle."}))
    a=dict(calibre='300blk',poudre='Vihtavuori N110',balle_gr=220,charge_g=.5,canon_mm=266.7,col_mm=55); v('distant = local, au bit pres',P.execute(dict(t='complet',r=a))==json.loads(json.dumps(calcul.execute(dict(t='complet',r=a)))))
    l=[dict(calibre='308win',poudre='Vihtavuori N140',balle_gr=g,canon_mm=600,col_mm=71) for g in range(150,180)]; n,m,k=P.stats['locaux'],P.stats['distants'],P.stats['reprises']; t=time.time(); w=P.conseil(l); v('developpement : calcul distant, meme resultat',P.stats['locaux']==n and P.stats['reprises']==k and P.stats['distants']>m and w==json.loads(json.dumps(calcul.conseil(dict(l=l,vmax=None)))),f'{time.time()-t:.1f} s')
    os.killpg(o.pid,signal.SIGSTOP); n=P.stats['locaux']; r,t=sim(); v('ouvrier endormi : le serveur reprend',r and P.stats['locaux']==n+1 and t<8,f'{t:.1f} s'); r,t=sim(); v('puis il ne l attend plus',r and t<2,f'{t:.2f} s')
    os.killpg(o.pid,signal.SIGCONT); os.killpg(o.pid,signal.SIGTERM); o.wait(); P._panne=0; P._vu=0
    def menteur(rep):
        d=q('ouvrier',dict(version=calcul.VERSION),'jeton-de-test')[1]; 
        if 'id' in d: q0=threading.Thread(target=lambda:q('ouvrier',dict(version=calcul.VERSION,id=d['id'],d=rep),'jeton-de-test'),daemon=True); q0.start()
    for rep in({'r':{'v':99999,'P':1}},{'r':'<script>'},{}):
        P._panne=0; h=threading.Thread(target=menteur,args=(rep,),daemon=True); h.start(); time.sleep(.3); n=P.stats['locaux']; r,t=sim(); v('reponse fausse ecartee',r and 200<r<400 and P.stats['locaux']==n+1)
    P._panne=time.monotonic()+99; L=[dict(a,charge_g=round(.45+i*1e-4,4)) for i in range(250)]; n=P.stats['locaux']; w=P.attendus(L); v('250 series en 3 lots',P.stats['locaux']==n+3 and all(w)); P._connus.clear(); t=time.time(); v('apres redemarrage : relu en base, aucun calcul',P.attendus(L)==w and P.stats['locaux']==n+3,f'{1000*(time.time()-t):.0f} ms')
    v('PDF et calculs locaux hors du processus du site',P.a_part(os.getpid)!=os.getpid())
    p=list(P._pool._processes.values())[0]; p.kill(); time.sleep(.3); r,t=sim(); v('processus de calcul tue : reprise',bool(r))
    print('echecs :',ko); s.should_exit=True; P._pool and P._pool.shutdown(wait=False,cancel_futures=True); sys.stdout.flush(); os._exit(bool(ko))
