#!/usr/bin/env python3
"""Import Garmin Xero : lecture de chaque format et formulaire du carnet, dans Chrome, en francais et en anglais.
Fichiers fabriques ici, sur le modele de vrais exports. Usage : python3 outils/tester_xero.py [capture.png]"""
import base64,http.server,io,json,pathlib,shutil,struct,subprocess,sys,tempfile,threading,zipfile
R=pathlib.Path(__file__).resolve().parent.parent/'app/static'; B='\ufeff'
def fit(V,poids=1680,n=None,ts=1155285871):
    d=b''
    def m(l,g,F): 
        nonlocal d; d+=bytes([0x40|l,0,0])+struct.pack('<HB',g,len(F))+b''.join(bytes([a,t,0x86 if t==4 else 0x84]) for a,t,_ in F)
        d+=bytes([l])+b''.join(v.to_bytes(t,'little') for _,t,v in F)
    m(0,0,[(0,1,54),(1,2,1)]); m(1,387,[(253,4,ts),(0,4,min(V)),(5,2,poids),(3,2,len(V) if n is None else n)])
    for i,v in enumerate(V): m(2,388,[(253,4,ts+9*i),(0,4,v),(1,2,i+1)])
    return struct.pack('<BBHI4sH',14,32,21114,len(d),b'.FIT',0)+d+b'\0\0'
def neuf(titre,unite,V,moy,date,poids='168.0',note='',l=('Speed','AVERAGE SPEED','Projectile Weight (GRAINS)','Session Note','Date')):
    q=lambda x:f'"{x}"' if ',' in x else x
    return '\n'.join([B+titre,f'{B}#,{l[0]} ({unite}),Δ Avg ({unite}),KE (J),Power Factor (N⋅s),Time,Clean Bore,Cold Bore,Shot Notes']+[f'{i+1},{q(v)},"1,0",,,10:0{i%10}:00,,,' for i,v in enumerate(V)]+['-,,,,,,',f'{l[1]},{q(moy)},,,,,','STD DEV,"2,5",,,,,',f'{l[2]},{poids},,,,,',f'{l[3]},{note},,,,,','-,,,,,,',f'{l[4]},"{date}",,,,,','All shots included in the calculations,,,,,,'])
