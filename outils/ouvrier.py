#!/usr/bin/env python3
"""Ouvrier de calcul : ce PC fait les simulations du site quand il est allume. Connexion sortante HTTPS uniquement, rien n'est expose ici.
Jeton dans ouvrier.jeton. Service : systemctl --user status balistique-ouvrier"""
import http.client,json,multiprocessing,os,ssl,sys,time; from pathlib import Path; from urllib.parse import urlsplit
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'app')); sys.dont_write_bytecode=True
import calcul
if not os.environ.get('OUVRIER_URL'): sys.exit("OUVRIER_URL manque : indique l'adresse de ton propre site (et son jeton).")
U=urlsplit(os.environ['OUVRIER_URL']); JETON=(R/'ouvrier.jeton').read_text().strip() if not os.environ.get('OUVRIER_JETON') else os.environ['OUVRIER_JETON']
def travaille(n):
    c=None; fait={}; pause=1
    while True:
        try:
            if c is None: c=(http.client.HTTPSConnection(U.netloc,timeout=40,context=ssl.create_default_context()) if U.scheme=='https' else http.client.HTTPConnection(U.netloc,timeout=40))
            c.request('POST','/api/ouvrier',json.dumps(dict(version=calcul.VERSION,**fait)),{'Authorization':'Bearer '+JETON,'Content-Type':'application/json'}); r=c.getresponse(); t=r.read(); fait={}
            if r.status==409: print('version differente du site, arret',flush=True); sys.exit(3)
            if r.status!=200: raise OSError(f'reponse {r.status}')
            d=json.loads(t); pause=1
            if 'j' in d:
                j=d['j']
                if j.get('t') not in('complet','attendus','conseil'): continue
                fait=dict(id=d['id'],d=calcul.execute(j))
        except (OSError,http.client.HTTPException,ValueError) as e:
            if n==0: print('coupure :',type(e).__name__,e,flush=True)
            try: c and c.close()
            except OSError: pass
            c=None; fait={}; time.sleep(pause); pause=min(60,pause*2)
if __name__=='__main__':
    P=[multiprocessing.Process(target=travaille,args=(n,),daemon=True) for n in range(int(os.environ.get('OUVRIER_PROCESSUS','4')))]; [p.start() for p in P]; print(len(P),'processus, version',calcul.VERSION,flush=True)
    while all(p.is_alive() for p in P): time.sleep(1)
    sys.exit(3)      # systemd relance avec le code a jour
