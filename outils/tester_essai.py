#!/usr/bin/env python3
"""Essai d'une autre charge a cote du resultat (boutons, champs, schema), puis mise a jour, copie ou annulation : dans Chrome, avec le vrai serveur et une base vide.
Usage : .venv/bin/python outils/tester_essai.py [dossier ou ranger des captures]"""
import http.server,json,os,pathlib,shutil,socket,subprocess,sys,tempfile,threading,time,urllib.error,urllib.request as u
R=pathlib.Path(__file__).resolve().parent.parent; CAP=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else None
JS='''<script>let enCours=0;{const f0=window.fetch;window.fetch=async(...a)=>{enCours++;try{return await f0(...a)}finally{enCours--}}}if(!location.hash.startsWith('#cap'))(async()=>{const o={},q=i=>document.getElementById(i),w=t=>new Promise(r=>setTimeout(r,t)),pret=async()=>{await w(500);for(let i=0;i<100;i++){await w(100);if(!enCours&&(!q('res').hidden||q('err').textContent))break}await w(400)},
etat=()=>({charge:q('charge').value,col:q('col').value,barre:!q('ess').hidden,texte:q('esst').textContent,v:+q('v').textContent.replace(/\\D/g,''),nom:carteBase()?.nom,enr:carteBase()?.charge_g,n:cartes.length,err:q('err').textContent,erb:q('esse').textContent,sch:q('schd').textContent,sim:dernQ?.charge_g,rem:q('remv').textContent,remn:q('remn').textContent,rouge:getComputedStyle(q('remv')).color!=getComputedStyle(q('p')).color});
try{for(let i=0;i<80&&!(typeof O!='undefined'&&O?.calibres&&q('kgt').onclick);i++)await w(100);await w(300);
q('arme').value=[...q('arme').options].at(-1).value;applique();q('carte').value=[...q('carte').options].find(x=>x.text.startsWith('Essai')).value;q('carte').onchange();await pret();o.debut={...etat(),bleu:(()=>{const g=[...document.querySelectorAll('#schd g')].filter(e=>e.querySelector(':scope>text:not(.np)')),c=e=>getComputedStyle(e.querySelector('text:not(.np)')).fill,A=new Set(g.filter(e=>e.matches('.cl')).map(c)),B=new Set(g.filter(e=>!e.matches('.cl')).map(c));return[A.size,B.size,[...A].some(x=>B.has(x))]})(),legende:q('schn').textContent,cases:['chm','charge','chp'].map(i=>{const r=q(i).getBoundingClientRect();return[r.top,r.width]}),verrou:[q('charge').disabled,q('col').disabled,q('poudre').disabled]};
graphe(q('gp'),dern.courbe.x,dern.courbe.p.map(p=>p/5),dern.ep,'bar',limites(dernQ.calibre),dern.courbe.v,dern.vitesse);o.limites=[...document.querySelectorAll('#gp line.cip,#gp line.saa')].map(l=>+l.getAttribute('y1'));
for(let i=0;i<3;i++)q('chm').click();await pret();o.moins=etat();
q('sn').value='x';q('sf').requestSubmit();await w(200);o.sauve=q('sm').textContent;
q('essa').click();await pret();o.annule=etat();
[...document.querySelectorAll('#schd .cl')].find(e=>/N140/.test(e.textContent)).onclick();await w(150);o.saisie=q('ced').open;q('cev').value='2,65';q('cef').requestSubmit();await pret();o.schema=etat();
q('charge').value='2.9';q('charge').dispatchEvent(new Event('change',{bubbles:true}));await pret();o.plein=etat();q('charge').value='25';q('charge').dispatchEvent(new Event('change',{bubbles:true}));await pret();q('essm').click();await w(900);o.folle=etat();
q('charge').value='2.6';q('charge').dispatchEvent(new Event('change',{bubbles:true}));await pret();q('essn').click();await w(500);await pret();o.copie=etat();
q('chp').click();await pret();q('essm').click();await w(500);await pret();o.maj=etat();
q('charge').value='2.5';q('charge').dispatchEvent(new Event('change',{bubbles:true}));q('f').requestSubmit();await pret();o.simuler=etat();
q('essa').click();await pret();q('col').value='70.5';q('col').dispatchEvent(new Event('change',{bubbles:true}));q('lb').value='31';q('lb').dispatchEvent(new Event('change',{bubbles:true}));q('balle').value='167';q('balle').dispatchEvent(new Event('change',{bubbles:true}));await pret();o.cotes={...etat(),col0:carteBase().col_mm};
[...document.querySelectorAll('#schd .cl')].find(e=>/^(Étui|Case)/.test(e.textContent)).onclick();await w(150);q('cev').value='51';q('cef').requestSubmit();await pret();o.etui={...etat(),etui:carteBase().etui_mm,col0:carteBase().col_mm};
q('carte').value='';q('carte').onchange();await w(500);o.libre=etat();const lim=()=>({lie:q('lie').textContent,lia:q('lia').textContent,note:q('lin').textContent,n:document.querySelectorAll('#gp line.cip,#gp line.saa').length,err:q('err').textContent});o.normal=lim();
for(const[k,b,ca,c,l]of[['75x55swiss',168,600,2.5,75],['86blk',300,400,1.2,65]]){q('arme').value='';applique();q('carte').value='';q('carte').onchange();q('calibre').value=k;q('calibre').onchange?.();listePoudres('poudre',k);q('poudre').value=[...q('poudre').options].find(x=>/N140|N110|1680/.test(x.value))?.value??q('poudre').options[0].value;q('balle').value=b;q('canon').value=ca;q('charge').value=c;q('col').value=l;q('lb').value='';q('f').requestSubmit();await pret();o['l'+k]=lim()}
o.manque=typeof MANQUE=='undefined'?[]:[...MANQUE]}catch(e){o.erreur=String(e.stack)}await fetch('/resultat',{method:'POST',body:JSON.stringify(o)})})();
else(async()=>{const q=i=>document.getElementById(i),w=t=>new Promise(r=>setTimeout(r,t));for(let i=0;i<80&&!(typeof O!='undefined'&&O?.calibres&&q('kgt').onclick);i++)await w(100);await w(200);q('arme').value=[...q('arme').options].at(-1).value;applique();q('carte').value=[...q('carte').options].find(x=>x.text.startsWith('Essai')).value;q('carte').onchange();await w(1200);for(let i=0;i<3;i++)q('chm').click()})()</script>'''
def port():
    with socket.socket() as s: s.bind(('127.0.0.1',0)); return s.getsockname()[1]