def ancien(V,date): return '\n'.join([B+'"308 essai, 2,85 g"','#,SPEED (MPS),Δ AVG (MPS),KE (J),POWER FACTOR (N⋅S),TIME,CLEAN BORE,COLD BORE,SHOT NOTES']+[f'{i+1}, {v}, 1.0, , , 18.19.39, , , "" ' for i,v in enumerate(V)]+['-,,,,,,','AVERAGE SPEED,801.0,,,,,,,','SESSION NOTE,"",,,,,,,','-,,,,,,',f'DATE, "{date}",,,,,','All shots included in the calculations,,,,,,,'+B])
def xlsx(S):
    b=io.BytesIO(); z=zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED); T=[]
    def c(r,k,v): T.append(v); return f'<c r="{k}{r}" t="s"><v>{len(T)-1}</v></c>'
    for n,(titre,V,date) in enumerate(S,1):
        L=[[titre],['#','SPEED (FPS)']]+[[str(i+1),v] for i,v in enumerate(V)]+[[],['DATE',date]]
        z.writestr(f'xl/worksheets/sheet{n}.xml','<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+''.join(f'<row r="{r}">'+''.join(c(r,'AB'[k],v) for k,v in enumerate(l))+'</row>' for r,l in enumerate(L,1))+'</sheetData></worksheet>')
    z.writestr('xl/sharedStrings.xml','<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'+''.join(f'<si><t>{t}</t></si>' for t in T)+'</sst>'); z.close(); return b.getvalue()
F={'a.fit':fit([800000,802000,801500]),'exclu.fit':fit([800000,802000],n=3),'coupe.fit':fit([800000,802000])[:60],'vide.fit':fit([800000],n=0)[:0]+b'\x0e\x20\x00\x00\x00\x00\x00\x00.FIT\0\0',
 'us.csv':neuf('308, essai 2','FPS',['2,610.3','2,622.4'],'2,616.4','SEPTEMBER 01, 2026 10:44',note='"vent, 2 m/s"'),
 'de.csv':neuf('Test','MPS',['696,7','701,9'],'699,3','OKTOBER 04, 2024 18:41',l=('Tempo','AVERAGE SPEED','Gewicht des Projektils (GRAN)','Trainingsnotiz','Datum')),
 'fr.csv':neuf('Séance','M/S',['696,7','701,9'],'699,3','AOÛT 04, 2026 18:41',poids='55.0',l=('Vitesse','VITESSE MOYENNE','Poids du projectile (GRAINS)','Note de séance','Date')),
 'fi.csv':ancien(['800.0','802.0'],'12. May 2024 at 18.19'),'ambigu.csv':ancien(['800.0','802.0'],'05/07/2026 18:19'),
 'long.csv':neuf('Long','MPS',['800.0']*101,'800.0','MAY 05, 2026 15:15'),'unite.csv':neuf('U','KM/H',['2900.0'],'2900.0','MAY 05, 2026 15:15'),
 'x.xlsx':xlsx([('Une',['2600.0','2610.0'],'April 6, 2024 at 1:36\u202fPM'),('Deux',['2700.0','2710.0','2705.0'],'April 7, 2024 at 1:36\u202fPM')]),
 'autre.csv':'Series;Shot;Speed\n1;1;800','image.png':b'\x89PNG\r\n\x1a\n'+b'\0'*40}
F={n:base64.b64encode(x.encode() if isinstance(x,str) else x).decode() for n,x in F.items()}
C=dict(calibre='c308',poudre='N140',charge_g=2.85,balle_gr=168,col_mm=71,canon_mm=600); envoi=[]
API={'compte/etat':dict(connecte=True,local=False,partage=False),'options':dict(calibres=dict(c308=dict(nom='.308 Winchester'))),'armes':[dict(id=1,nom='Tikka',calibre='c308',canon_mm=600)],
 'cartouches':[dict(C,id=1,nom='168 gr'),dict(C,id=2,nom='55 gr',balle_gr=55)],'references':[],'amorces':dict(groupes=[],sans=0,sertis=dict(groupes=[],sans=0)),'plans':[],
 'tirs':[dict(id=9,arme_id=1,cartouche_id=1,date='2024-05-12',chrono='radar',distance_m=0,vitesses=[800,802],temp=None,alt=0,lot='',notes='',partage=False,cible_m=None,fige=dict(recette=C,arme_nom='Tikka',cartouche_nom='168 gr'),analyse=None)]}
JS='''<script>(async()=>{const F=%s,q=i=>document.getElementById(i),w=t=>new Promise(r=>setTimeout(r,t)),o={};
const fic=n=>new File([Uint8Array.from(atob(F[n]),c=>c.charCodeAt(0))],n),etat=()=>({vit:q('vit').value,uni:q('uni').value,date:q('date').value,chrono:q('chrono').value,notes:q('notes').value,m:q('xm').textContent,a:q('xa').textContent,choix:q('xsb').hidden?0:q('xs').length,st:q('st').textContent});
const met=async(...n)=>{const d=new DataTransfer;for(const x of n)d.items.add(fic(x));q('xf').files=d.files;q('xf').dispatchEvent(new Event('change'));await w(250);return etat()};
try{while(q('aj').disabled||!q('mes').children.length)await w(50);
for(const n in F){q('aj').click();q('chrono').value='optique';o[n]=await met(n);q('an').click()}
q('aj').click();o.multi=await met('a.fit','us.csv','autre.csv');q('xs').value='1';q('xs').dispatchEvent(new Event('change'));await w(60);o.second=etat();
q('an').click();q('aj').click();await w(60);o.neuf=etat();q('notes').value='à moi';o.garde=await met('a.fit');q('carte').value='2';q('carte').dispatchEvent(new Event('change'));await w(60);o.balle=etat();
q('carte').value='1';q('carte').dispatchEvent(new Event('change'));q('ok').click();await w(300);o.msg=q('msg').textContent;o.uni=localStorage.uni??null;
o.manque=[...MANQUE];q('aj').click();await met('x.xlsx');q('xb').scrollIntoView()}catch(e){o.erreur=String(e.stack)}await fetch('/resultat',{method:'POST',body:JSON.stringify(o)})})()</script>'''%json.dumps(F)
fin=threading.Event(); res={}
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a): super().__init__(*a,directory=str(R))
    def log_message(s,*a): pass
    def rend(s,b,t='application/json'): s.send_response(200); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.send_header('Set-Cookie','langue='+s.server.langue); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        if s.path.startswith('/api/'): return s.rend(json.dumps(API.get(s.path[5:],{})).encode())
        if s.path=='/debut': return s.rend(b'<meta http-equiv=refresh content="0;url=/carnet.html">','text/html')
        if s.path=='/carnet.html': return s.rend((R/'carnet.html').read_bytes().replace(b'</body>',JS.encode()+b'</body>'),'text/html; charset=utf-8')
        super().do_GET()
    def do_POST(s):
        b=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        if s.path=='/resultat': res.update(b); fin.set()
        else: envoi.append(b)
        s.rend(b'{"id":1}')
