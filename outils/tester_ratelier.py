#!/usr/bin/env python3
"""Ratelier : une arme prise se retrouve dans tous les onglets. Vrai serveur, base neuve, dans Chrome, en francais et en anglais.
Usage : .venv/bin/python outils/tester_ratelier.py [--captures dossier]"""
import http.server,json,os,pathlib,shutil,socket,subprocess,sys,tempfile,threading,time,urllib.error,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
R=pathlib.Path(__file__).resolve().parent.parent; CAP=pathlib.Path(sys.argv[2]) if sys.argv[1:2]==['--captures'] else None
SC='vector-constantine-1-8x24-ffp-scff-32' if (R/'app/lunettes_vector.json').exists() else json.loads((R/'app/lunettes.json').read_text())['lunettes'][0]['id']
A=lambda n,k,t,c,s=False:dict(nom=n,calibre=k,type=t,canon_mm=c,pas_mm=250,pas_source='cip',silencieux=s)
ARMES=[A('300 AAC BLK 10,5 pouces','300blk','semi-auto',266.7,True),A('Tikka T3x','308win','verrou',600),A('Glock 17','9para','semi-auto',114),A('Levier','3030win','levier',508),A('Revolver','357mag','revolver',152)]
JS='''(async()=>{const q=i=>document.getElementById(i),w=t=>new Promise(r=>setTimeout(r,t)),p=location.pathname.slice(1)||'racine',att=async f=>{for(let i=0;i<120&&!f();i++)await w(50);if(!f())throw Error('attente '+f)},o={},fin=async(n)=>{o.manque=[...(window.MANQUE??[])];await fetch('/resultat/'+p+(location.hash?'2':''),{method:'POST',body:JSON.stringify(o)});if(n)location.href=n};
try{if(location.hash=='#cap'){await att(()=>document.body.dataset.pret);[...document.querySelectorAll('#ra button')].find(b=>/Prendre|Pick/.test(b.textContent)).click();return}
if(p=='racine'){await att(()=>document.body.dataset.pret);o.n=q('ra').children.length;o.pris=q('pris').hidden;q('aj').click();const G=[...q('ar').options].find(x=>x.text.startsWith('Glock'));q('ar').value=G.value;q('ar').onchange();o.pist=[[...q('lu').options].slice(1).map(x=>L.catalogue.find(l=>l.id==x.value).ret_forme),q('cn').textContent];q('ch').value='constantine';q('ch').oninput();o.pist.push(q('lu').options.length);q('ch').value='';q('ar').value=[...q('ar').options].find(x=>x.text.startsWith('300')).value;q('ar').onchange();q('ch').value='%s';q('ch').oninput();q('lu').value='%s';q('ca').selectedIndex=1;q('ze').value='5';q('f').requestSubmit();o.refus=q('fe').textContent;q('ze').value='50';q('ha').value='66';q('f').requestSubmit();await att(()=>!q('dlg').open);o.n2=q('ra').children.length;
const b=[...q('ra').children].find(x=>x.querySelector('h3').textContent.startsWith('300'));b.querySelector('button').click();o.pn=q('pn').textContent;o.pd=q('pd').textContent;o.marque=document.querySelectorAll('.pris').length;o.conf=localStorage.config;await fin('correcteur.html')}
else if(p=='correcteur.html'&&location.hash=='#pt'){await att(()=>q('lse').options.length&&!q('res').hidden);const P=LN.catalogue.filter(l=>l.ret_forme=='point'),Q=LN.catalogue.filter(l=>l.ret_forme=='cercle');o.np=P.length;if(P.length){q('arme').value=[...q('arme').options].find(x=>x.text.startsWith('Glock')).value;await q('arme').onchange();const L=l=>{q('lse').value=l.id;q('lse').onchange()},et=async()=>{await w(500);const c=document.querySelectorAll('#lsvg circle.rpr');return{forme:q('lfo').value,pt:+q('lpa').value,clic:q('clic').value,cach:q('lbl').hidden,eti:q('lpl1').textContent,lpc:q('lpc').hidden?'':q('lpc').textContent,al:q('lal').textContent,ray:+c[0]?.getAttribute('r'),cer:document.querySelectorAll('#lsvg circle.rfc').length,lien:q('lsr').textContent,err:q('err').textContent}};
q('v').value=350;q('bc').value=.15;q('loi').value='G1';q('zero').value=10;q('dist').value=25;q('haut').value=45;L(P.find(l=>l.ret_pas==3&&l.clic==1));o.p3=await et();L(P.find(l=>l.ret_pas==6&&l.clic==1));q('haut').value=22;o.p6=await et();L(P.find(l=>l.clic==null));o.sans=await et();L(Q[0]);o.cer=await et();L(LN.catalogue.find(l=>!l.ret_forme));o.apres=await et();q('lfo').value='point';q('lfo').onchange();o.main=await et()}await fin('index.html#arme')}
else if(p=='correcteur.html'){await att(()=>q('lse').options.length&&!q('res').hidden&&q('lph').textContent);Object.assign(o,{arme:q('arme').selectedOptions[0].text,carte:q('carte').selectedOptions[0].text,lse:q('lse').value,forme:q('lfo').value,clic:q('clic').value,zero:q('zero').value,haut:q('haut').value,neuf:JSON.parse(localStorage.corrL)[q('arme').value].neuf??0});await fin('index.html')}
else if(p=='index.html'){await att(()=>q('arme').options.length>1&&q('carte').options.length>1);await w(300);if(location.hash=='#arme'){o.dlg=q('dlg').open;await att(()=>q('wmo').options.length||performance.now()>2e4);o.nm=q('wmo').options.length;if(o.nm>1){const ch=async(t,k)=>{q('wmo').value=[...q('wmo').options].find(x=>x.text==t).value;q('wmo').onchange();q('wve').value=[...q('wve').options].find(x=>x.text.startsWith(k)).value;q('wve').onchange()},vu=()=>[q('wc').value,q('wt').value,+q('wl').value,+q('wp').value,q('wps').value,q('wo').value];
await ch('T3x TAC A1','308 Win');o.tikka=vu();await ch('MR223','223 Rem');o.hk=vu();q('w').requestSubmit();await w(50);q('w').requestSubmit();await w(50);o.pas=q('we').textContent;q('wr').click();await ch('Glock 17','9 x 19');o.glock=vu();o.manque2=[...(window.MANQUE??[])];for(let i=0;i<3;i++){if(i)q('w').requestSubmit();else etape(1);await w(80)}await fin();q('w').requestSubmit();return}return fin()}Object.assign(o,{arme:q('arme').selectedOptions[0].text,carte:q('carte').selectedOptions[0].text});await fin('developpement.html')}
else if(p=='developpement.html'){await att(()=>q('arme').options.length>1);await w(200);o.arme=q('arme').selectedOptions[0].text;await fin('carnet.html')}
else if(p=='carnet.html'){await att(()=>!q('aj').disabled);await w(400);q('aj').click();o.arme=q('arme').selectedOptions[0]?.text;o.carte=q('carte').selectedOptions[0]?.text;await fin('cibles.html')}
else if(p=='cibles.html'){await att(()=>document.body.dataset.pret);o.arme=q('ar').value;o.mun=q('mu').value;o.balle=q('ba').value;await fin('correcteur.html#pt')}
}catch(e){o.erreur=String(e.stack);await fin()}})()'''%(SC[-7:],SC)
ch=shutil.which('google-chrome') or shutil.which('chromium')
if not ch: sys.exit('Chrome introuvable : ratelier non teste')
def port():
    with socket.socket() as s: s.bind(('127.0.0.1',0)); return s.getsockname()[1]
