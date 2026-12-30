#!/usr/bin/env python3
"""Lecture de cibles : photos fabriquees (perspective, ombre, impacts connus) lues dans Chrome avec le vrai serveur, puis enregistrement et deuxieme serie.
Usage : .venv/bin/python outils/tester_cibles.py [photo.jpg ...] [--captures dossier]   les photos donnees sont lues dans l'ordre et leur resultat affiche"""
import http.server,io,json,math,os,pathlib,random,shutil,socket,subprocess,sys,tempfile,threading,time,urllib.error,urllib.request as u
import numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=pathlib.Path(__file__).resolve().parent.parent; a=sys.argv[1:]; CAP=None
if '--captures' in a: i=a.index('--captures'); CAP=pathlib.Path(a[i+1]); del a[i:i+2]; CAP.mkdir(parents=True,exist_ok=True)
def fabrique(imp,graine,penche=(.0,.0),ombre=0,tourne=0,taille=(1500,2000)):
    '''Cible C50 : z = 90 pixels par zone, trous sombres dechires, puis vue en perspective.'''
    rd=random.Random(graine); z=90; W=22*z; c=W/2; im=Image.new('RGB',(W,W),(214,214,210)); d=ImageDraw.Draw(im); d.ellipse([c-4*z,c-4*z,c+4*z,c+4*z],fill=(18,18,18)); fo=ImageFont.load_default(38)
    for k in(.5,*range(1,11)): d.ellipse([c-k*z,c-k*z,c+k*z,c+k*z],outline=(235,235,235) if k<4 else (90,90,90),width=3)
    for k in range(1,10):
        for x,y in((0,-1),(0,1),(1,0),(-1,0)): r=(10.5-k)*z; d.text((c+x*r,c+y*r),str(k),fill=(240,240,240) if k>6 else (30,30,30),font=fo,anchor='mm')
    for x,y in imp:
        n=26; P=[(c+x*z+rd.uniform(13,19)*math.cos(2*math.pi*i/n),c+y*z+rd.uniform(13,19)*math.sin(2*math.pi*i/n)) for i in range(n)]; noir=math.hypot(x,y)<4; d.polygon(P,fill=(70,66,60) if noir else (45,42,40),outline=(150,148,140) if noir else (110,105,100))
        if noir:
            for _ in range(9): t=rd.uniform(0,6.28); q=rd.uniform(6,20); d.line([(c+x*z+q*math.cos(t),c+y*z+q*math.sin(t)),(c+x*z+q*math.cos(t+.5),c+y*z+q*math.sin(t+.5))],fill=(170,168,160),width=3)
    w,h=taille; e=w*.47; q=[]; t=math.radians(tourne)
    for X,Y in((-1,-1),(1,-1),(1,1),(-1,1)): X,Y=X*math.cos(t)-Y*math.sin(t),X*math.sin(t)+Y*math.cos(t); k=1+penche[0]*X+penche[1]*Y; q.append((w/2+e*X/k,h/2+e*Y/k))
    s=[(0,0),(W,0),(W,W),(0,W)]; A=[];b=[]
    for (X,Y),(x,y) in zip(q,s): A+=[[X,Y,1,0,0,0,-x*X,-x*Y],[0,0,0,X,Y,1,-y*X,-y*Y]]; b+=[x,y]
    o=im.transform((w,h),Image.PERSPECTIVE,np.linalg.solve(np.array(A,float),np.array(b,float)),Image.BICUBIC,fillcolor=(120,105,85)).filter(ImageFilter.GaussianBlur(1)); m=np.asarray(o,float)
    if ombre: m=m*(1-ombre*np.linspace(0,1,w))[None,:,None]
    m=m+np.random.default_rng(graine).normal(0,3,m.shape); f=io.BytesIO(); Image.fromarray(m.clip(0,255).astype('uint8')).save(f,'JPEG',quality=88); return f.getvalue()