ch=shutil.which('google-chrome') or shutil.which('chromium')
if not ch: sys.exit('Chrome introuvable : import Xero non teste')
def essai(l,capture=None):
    res.clear(); envoi.clear(); fin.clear(); S=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); S.langue=l; S.handle_error=lambda *a:None; threading.Thread(target=S.serve_forever,daemon=True).start(); u=f'http://127.0.0.1:{S.server_port}/debut'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        o=[ch,'--headless=new','--disable-gpu','--no-first-run','--user-data-dir='+d]
        if capture: subprocess.run(o+['--window-size=520,1000','--virtual-time-budget=15000','--screenshot='+capture,u],stderr=subprocess.DEVNULL,timeout=60)
        else:
            c=subprocess.Popen(o+['--remote-debugging-port=0',u],stderr=subprocess.DEVNULL); ok=fin.wait(40); c.terminate(); c.wait(10)
            if not ok: sys.exit('Chrome n’a rien rendu')
    S.shutdown(); return dict(res),list(envoi)
ko=n=0
def v(nom,x,*a):
    global ko,n; n+=1
    if not x: ko+=1; print('KO',nom,*a)
o,e=essai('fr'); v('erreur',not o.get('erreur'),o.get('erreur'))
def lu(n,vit,date,*al):
    x=o[n]; v(n,x['vit']==vit and x['date']==date and x['chrono']=='radar' and x['uni']=='1' and (all(a in x['a'] for a in al) if al else not x['a']),x)
lu('a.fit','800 802 801,5','2026-08-10'); lu('exclu.fit','800 802','2026-08-10','résumé du fichier','mêmes vitesses'); lu('us.csv','795,62 799,31','2026-09-01'); lu('de.csv','696,7 701,9','2024-10-04')
lu('fr.csv','696,7 701,9','2026-08-04','balle de 55 gr'); lu('fi.csv','800 802','2024-05-12','mêmes vitesses'); v('ambigu',o['ambigu.csv']['vit']=='800 802' and 'Date non trouvée' in o['ambigu.csv']['a'],o['ambigu.csv'])
lu('x.xlsx','822,96 826,01 824,48','2024-04-07'); v('deux feuilles',o['x.xlsx']['choix']==2); v('note',o['us.csv']['notes']=='Xero : 308, essai 2 · vent, 2 m/s',o['us.csv'])
for k,t in(('coupe.fit','abîmé'),('vide.fit','ne ressemble pas'),('autre.csv','ne ressemble pas'),('image.png','ne ressemble pas'),('unite.csv','Unité'),('long.csv','101 tirs')): v(k,t in o[k]['a'] and not o[k]['vit'] and o[k]['chrono']=='optique',o[k])
v('plusieurs',o['multi']['choix']==2 and o['multi']['vit'].startswith('795') and 'autre.csv' in o['multi']['a'],o['multi']); v('second',o['second']['vit']=='800 802 801,5' and o['second']['date']=='2026-08-10' and o['second']['notes']=='Xero : a',o['second'])
v('remis a zero',not o['neuf']['vit'] and not o['neuf']['a'] and not o['neuf']['choix'],o['neuf']); v('note gardee',o['garde']['notes']=='à moi'); v('balle',"balle de 168 gr" in o['balle']['a'],o['balle'])
v('envoi',len(e)==1 and e[0]['vitesses']==[800,802,801.5] and e[0]['chrono']=='radar' and e[0]['date']=='2026-08-10' and e[0]['cartouche_id']==1,e); v('unite preferee',o['uni'] is None,o['uni']); v('message',o['msg']=='Série enregistrée.',o['msg'])
o,e=essai('en'); v('erreur en',not o.get('erreur'),o.get('erreur')); v('anglais',o['a.fit']['m'].startswith('Session read: 3 shots.') and o['a.fit']['vit']=='800 802 801.5',o['a.fit']); v('textes traduits',not [m for m in o.get('manque',[]) if any(x in m for x in('ichier','éance ','irs ','érifie','moyenne'))],o.get('manque'))
if len(sys.argv)>1: essai('fr',sys.argv[1])
print(f'{n} controles, {ko} erreur(s)'); sys.exit(bool(ko))