def essai(lg):
    res={}; fin=threading.Event()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as T:
        P=port(); B=f'http://127.0.0.1:{P}'; s=subprocess.Popen([sys.executable,'-m','uvicorn','--app-dir',str(R/'app'),'serveur:app','--port',str(P)],env=dict(os.environ,SANS_COMPTE='1',ARMES_DB=T+'/e.db',PYTHONDONTWRITEBYTECODE='1'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def va(m,x,b=None):
            if isinstance(b,dict): b=json.dumps(b).encode()
            try: r=u.urlopen(u.Request(B+x,b,{'Content-Type':'application/json'},method=m),timeout=30); return r.status,r.headers,r.read()
            except urllib.error.HTTPError as e: return e.code,e.headers,e.read()
        j=lambda *a:json.loads(va(*a)[2])
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(s,*a): pass
            def fait(s):
                b=s.rfile.read(int(s.headers.get('Content-Length') or 0)) or None; k=s.path
                if k.startswith('/resultat/'): res[k[10:]]=json.loads(b); r=(200,{},b'{}')
                elif k=='/essai.js': r=(200,{'Content-Type':'text/javascript; charset=utf-8'},JS.encode())
                else: r=va(s.command,k,b)
                c=r[2].replace(b'</body>',b'<script src="essai.js"></script></body>'); s.send_response(r[0]); s.send_header('Content-Type',r[1].get('Content-Type','application/json'))
                if r[1].get('Content-Security-Policy'): s.send_header('Content-Security-Policy',r[1]['Content-Security-Policy'])
                s.send_header('Content-Length',str(len(c))); s.send_header('Set-Cookie','langue='+lg); s.end_headers(); s.wfile.write(c)
                if k=='/resultat/index.html2' or b and b'"erreur"' in b: fin.set()
            do_GET=do_POST=do_PUT=do_DELETE=fait
        try:
            for _ in range(100):
                try: va('GET','/api/options'); break
                except OSError: time.sleep(.1)
            K=j('GET','/api/options')['calibres']; ids=[]
            for a in ARMES:
                if a['calibre'] not in K: a=dict(a,calibre=next(k for k,c in K.items() if bool(c.get('poing'))==(a['canon_mm']<260)))
                ids.append(j('POST','/api/armes',a)['id'])
            k=dict(nom='220 gr, 0,52 g',calibre='300blk',balle_nom='Sierra 220 HPBT',balle_g1=.629,balle_gr=220,poudre='Vihtavuori N110',charge_g=.52,col_mm=56); kid=json.loads(va('POST','/api/cartouches',k)[2]); res['kid']=kid
            C=lambda **z:va('POST','/api/configs',dict(dict(arme_id=ids[1]),**z))[0]
            res['refus']=[C(arme_id=999),C(lunette='rien'),C(cartouche_id=kid.get('id')),C(zero_m=2),C(haut_mm=900)]
            cid=j('POST','/api/configs',dict(arme_id=ids[3],lunette=SC))['id']; res['mod']=[va('PUT',f'/api/configs/{cid}',dict(arme_id=ids[3],zero_m=80))[0],j('GET','/api/configs')[0]['zero_m']]; va('DELETE',f'/api/armes/{ids[3]}'); res['cascade']=j('GET','/api/configs')
            S=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); S.handle_error=lambda *a:None; threading.Thread(target=S.serve_forever,daemon=True).start(); U=f'http://127.0.0.1:{S.server_port}/'; base=[ch,'--headless=new','--disable-gpu','--no-first-run','--hide-scrollbars']
            if CAP and lg=='cap':
                va('POST','/api/configs',dict(arme_id=ids[0],lunette=SC,cartouche_id=kid['id'],zero_m=50,haut_mm=66)); va('POST','/api/configs',dict(arme_id=ids[1],lunette=SC,zero_m=100))
                CAP.mkdir(parents=True,exist_ok=True)
                for n,t in(('ordinateur','1280,1250'),('telephone','500,2400')): subprocess.run([*base,f'--user-data-dir={T}/{n}','--window-size='+t,'--virtual-time-budget=6000',f'--screenshot={CAP}/ratelier_{n}.png',U+'ratelier.html#cap'],stderr=subprocess.DEVNULL,timeout=50)
                return {}
            la=lambda x:subprocess.Popen([*base,'--user-data-dir='+T+'/c','--remote-debugging-port=0',x],stderr=subprocess.DEVNULL)
            if lg=='en': c=la(U+'theme.js'); time.sleep(1.5); c.terminate(); c.wait(10)
            c=la(U); fin.wait(60); n0=len(ids)-1
            for _ in range(40 if res.get('index.html2',{}).get('nm',0)>1 else 0):
                if len(j('GET','/api/armes'))>n0: break
                time.sleep(.1)
            c.terminate(); c.wait(10); S.shutdown(); res['armes']=j('GET','/api/armes')
        finally: s.terminate(); s.wait(10)
    return res
with ThreadPoolExecutor(3) as X: l=list(X.map(essai,('fr','en',*(['cap'] if CAP else []))))
o,o2=l[:2]; n=ko=0
def v(t,x):
    global n,ko; n+=1
    try: x=x()
    except Exception as e: x=False; t+=f' ({e!r})'
    if not x: ko+=1; print('ECHEC',t)
N='300 AAC BLK 10,5 pouces'; M='220 gr, 0,52 g'
v('aucune erreur',lambda:not [k for z in(o,o2) for k,x in z.items() if isinstance(x,dict) and 'erreur' in x])
v('serveur : arme, lunette, calibre et bornes verifies',lambda:o['refus']==[404,404,422,422,422])
v('serveur : modifie, et retire avec son arme',lambda:o['mod']==[200,80] and o['cascade']==[])
v('racine : le ratelier, une place par arme, rien de pris',lambda:o['racine']['n']==4 and o['racine']['pris'] and o['racine']['n2']==4)
v('zero absurde refuse',lambda:'zéro' in o['racine']['refus'])
v('arme prise : montree avec sa lunette et sa cartouche',lambda:o['racine']['pn']==N and M in o['racine']['pd'] and 'zéro à 50 m' in o['racine']['pd'] and o['racine']['marque']==1)
v('correcteur : arme, cartouche, lunette, clic, zero et hauteur',lambda:(lambda c:c['arme']==N and c['carte']==M and c['lse']==SC and c['zero']=='50' and c['haut']=='66' and not c['neuf'] and ('scff-32' not in SC or (c['forme'],c['clic'])==('fer','mrad:0.1')))(o['correcteur.html']))
v('simulateur, developpement et carnet : meme arme',lambda:o['index.html']['arme']==o['developpement.html']['arme']==o['carnet.html']['arme']==N and o['index.html']['carte']==o['carnet.html']['carte']==M)
v('cibles : arme, munition et diametre',lambda:o['cibles.html']['arme']==N and o['cibles.html']['mun']==M and 7.7<float(o['cibles.html']['balle'])<7.9)
v('ajouter une arme : ouvre le formulaire du simulateur',lambda:o['index.html2']['dlg'])
if (R/'app/armes_types.json').exists():
    G=json.loads((R/'app/armes_types.json').read_text()); X=o['index.html2']
    v('modeles : carabine, pas a lire, pistolet',lambda:X['nm']==len(G)+1 and X['tikka'][:2]==['308win','verrou'] and X['tikka'][4]=='fabricant' and 250<X['tikka'][3]<285 and X['hk'][:4]==['223rem','semi-auto',420,0] and 'pas de rayure' in X['pas'] and X['glock']==['9luger','semi-auto',114,250,'cip','Glock 17 9 x 19 (9 mm Luger)'])
    v('modeles : enregistre',lambda:any(a['nom'].startswith('Glock 17 9 x 19') and a['canon_mm']==114 for a in o['armes']))
    v('modeles : rien d oublie en anglais',lambda:not [x for x in o2['index.html2']['manque2'] if any(t in x.lower() for t in('modèle','rempli','pas ','canon','calibre','arme'))])
if (R/'app/lunettes_points.json').exists():
    Z=o['correcteur.html2']; X=Z['p3']
    v('pistolet : points rouges seulement, recherche ouverte',lambda:len(o['racine']['pist'][0])>=80 and set(o['racine']['pist'][0])<={'point','cercle'} and 'points rouges' in o['racine']['pist'][1] and o['racine']['pist'][2]>1)
    v('point rouge : taille, couverture, hauteur a mesurer',lambda:X['forme']=='point' and X['pt']==3 and X['clic']=='moa:1' and X['cach'] and X['eti']=='Diamètre du point' and '2,2 cm' in X['lpc'] and 'sur un pistolet' in X['al'] and not X['err'])
    v('point rouge : dessin a l echelle',lambda:abs(Z['p6']['ray']/X['ray']-2)<.25 and 'sur un pistolet' not in Z['p6']['al'])
    v('point rouge : clic non publie signale',lambda:'Valeur du clic' in Z['sans']['al'] and 'Valeur du clic' not in Z['p6']['al'])
    v('point rouge : cercle, puis retour a une lunette',lambda:Z['cer']['cer']==1 and not Z['cer']['cach'] and Z['apres']['forme']=='croix' and Z['apres']['pt'] in(.5,2) and not Z['apres']['lpc'] and Z['main']['forme']=='point' and Z['main']['pt']==3)
    v('point rouge : rien d oublie en anglais',lambda:not [x for x in o2['correcteur.html2']['manque'] if any(t in x.lower() for t in('point','cercle','clic','hauteur','diam','revendeur','couvre'))])
v('anglais : rien d oublie',lambda:not [x for x in o2['racine']['manque'] if x not in(N,M) and not any(x.startswith(a['nom']) for a in ARMES) and any(t in x.lower() for t in('lunette','arme','râtelier','zéro','prendre','prise','cartouche'))])
if ko: print(json.dumps(dict(fr=o,en=o2.get('racine')),ensure_ascii=False)[:4500])
print(n,'controles,',ko,'erreur(s)'); sys.exit(bool(ko))
