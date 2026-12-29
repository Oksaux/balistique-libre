#!/usr/bin/env python3
"""Calibres d'arme de poing courants : fiches C.I.P. (tableau IV) -> app/poing.json. Aucun calcul de pression pour ces calibres.
d : diametre courant des balles ; gmin, gmax : masses courantes."""
import re,html,json,subprocess,time,urllib.request as u; from pathlib import Path
R=Path(__file__).resolve().parent.parent; D=R/'sources/cip'; B='https://bobp.cip-bobp.org'; L=D/'liste_poing.json'
get=lambda x:u.urlopen(u.Request(B+x,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
if not L.exists():
    o={}
    for p in range(1,20):
        t=get(f'/en/tdcc_public?page={p}&cartridge_type_id=4').decode(); n=0
        for r in re.findall(r'<tr.*?</tr>',t,re.S):
            h=re.findall(r'href="(/uploads/tdcc/tab-[^"]+\.pdf)"',r); c=[re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',z))).strip() for z in re.findall(r'<td.*?</td>',r,re.S)]
            if h and c and tuple(h) not in o: o[tuple(h)]=c; n+=1
        if not n: break
        time.sleep(.3)
    L.write_text(json.dumps([dict(cellules=c,pdf=list(h)) for h,c in o.items()],ensure_ascii=False,indent=0))
Z=json.loads(L.read_text())

# cle : (nom C.I.P., nom affiche, diametre des balles, masse mini, masse maxi)
CAL={'635br':('6,35 Browning','6.35 Browning (25 Auto)',6.38,35,50),'765br':('7,65 mm Browning','7.65 Browning (32 Auto)',7.85,60,77),'765para':('7,65 Parabellum','7.65 Parabellum (30 Luger)',7.85,85,100),
'762x25':('7,62 x 25 Tokarev','7.62 x 25 Tokarev',7.85,80,110),'32swlong':('32 S&W Long','32 S&W Long',7.95,77,115),'9br':('9 mm Browning court','9 mm court (380 Auto)',9.02,80,102),'9mak':('9 mm Makarov','9 mm Makarov',9.25,90,115),
'9luger':('9 mm Luger','9 x 19 (9 mm Luger)',9.02,80,165),'9x21':('9 x 21','9 x 21',9.02,88,165),'38super':('38 Super Auto','38 Super Auto',9.04,88,150),'357sig':('357 SIG','357 SIG',9.02,88,150),
'38special':('38 Special','38 Special',9.07,90,200),'357mag':('357 Magnum','357 Magnum',9.07,110,200),'40sw':('40 S&W','40 S&W',10.16,135,200),'10auto':('10 mm Auto','10 mm Auto',10.16,135,220),
'44special':('44 S&W Special','44 S&W Special',10.92,165,250),'44mag':('44 Rem. Mag.','44 Rem. Mag.',10.92,180,320),'45auto':('45 Auto','45 ACP (45 Auto)',11.46,155,260),'45colt':('45 Colt','45 Colt',11.48,160,300),'50ae':('50 AE','50 AE',12.7,300,350)}
POUDRES='''Vihtavuori N310|Vihtavuori N320|Vihtavuori N330|Vihtavuori N340|Vihtavuori N350|Vihtavuori 3N37|Vihtavuori 3N38|Vihtavuori N105|Vihtavuori N110|Reload Swiss RS12|Reload Swiss RS14|Reload Swiss RS20|Reload Swiss RS24
Vectan Ba10|Vectan Ba9 1/2|Vectan AS|Vectan A1|Vectan Ba9|Vectan SP8|Vectan Ba7 1/2|Vectan A0|Vectan SP2|Vectan Ba6 1/2|Vectan SP3
Accurate No. 2|Accurate No. 5|Accurate No. 7|Accurate No. 9|Accurate Nitro 100 NF|Accurate Solo 1000|Alliant 2400|Alliant American Select|Alliant BE-86|Alliant Blue Dot|Alliant Bullseye|Alliant Green Dot|Alliant Herco|Alliant Power Pistol|Alliant Red Dot|Alliant Sport Pistol|Alliant Unique
Hodgdon CFE Pistol|Hodgdon Clays|Hodgdon H110|Hodgdon HP-38|Hodgdon HS-6|Hodgdon International|Hodgdon Lil’Gun|Hodgdon Longshot|Hodgdon Titegroup|Hodgdon Universal|IMR 700-X|IMR 800-X|Lovex D032|Lovex D036|Ramshot Competition|Ramshot Enforcer|Ramshot Silhouette|Ramshot True Blue|Ramshot Zip|Winchester 231|Winchester 244|Winchester 296|Winchester 572|Winchester AutoComp|Winchester WSF|Winchester WST
Autre poudre (à préciser en note)'''.replace('\n','|').split('|')
N=dict(L1='L1',L2='L2',L3='L3',L6='L6',R='R',R1='R1',E='E',E1='E1',e='e min',f='f',P1='P1',P2='P2',H1='H1',H2='H2',G1='G1')
if __name__=='__main__':
    O={}; T={z['cellules'][0]:z for z in Z}
    for k,(cip,nom,d,g0,g1) in CAL.items():
        z=T[cip]; h=next((x for x in z['pdf'] if re.search(r'-en|eng',x)),z['pdf'][0]); p=D/f'{k}.pdf'
        if not p.exists(): b=get(h); assert b[:4]==b'%PDF',h; p.write_bytes(b); time.sleep(.3)
        t=subprocess.run(['pdftotext','-layout',str(p),'-'],capture_output=True,text=True).stdout; (D/f'{k}.txt').write_text(t); o={}
        for n,m in N.items():
            x=re.search(r'(?<![A-Za-z0-9+])'+m+r'(?: ?\d\))* ?\*? *= *(\d+[.,]\d+)?',t); o[n]=float(x[1].replace(',','.')) if x and x[1] else None
        def un(m):
            r=re.findall(r'(?<![A-Za-z0-9+])'+m+r'(?: ?\d\))*\*? *= *(\d+(?:[.,]\d+)?)(?!\d*[°\'])',t); return [float(x.replace(',','.')) for x in r]
        F,ZZ,NN,u_=(un(m) for m in('F','Z','N','u')); P=float(z['cellules'][7]); pb=[]
        if not all(o[n] for n in('L3','L6','R1','P1','H2','G1','R')): pb.append('manque')
        elif not(o['P1']>=o['H2']>=o['G1']-.1 and o['L3']<o['L6']): pb.append('ordre')
        if bool(o['L1'])!=bool(o['L2']) or o['L1'] and not(o['L1']<o['L2']<o['L3'] and o['P2'] and o['H1']): pb.append('epaulement')
        if not(F and ZZ and NN and u_): pb.append('canon')
        if o['G1'] and not -.12<=d-o['G1']<=.03: pb.append('diametre')
        O[k]=dict(nom=nom,poing=True,d=d,L3=o['L3'],col=None,gmin=g0,gmax=g1,pmax=P,etui_gr=None,etui_src=None,cotes=o,cip=dict(nom=cip,fiche=B+h,revision=z['cellules'][2] or z['cellules'][1],col_max=o['L6'],ame=F[-1] if F else None,rayures_mm=ZZ[-1] if ZZ else None,nb=int(NN[0]) if NN else None,pas=u_[0] if u_ else None))
        print(k,pb or 'ok',o,'| ame',F,ZZ,NN,u_,P)
    (R/'app/poing.json').write_text(json.dumps(dict(calibres=O,poudres=POUDRES),ensure_ascii=False,indent=1))