S1=[(-.62,.2),(1.7,-2.0),(5.9,-2.45),(5.2,4.7),(-1.75,-.75)]; S2=[(.95,.1),(2.9,-2.1),(4,3.4),(-1.4,-3.3),(-3.0,5.0)]
F={'s1.jpg':fabrique(S1,1,(.04,-.05),.15,3),'s2.jpg':fabrique(S1+S2,2,(-.05,.04),.25,-2),'autre.jpg':fabrique([(-6.2,-3.1),(2.2,1.4),(0.1,-2.05),(7.6,-1.2)],3,(0,.07),0,0),'chiffres.jpg':fabrique([(3.55,.05),(-2.5,-.05),(.05,1.5),(-.1,-5.4)],6,(.03,-.04),.1,2),'colles.jpg':fabrique(S1+S2+[(-1.45,-.95),(.75,-.25),(2.6,-2.3)],7,(.02,-.03),.15,1),'vierge.jpg':fabrique([],4,(.03,.03),.2,1)}
f=io.BytesIO(); Image.fromarray(np.random.default_rng(5).integers(60,200,(900,700,3)).astype('uint8')).save(f,'JPEG'); F['rien.jpg']=f.getvalue(); F['faux.jpg']=b'pas une image'; VR=[pathlib.Path(x) for x in a]
for i,x in enumerate(VR): F[f'vraie{i}.jpg']=x.read_bytes()
JS='''(async()=>{const NV=%d,CAPE=location.search=='?e',o={},q=i=>document.getElementById(i),w=t=>new Promise(r=>setTimeout(r,t)),lis=async n=>{const t=performance.now();await photo(new File([await(await fetch('/'+n)).blob()],n,{type:'image/jpeg'}));return{err:q('err').textContent,et:q('et').textContent,I:I.map(x=>({x:x.x,y:x.y,v:!!x.vieux,p:pointsImpact(x,balle())})),to:q('to').textContent,de:q('de').textContent,gr:q('gr').textContent,li:q('li').textContent,sd:q('sd').value,ms:Math.round(performance.now()-t),e:TP?.err}},garde=async()=>{q('f').requestSubmit();for(let i=0;i<60&&!q('zo').hidden;i++)await w(50);await w(150);return q('fe').textContent},seance=async(a,d,j)=>{q('ar').value=a;q('di').value=d;if(j)q('da').value=j;q('fs').requestSubmit();for(let i=0;i<60&&q('sc').hidden;i++)await w(50);return q('fse').textContent},seme=async()=>{let k=7;const al=()=>(k=k*16807%%2147483647)/2147483647;for(let i=0;i<16;i++){const m=1+Math.floor(i*.72),j=`2026-${String(m).padStart(2,'0')}-${String(4+i%%3*9).padStart(2,'0')}`,e=3.4-i*.1;for(let s=0;s<3;s++)await api('POST','api/cibles',{date:j,arme:i%%4==3?'Carabine':'Glock 17',munition:'Sellier & Bellot',distance_m:25,balle_mm:9,impacts:[...Array(5)].map(()=>({x:(al()+al()-1)*e,y:(al()+al()-1)*e})),anciens:[],notes:''})}await charge()};
if(location.hash=='#cap'){const i=new Image();i.src='attends.png';document.body.append(i)}
try{for(let i=0;i<100&&!document.body.dataset.pret;i++)await w(100);
if(location.hash=='#cap'){if(!q('fs').hidden)await seance('Glock 17','25');await seme();await lis(NV?'vraie0.jpg':'s1.jpg');await garde();await lis(NV>1?'vraie1.jpg':'s2.jpg');for(let i=2;i<NV;i++){await garde();await lis(`vraie${i}.jpg`)}if(CAPE)await garde();q('mes').querySelector('details').open=true;await fetch('/pret');return}
o.debut=[q('fs').hidden,q('sc').hidden,q('pro').hidden];o.refusS=await seance('x','9000');o.nouv=await seance('<img src=x>','25');o.pret=[q('fs').hidden,q('sc').hidden,q('sp').textContent];o.rien=await lis('rien.jpg');o.faux=await lis('faux.jpg');o.vierge=await lis('vierge.jpg');o.chiffres=await lis('chiffres.jpg');o.s1=await lis('s1.jpg');o.zt=q('zt').textContent;o.cache=[q('sc').hidden,q('pro').hidden];o.g1=await garde();o.s2=await lis('s2.jpg');
const c=q('cv'),r=c.getBoundingClientRect(),P=(t,x,y)=>c.dispatchEvent(new PointerEvent(t,{clientX:r.left+(x+10.2)/20.4*r.width,clientY:r.top+(y+10.2)/20.4*r.height,pointerId:1,bubbles:true})),n=I.length;c.setPointerCapture=()=>{};
{const b=c.getBoundingClientRect();r.x=b.x;r.y=b.y}const tape=(x,y)=>{P('pointerdown',x,y);P('pointerup',x,y)};tape(-7,-7);o.plus=I.length-n;P('pointerdown',-7,-7);P('pointermove',-6,-7);P('pointerup',-6,-7);o.glisse=[I.at(-1).x,I.at(-1).y];q('ch').click();o.gris=I.at(-1).vieux;q('su').click();o.moins=I.length-n;
o.g2=await garde();o.colles=await lis('colles.jpg');o.autre=await lis('autre.jpg');q('an').click();o.ann=[q('zo').hidden,q('sc').hidden,q('sp').textContent];o.cartes=q('sl').children.length;o.lignes=q('mes').querySelectorAll('.ser').length;o.img=document.querySelectorAll('main img').length;o.courbe=document.querySelectorAll('#pg circle').length;
q('sl').children[0].querySelector('button').click();o.modif={n:serie().length,to:q('to').textContent,img:!!img};q('no').value='corrige';await garde();q('ms').click();q('mu').value='Essai';q('fs').requestSubmit();for(let i=0;i<60&&q('sc').hidden;i++)await w(50);o.seance=S.map(s=>[s.munition,s.arme,s.impacts.length,s.notes]);{const m=C;C=null;reprend();o.garde=cle(C)==cle(m)}q('fi').click();reprend();o.fini=[C,q('fs').hidden,q('sc').hidden];q('mes').querySelector('.sea>.bt button').click();o.repris=[!!C,q('sp').textContent];o.S2=S.slice();
o.vraies=[];o.K=S.slice();for(const s of S)await api('DELETE','api/cibles/'+s.id);await seme();o.an={tu:q('tu').textContent,te:q('te').textContent,pts:document.querySelectorAll('#pg circle').length,mois:q('mo').children.length,sea:q('mes').children.length};q('fa').value='Carabine';q('fa').onchange();o.filtre=document.querySelectorAll('#pg circle').length;q('fm').value='g';q('fm').onchange();o.grp=q('pc').textContent;q('fa').value='';q('fm').value='p';for(const s of S)await api('DELETE','api/cibles/'+s.id);await charge();for(let i=0;i<NV;i++){o.vraies.push(await lis(`vraie${i}.jpg`));await garde()}o.manque=[...MANQUE]}catch(e){o.erreur=String(e.stack)}await fetch('/resultat',{method:'POST',body:JSON.stringify(o)})})()'''%len(VR)
ch=shutil.which('google-chrome') or shutil.which('chromium')
if not ch: sys.exit('Chrome introuvable : lecture de cibles non testee')
def port():
    with socket.socket() as s: s.bind(('127.0.0.1',0)); return s.getsockname()[1]
