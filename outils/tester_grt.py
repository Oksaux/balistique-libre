#!/usr/bin/env python3
"""Import d'une charge GRT (.grtload) : lecture et formulaire de cartouche, dans Chrome, avec le vrai serveur et une base vide.
Fichiers fabriques ici, sur le modele de GRT 2021. Usage : .venv/bin/python outils/tester_grt.py [dossier de vrais .grtload : affiche seulement ce qui est lu]"""
import http.server,json,os,pathlib,shutil,socket,subprocess,sys,tempfile,threading,time,urllib.error,urllib.parse,urllib.request as u
R=pathlib.Path(__file__).resolve().parent.parent; M=json.loads((R/'app/modele.json').read_text())['calibres']; q=lambda s:urllib.parse.quote(str(s))
def grt(k,nom=None,cip=None,fab='Hornady',ref='BTHP 30501',ann=168,mp=10.886217,poudre=('Vihtavuori','N140'),mc=2.7,oal=None,queue=2,**plus):
    c=M[k]; I=lambda n,v:f'<input name="{n}" value="{q(v)}" unit="" type="decimal" descr="" />'; co={**c['cotes'],'L3':c['L3'],**(cip or {})}
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes" ?><GordonsReloadingTool version='2021.2040'><InnerBallistikInput><title>x</title><caliber>{I('CaliberName',nom or 'Mon calibre (perso)')}{I('oal',oal or c['col'])}{I('caselen',c['L3'])}{I('casevol',c['etui_gr']*.06479891)}{I('pMaxZul',9999)}</caliber>
<caliberfile>{''.join(f'<var name="{a}" value="{b}" />' for a,b in co.items() if b)}</caliberfile><gun>{I('xe',609.6)}{I('twistlen',254)}</gun><projectile>{I('ProjectileName',f'{fab}, {ref}, 0.308, {ann:.2f} grain')}{I('mname',fab)}{I('pname',ref)}{I('Dbul',plus.get('d',c['d']))}{I('mp',mp)}{I('glen',31.3)}{I('gtailh',4.17)}{I('gTailDiaA',7.8)}{I('gTailDiaB',6.9)}{I('gTailType',queue)}{I('g1bc',.45)}{I('g7bc',0)}</projectile>
<propellant>{I('mname',poudre[0])}{I('pname',poudre[1])}{I('Ba',.5)}{I('mc',mc)}</propellant></InnerBallistikInput></GordonsReloadingTool>'''
VRAIS=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else None
F={'bon':grt('308win',nom='.308 Win. (7,62 x 51)'),'cotes':grt('308win'),'masse':grt('308win',mp=11.6638),'inconnu':grt('308win',nom='Wildcat',cip=dict(L3=44,L1=30)),'vectan':grt('308win',poudre=('Vectan','Tubal 5000')),
 'plat':grt('308win',queue=0),'varget':grt('308win',poudre=('Hodgdon','Varget')),'imr':grt('308win',poudre=('IMR','4064')),'win':grt('308win',poudre=('Winchester','760')),'acc':grt('308win',poudre=('Accurate','No. 2495')),'rs':grt('308win',poudre=('ReloadSwiss','RS 52')),
 'faux4350':grt('308win',poudre=('Alliant','4350')),'diam':grt('308win',d=7.0),'html':'<html><b>x</b></html>','bin':'\x89PNG\x00','injection':grt('308win',ref='<img src=x onerror=alert(1)>')}
if VRAIS: F={f.name:f.read_text(errors='replace') for f in sorted(VRAIS.rglob('*.grtload'))}
JS='''<script>(async()=>{const F=%s,o={},q=i=>document.getElementById(i),w=t=>new Promise(r=>setTimeout(r,t));try{for(let i=0;i<80&&!(typeof O!='undefined'&&O?.calibres&&q('kgt').onclick);i++)await w(100);await w(300);
for(const[n,t]of Object.entries(F)){await grtLit(new File([t],n+'.grtload'));const ouvert=q('kd').open;o[n]={ouvert,err:q('kgm').textContent,al:[...q('kgr').children].map(x=>x.textContent),v:ouvert?kval():null,arme:q('arme').value,img:!!document.querySelector('img')};if(ouvert)q('kd').close()}
if(F.bon){q('arme').value=[...q('arme').options].at(-1).value;applique();await grtLit(new File([F.bon],'bon.grtload'));o.arme={v:q('arme').value,al:[...q('kgr').children].map(x=>x.textContent)};for(let i=0;i<4;i++){await w(500);q('kok').click();await w(900)}o.fin={ouvert:q('kd').open,err:q('kerr').textContent,etape:kE};q('kd').close();q('kaj').click();await w(200);o.apres=q('kgr').children.length;o.manque=[...MANQUE]}
}catch(e){o.erreur=String(e.stack)}await fetch('/resultat',{method:'POST',body:JSON.stringify(o)})})()</script>'''%json.dumps(F).replace('</','<\\/')
def port():
    with socket.socket() as s: s.bind(('127.0.0.1',0)); return s.getsockname()[1]
ch=shutil.which('google-chrome') or shutil.which('chromium')
if not ch: sys.exit('Chrome introuvable : import GRT non teste')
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
            va('POST','/api/armes',json.dumps(dict(nom='Autre',calibre='223rem',type='verrou',canon_mm=600,pas_mm=203,pas_source='mesure')).encode())
            S=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); S.handle_error=lambda *a:None; threading.Thread(target=S.serve_forever,daemon=True).start()
            c=subprocess.Popen([ch,'--headless=new','--disable-gpu','--no-first-run','--user-data-dir='+T+'/c','--remote-debugging-port=0',f'http://127.0.0.1:{S.server_port}/{"theme.js" if langue=="en" else "index.html"}'],stderr=subprocess.DEVNULL)
            if langue=='en': time.sleep(1.5); c.terminate(); c.wait(10); c=subprocess.Popen([ch,'--headless=new','--disable-gpu','--no-first-run','--user-data-dir='+T+'/c','--remote-debugging-port=0',f'http://127.0.0.1:{S.server_port}/index.html'],stderr=subprocess.DEVNULL)
            ok=fin.wait(50); c.terminate(); c.wait(10); S.shutdown(); K=json.loads(va('GET','/api/cartouches')[2])
        finally: s.terminate(); s.wait(10)
    if not ok: sys.exit('Chrome n’a rien rendu')
    return res,K
from concurrent.futures import ThreadPoolExecutor
if VRAIS: o,K=essai('fr')
else:
    with ThreadPoolExecutor(2) as X: (o,K),(o2,K2)=X.map(essai,('fr','en'))
if VRAIS:
    for k,x in o.items(): print('\n'+k,'\n ',x if k=='erreur' else x['err'] or {a:b for a,b in x['v'].items() if b not in('',None,{})},*([] if k=='erreur' else ['\n   ! '+a for a in x['al'][1:]]))
    sys.exit()
ko=n=0
def v(nom,x,*a):
    global ko,n; n+=1
    if not x: ko+=1; print('KO',nom,*a)
v('erreur',not o.get('erreur'),o.get('erreur')); b=o['bon']['v']; c=M['308win']
v('charge lue',b and (b['calibre'],b['balle_nom'],b['balle_gr'],b['balle_mm'],b['balle_g1'],b['balle_g7'],b['culot'],b['cul_mm'],b['cul_petit_mm'],b['poudre'],b['charge_g'],b['col_mm'],b['etui_mm'],b['source'],b['notes'])==('308win','Hornady BTHP 30501',168,31.3,.45,None,'fuyant',4.17,6.9,'Vihtavuori N140',2.7,c['col'],c['L3'],'Fichier GRT : bon.grtload','Dans GRT : canon 609.6 mm, pas 254 mm') and abs(b['etui_gr']-c['etui_gr'])<.06,b)
v('charge a controler',any('table du fabricant' in x for x in o['bon']['al'])); v('calibre reconnu par ses cotes',o['cotes']['v'] and o['cotes']['v']['calibre']=='308win',o['cotes'])
m=o['masse']; v('masse changee sous un ancien nom',m['v']['balle_gr']==180 and not m['v']['balle_nom'] and m['v']['balle_g1'] is None and any('168 gr' in x and '180 gr' in x for x in m['al']),m)
v('calibre inconnu refuse',not o['inconnu']['ouvert'] and 'Wildcat' in o['inconnu']['err'],o['inconnu'])
for k in('vectan','faux4350'): x=o[k]; v(k+' : poudre absente, ni remplacee ni chargee',x['v']['poudre']=='' and not x['v']['charge_g'] and any('absente' in y for y in x['al']),x)
v('culot plat',o['plat']['v']['culot']=='plat' and o['plat']['v']['cul_mm'] is None)
for k,p in(('varget','Varget (Hodgdon)'),('imr','IMR 4064 (Hodgdon)'),('win','W760 (Hodgdon)'),('acc','A-2495 (Hodgdon)'),('rs','Reload Swiss RS52')): v('poudre '+p,o[k]['v']['poudre']==p,o[k]['v']['poudre'])
v('diametre',any('diamètre' in x for x in o['diam']['al'])); v('fichiers etrangers refuses',all(not o[k]['ouvert'] and 'lisible' in o[k]['err'] for k in('html','bin')),o['html'],o['bin']); v('aucun code execute',not o['injection']['img'])
v('arme d un autre calibre ecartee',o['arme']['v']=='' and 'Autre' in o['arme']['al'][1],o['arme']); v('enregistree apres les 4 etapes',not o['fin']['ouvert'] and len(K)==1 and K[0]['poudre']=='Vihtavuori N140' and K[0]['charge_g']==2.7,o['fin'],K); v('alertes effacees ensuite',o['apres']==0,o['apres'])
o,K=o2,K2; v('erreur en',not o.get('erreur'),o.get('erreur')); v('anglais',o['bon']['al'][0].startswith('GRT file read') and 'Wildcat' in o['inconnu']['err'] and o['inconnu']['err'].startswith('Calibre “') and any('In GRT, the bullet' in x for x in o['masse']['al']),o['bon']['al'],o['inconnu']['err'],o['masse']['al'])
print(f'{n} controles, {ko} erreur(s)'); sys.exit(bool(ko))