ch=shutil.which('google-chrome') or shutil.which('chromium')
if not ch: sys.exit('Chrome introuvable : essai de charge non teste')
def essai(langue):
    fin=threading.Event(); res={}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as T:
        P=port(); B=f'http://127.0.0.1:{P}'; s=subprocess.Popen([sys.executable,'-m','uvicorn','--app-dir',str(R/'app'),'serveur:app','--port',str(P)],env=dict(os.environ,SANS_COMPTE='1',ARMES_DB=T+'/e.db',PYTHONDONTWRITEBYTECODE='1'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def va(m,x,b=None):
            try: r=u.urlopen(u.Request(B+x,b,{'Content-Type':'application/json'},method=m),timeout=20); return r.status,r.headers.get('Content-Type',''),r.read()
            except urllib.error.HTTPError as e: return e.code,e.headers.get('Content-Type',''),e.read()
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(s,*a): pass
            def fait(s):
                b=s.rfile.read(int(s.headers.get('Content-Length') or 0)) or None
                if s.path=='/resultat': res.update(json.loads(b)); r=(200,'application/json',b'{}')
                else: r=va(s.command,s.path,b)
                if s.path=='/index.html': r=(r[0],r[1],r[2].replace(b'</body>',JS.encode()+b'</body>'))
                s.send_response(r[0]); s.send_header('Content-Type',r[1]); s.send_header('Content-Length',str(len(r[2]))); s.send_header('Set-Cookie','langue='+langue); s.end_headers(); s.wfile.write(r[2])
                if s.path=='/resultat': fin.set()
            do_GET=do_POST=do_PUT=do_DELETE=fait
        try:
            for _ in range(100):
                try: va('GET','/api/options'); break
                except OSError: time.sleep(.1)
            z=va('POST','/api/armes',json.dumps(dict(nom='Verrou',calibre='308win',type='verrou',canon_mm=600,pas_mm=254,pas_source='mesure')).encode()); k=va('POST','/api/cartouches',json.dumps(dict(nom='Essai 2,70 g',calibre='308win',poudre='Vihtavuori N140',balle_nom='BTHP',balle_gr=168,balle_mm=30.9,charge_g=2.7,col_mm=71)).encode())
            if z[0]!=200 or k[0]!=200: sys.exit(f'preparation : {z} {k}')
            S=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); S.handle_error=lambda *a:None; threading.Thread(target=S.serve_forever,daemon=True).start(); A=f'http://127.0.0.1:{S.server_port}/index.html'
            base=[ch,'--headless=new','--disable-gpu','--no-first-run','--hide-scrollbars']
            if CAP and langue=='fr':
                CAP.mkdir(parents=True,exist_ok=True)
                for n,(x,y) in dict(ordinateur=(1280,1500),telephone=(500,1900)).items(): subprocess.run([*base,'--user-data-dir='+T+'/'+n,f'--window-size={x},{y}','--virtual-time-budget=9000',f'--screenshot={CAP/n}.png',A+'#cap'],stderr=subprocess.DEVNULL,timeout=40)
            lancer=lambda x:subprocess.Popen([*base,'--user-data-dir='+T+'/c','--remote-debugging-port=0',x],stderr=subprocess.DEVNULL)
            if langue=='en': c=lancer(A+'theme.js'); time.sleep(1.5); c.terminate(); c.wait(10)
            c=lancer(A); ok=fin.wait(70); c.terminate(); c.wait(10); S.shutdown(); K=json.loads(va('GET','/api/cartouches')[2])
        finally: s.terminate(); s.wait(10)
    if not ok: sys.exit('Chrome n’a rien rendu')
    return res,K
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as X: (o,K),(o2,_)=X.map(essai,('fr','en'))
n=ko=0
def v(t,x):
    global n,ko; n+=1
    try: x=x()
    except Exception as e: x=False; t+=f' ({e!r})'
    if not x: ko+=1; print('ECHEC',t)
D=lambda k:o[k]
v('aucune erreur',lambda:'erreur' not in o and 'erreur' not in o2)
v('charge et longueur libres, poudre verrouillee, pas de barre',lambda:D('debut')['verrou']==[False,False,True] and not D('debut')['barre'] and D('debut')['sim']==2.7)
v('schema : charge et poudre affichees',lambda:'Vihtavuori N1402,7 g' in D('debut')['sch'])
v('case de charge large, entre moins et plus',lambda:(lambda c:c[1][1]>=120 and len({round(x[0]) for x in c})==1)(D('debut')['cases']))
v('limites de pression visibles meme avec une pression tres basse',lambda:len(o['limites'])==2 and all(20<y<222 for y in o['limites']))
v('schema : une couleur pour le modifiable, une autre pour le reste',lambda:D('debut')['bleu']==[1,1,False] and 'In blue' in o2['debut']['legende'] and 'italics' in o2['debut']['legende'] and 'gray' in o2['debut']['legende'])
v('moins trois fois : calcul a 2,67 g, vitesse plus basse, cartouche intacte',lambda:D('moins')['sim']==2.67 and D('moins')['v']<D('debut')['v'] and D('moins')['enr']==2.7 and D('moins')['barre'] and '2,7 → 2,67 g' in D('moins')['texte'])
v('un essai ne se sauvegarde pas comme simulation de la cartouche',lambda:'essai' in o['sauve'])
v('annuler : tout revient',lambda:D('annule')['charge']=='2.7' and not D('annule')['barre'] and D('annule')['v']==D('debut')['v'])
v('schema : la charge se change',lambda:o['saisie'] and D('schema')['sim']==2.65 and D('schema')['enr']==2.7 and D('schema')['barre'])
v('charge folle : jamais enregistree',lambda:D('folle')['enr']==2.7 and D('folle')['erb'] and D('folle')['n']==1)
v('nouvelle cartouche : nom a jour, ancienne intacte',lambda:D('copie')['n']==2 and D('copie')['enr']==2.6 and '2,60' in D('copie')['nom'] and not D('copie')['barre'])
v('mise a jour : la cartouche suit, sans copie',lambda:D('maj')['enr']==2.61 and D('maj')['n']==2 and not D('maj')['barre'] and '2,61' in D('maj')['nom'])
v('champ puis Simuler',lambda:D('simuler')['sim']==2.5 and D('simuler')['enr']==2.61 and D('simuler')['barre'])
v('longueurs et balle : essai aussi, cartouche intacte',lambda:D('cotes')['barre'] and D('cotes')['col0']==71 and all(t in D('cotes')['texte'] for t in('montée 71 → 70,5 mm','balle 30,9 → 31 mm','balle 168 → 167 gr')))
v('cote d etui : enregistree sans perdre ni enregistrer l essai',lambda:D('etui')['etui']==51 and D('etui')['barre'] and D('etui')['col']=='70.5' and D('etui')['col0']==71)
v('deux limites : legende complete',lambda:o['normal']['n']==2 and 'disponible' not in o['normal']['lie']+o['normal']['lia'])
v('limite absente : dite clairement',lambda:o['l75x55swiss']['n']==1 and 'non disponible' in o['l75x55swiss']['lia'] and 'pas de limite américaine' in o['l75x55swiss']['note'] and o['l86blk']['n']==1 and 'non disponible' in o['l86blk']['lie'] and 'pas de limite européenne' in o['l86blk']['note'])
v('limite absente : en anglais',lambda:'not available' in o2['l75x55swiss']['lia'] and o2['l75x55swiss']['note'].endswith('to respect.') and 'no European limit' in o2['l86blk']['note'])
v('remplissage : normal sous 100 %, rouge au-dessus',lambda:'%' in D('debut')['rem'] and not D('debut')['rouge'] and int(D('plein')['rem'].split()[0])>100 and D('plein')['rouge'] and 'comprimée' in D('plein')['remn'] and 'compressed' in o2['plein']['remn'])
v('changer de cartouche abandonne l essai',lambda:not D('libre')['barre'])
v('base : deux cartouches justes',lambda:sorted(x['charge_g'] for x in K)==[2.61,2.7])
v('anglais : rien d oublie',lambda:o2['moins']['barre'] and 'Unsaved trial' in o2['moins']['texte'] and all(t in o2['cotes']['texte'] for t in('overall length 71 → 70.5 mm','bullet length 30.9 → 31 mm','bullet 168 → 167 gr')) and not [x for x in o2['manque'] if any(t in x for t in('ssai ','→','Relance'))and not x.startswith('Essai 2,')])
if ko: print(json.dumps(dict(fr=o,en=o2),ensure_ascii=False,indent=1)[:6000])
print(n,'controles,',ko,'erreur(s)'); sys.exit(bool(ko))