def essai(langue):
    fin=threading.Event(); pret=threading.Event(); res={}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as T:
        P=port(); B=f'http://127.0.0.1:{P}'; s=subprocess.Popen([sys.executable,'-m','uvicorn','--app-dir',str(R/'app'),'serveur:app','--port',str(P)],env=dict(os.environ,SANS_COMPTE='1',ARMES_DB=T+'/e.db',PYTHONDONTWRITEBYTECODE='1'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def va(m,x,b=None):
            try: r=u.urlopen(u.Request(B+x,b,{'Content-Type':'application/json'},method=m),timeout=20); return r.status,r.headers,r.read()
            except urllib.error.HTTPError as e: return e.code,e.headers,e.read()
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(s,*a): pass
            def fait(s):
                b=s.rfile.read(int(s.headers.get('Content-Length') or 0)) or None; h={}; k=s.path[1:]
                if s.path=='/resultat': res.update(json.loads(b)); r=(200,{},b'{}')
                elif k in F: r=(200,{'Content-Type':'image/jpeg'},F[k])
                elif k=='attends.png': pret.wait(30); r=(404,{},b'')      # la capture attend la fin de la lecture
                elif k=='pret': pret.set(); r=(200,{},b'{}')
                elif k=='essai.js': r=(200,{'Content-Type':'text/javascript; charset=utf-8'},JS.encode())
                else: r=va(s.command,s.path,b)
                c=r[2].replace(b'</body>',b'<script src="essai.js"></script></body>') if k.startswith('cibles.html') else r[2]
                s.send_response(r[0]); s.send_header('Content-Type',r[1].get('Content-Type','application/json'))
                if r[1].get('Content-Security-Policy'): s.send_header('Content-Security-Policy',r[1]['Content-Security-Policy'])      # memes regles que le vrai site
                s.send_header('Content-Length',str(len(c))); s.send_header('Set-Cookie','langue='+langue); s.end_headers(); s.wfile.write(c)
                if s.path=='/resultat': fin.set()
            do_GET=do_POST=do_PUT=do_DELETE=fait
        try:
            for _ in range(100):
                try: va('GET','/api/options'); break
                except OSError: time.sleep(.1)
            S=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); S.handle_error=lambda *a:None; threading.Thread(target=S.serve_forever,daemon=True).start(); A=f'http://127.0.0.1:{S.server_port}/'; base=[ch,'--headless=new','--disable-gpu','--no-first-run','--hide-scrollbars']
            if langue=='cap':
                for n,(x,y) in {'ordinateur':(1280,2600),'telephone':(500,2300),'telephone?e':(500,3900)}.items():
                    for z in json.loads(va('GET','/api/cibles')[2]): va('DELETE',f"/api/cibles/{z['id']}")
                    pret.clear()
                    subprocess.run([*base,'--user-data-dir='+T+'/'+n[:9]+str(y),f'--window-size={x},{y}',f'--screenshot={CAP/n.replace('?','_')}.png',A+'cibles.html'+('?e' if '?' in n else '')+'#cap'],stderr=subprocess.DEVNULL,timeout=50)
                S.shutdown(); return {},[]
            lancer=lambda x:subprocess.Popen([*base,'--user-data-dir='+T+'/c','--remote-debugging-port=0',x],stderr=subprocess.DEVNULL)
            if langue=='en': c=lancer(A+'theme.js'); time.sleep(1.5); c.terminate(); c.wait(10)
            c=lancer(A+'cibles.html'); ok=fin.wait(80); c.terminate(); c.wait(10); S.shutdown(); K=json.loads(va('GET','/api/cibles')[2]); K=res.pop('K',K); res['refus']=[va('POST','/api/cibles',json.dumps(dict(date=d,balle_mm=b,impacts=i)).encode())[0] for d,b,i in(('2026-01-02',9,[]),('2026-01-02',40,[dict(x=0,y=0)]),('2999-01-01',9,[dict(x=0,y=0)]),('2026-01-02',9,[dict(x=99,y=0)]),('2026-01-02',9,[dict(x=0,y=0)]*61))]
        finally: s.terminate(); s.wait(10)
    if not ok: sys.exit('Chrome n’a rien rendu')
    return res,K
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(3) as X: l=list(X.map(essai,('fr','en',*(['cap'] if CAP else []))))
(o,K),(o2,_)=l[:2]; n=ko=0
def v(t,x):
    global n,ko; n+=1
    try: x=x()
    except Exception as e: x=False; t+=f' ({e!r})'
    if not x: ko+=1; print('ECHEC',t)
def juste(I,V,tol=.16): return len(I)==len(V) and all(min(math.hypot(q['x']-x,q['y']-y) for q in I)<tol for x,y in V)
pts=lambda x,y:max(0,min(10,11-math.ceil(max(1,math.hypot(x,y)-.18))))
v('aucune erreur',lambda:'erreur' not in o and 'erreur' not in o2)
v('photo sans cible ou illisible : dit clairement',lambda:'non reconnue' in o['rien']['err'] and 'illisible' in o['faux']['err'])
v('cible vierge : aucun impact invente',lambda:o['vierge']['I']==[] and not o['vierge']['err'])
v('trous sur les chiffres 7, 8, 9 et 5',lambda:juste(o['chiffres']['I'],[(3.55,.05),(-2.5,-.05),(.05,1.5),(-.1,-5.4)],.2))
v('serie 1 : cinq impacts a leur place',lambda:juste(o['s1']['I'],S1)); v('serie 1 : points',lambda:o['s1']['to']==f"{sum(pts(*q) for q in S1)} / 50")
v('serie 2 : dix impacts, cinq deja comptes',lambda:juste(o['s2']['I'],S1+S2) and juste([q for q in o['s2']['I'] if not q['v']],S2)); v('serie 2 : cible precedente reconnue, points de la serie seule',lambda:o['s2']['sd'] and o['s2']['to']==f"{sum(pts(*q) for q in S2)} / 50")
v('trous colles a des impacts deja comptes : trois neufs, a leur place',lambda:juste([q for q in o['colles']['I'] if not q['v']],[(-1.45,-.95),(.75,-.25),(2.6,-2.3)],.22))
v('autre cible : pas confondue',lambda:o['autre']['sd']=='' and len([q for q in o['autre']['I'] if not q['v']])==4)
v('au doigt : ajouter, glisser, changer de serie, supprimer',lambda:o['plus']==1 and abs(o['glisse'][0]+6)<.1 and abs(o['glisse'][1]+7)<.1 and o['gris'] and o['moins']==0)
v('enregistre : deux series, anciens gardes, nom sans danger',lambda:o['g1']==o['g2']=='' and [len(x['impacts']) for x in K][:2]==[5,5] and [len(x['anciens']) for x in K][:2]==[0,5] and o['cartes']==2 and o['lignes']==0 and o['img']==0 and o['courbe']==1)
v('seance : le formulaire d abord, puis les series une a une',lambda:o['debut']==[False,True,True] and o['refusS'] and o['nouv']=='' and o['pret']==[True,False,'Ajouter la série 1'] and o['zt']=='Série 1' and o['cache']==[True,True] and o['ann']==[True,False,'Ajouter la série 3'])
v('seance : modifiee pour toutes ses series, gardee au rechargement, terminee, reprise',lambda:o['seance']==[['Essai','<img src=x>',5,''],['Essai','<img src=x>',5,'corrige']] and o['garde'] and o['fini']==[None,False,True] and o['repris']==[True,'Ajouter la série 3'])
v('annee : seances, moyenne, debut et fin compares, filtres',lambda:o['an']['pts']==16 and o['an']['sea']==16 and o['an']['mois']>=11 and '240' in o['an']['tu'] and 'premières séances' in o['an']['te'] and o['filtre']==4 and 'Groupement' in o['grp'])
v('modifier sans la photo',lambda:o['modif']['n']==5 and not o['modif']['img'] and K[1]['notes']=='corrige' and len(K[1]['anciens'])==5)
v('saisies fausses refusees',lambda:o['refus']==[422]*5)
v('anglais : rien d oublie',lambda:not [x for x in o2['manque'] if any(t in x.lower() for t in('impact','série','cible','trait ','photo ','groupement'))])
v('duree raisonnable',lambda:max(o[k]['ms'] for k in('s1','s2'))<15000)
print('durees (ms)',[o[k]['ms'] for k in('vierge','s1','s2') if k in o])
for x in o.get('vraies',[]): print(x['err'] or x['to'],x['de'],x['gr'],x['li'],'| e %.3f'%x['e'],x['ms'],'ms',[(round(q['x'],2),round(q['y'],2),q['p'],'ancien' if q['v'] else 'neuf') for q in x['I']])
if ko: print(json.dumps(dict(fr=o,manque=[x for x in o2.get('manque',[])]),ensure_ascii=False)[:5000])
print(n,'controles,',ko,'erreur(s)'); sys.exit(bool(ko))
