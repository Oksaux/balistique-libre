#!/usr/bin/env python3
"""Complete base/balistique.db (a lancer apres importer.py) : Norma, Sierra, Speer,
Alliant, Shooters World ; table balles (Berger, Speer, Norma, communaute) ; table cip."""
import re, sqlite3, subprocess, csv, html, hashlib, collections, urllib.parse
from pathlib import Path
import importer as I
R,S,GR,CH=I.R,I.S,I.GR,I.CH
lignes,rejets=I.lignes,I.rejets; ajoute,rejet,pdf=I.ajoute,I.rejet,I.pdf
balles=[]; cip=[]; vol=[]
fps=lambda x: round(float(x)*.3048,1); g=lambda x: round(float(x)*GR,3); mm=lambda x: round(float(x)*25.4,2)
def balle(**k): balles.append(k)

def norma():
    for q in sorted((S/'norma/html').glob('*.html')):
        f=str(q.relative_to(S)); t=q.read_text()
        x=re.sub(r'<(script|style).*?</\1>','',t,flags=re.S)
        L=[y for y in (re.sub(r'\s+',' ',html.unescape(z)).strip() for z in re.sub(r'<[^>]+>','\n',x).split('\n')) if y]
        m=re.search(r'<title>(.*?) Load Data',t); cal=html.unescape(m[1]) if m else q.stem
        T=' | '.join(L); c=re.search(r'Barrel length \| [^|]*?(\d{3}) mm',T); a=re.search(r'\| Primer \| ([^|]+) \|',T)
        for b in re.split(r'\| Bullet \| : \| ',T)[1:]:
            h=re.match(r'(.*?) \| Bullet weight \| ([\d.]+) g / ([\d.]+) gr(?: \| B\.C \| ([\d.]+) \((G\d)\))?(?: \| C\.O\.L \| ([\d.]+) mm)?',b)
            if not h: rejet(f,1,'balle illisible',b[:150]); continue
            gr=float(h[3])
            if abs(float(h[2])-gr*GR)>.12: rejet(f,1,'masse balle incoherente',b[:150]); continue
            nom=re.sub(r'\s*[\d.,]+ ?g ?/.*','',h[1]); col=float(h[6]) if h[6] else None
            if h[4]: balle(fab='Norma (liste)',nom=nom,masse_gr=gr,bc_g1=float(h[4]) if h[5]=='G1' else None,bc_g7=float(h[4]) if h[5]=='G7' else None,source=f)
            for p in re.finditer(r'\| (Norma [^|]+) \| ([\d.]+)(?: – ([\d.]+))? \| (\d+)(?: – (\d+))? \| (\d+)(?: – (\d+))?',b):
                n=[(p[2],p[4],p[6])]+([(p[3],p[5],p[7])] if p[3] and p[5] and p[7] else [])
                if any(abs(float(v)-float(w)*.3048)>1.6 for _,v,w in n): rejet(f,1,'m/s et fps incoherents',p[0]); continue
                for niv,(ch,v,_) in zip(('depart','max') if len(n)==2 else ('unique',),n):
                    ajoute(p[0]+nom+str(gr),source=f,page=1,statut='fabricant',calibre=cal,balle_gr=gr,balle_type=nom,amorce=a and a[1],col_mm=col,canon_mm=c and int(c[1]),poudre=p[1],niveau=niv,charge_g=g(ch),vitesse_ms=float(v))

def sierra():
    """Colonnes lues par position : une ligne de tableau = une poudre, une colonne = une vitesse."""
    for q in sorted((S/'sierra/fiches').glob('*.pdf')):
        f=str(q.relative_to(S)); diam=canon=amorce=etui=cal=None
        try: bb=subprocess.run(['pdftotext','-bbox',str(q),'-'],capture_output=True,text=True,check=True).stdout
        except subprocess.CalledProcessError: rejet(f,0,'PDF illisible',''); continue
        raw=subprocess.run(['pdftotext','-layout',str(q),'-'],capture_output=True,text=True).stdout
        cal=q.stem.split('_',2)[-1].replace('-',' ')
        m=re.search(r'Barrel Length:?\s*([\d.]+)',raw); canon=round(float(m[1])*25.4) if m else None
        m=re.search(r'Primer:\s*(\S.*?)(?:\s{2,}|\n)',raw); amorce=m and m[1]
        m=re.search(r'Case:\s*(\S.*?)(?:\s{2,}|\n)',raw); etui=m and m[1]
        for p,t in enumerate(bb.split('<page ')[1:],1):
            W=[(float(a),float(b),float(c),float(d),html.unescape(w)) for a,b,c,d,w in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',t)]
            R_=collections.defaultdict(list)
            for w in W:
                y=(w[1]+w[3])/2; k=next((k for k in R_ if abs(k-y)<4.5),y); R_[k].append(w)
            rows=[(y,sorted(r)) for y,r in sorted(R_.items())]
            bal=[]
            for y,r in rows:
                l=' '.join(w[4] for w in r); m=re.search(r'#\s?(\d{4,6}[A-Z]?)\s+(\.\d{3}).{0,3}\s+([\d.]+)\s?gr\.?\s+(.*?)\s*\*?\s+([\d.]{4,6})',l)
                if m: bal.append((y,m[1],m[2],float(m[3].rstrip('.')),m[4],m[5]))
            G_=[w for w in W if w[4].endswith('>')]
            tete=[((v[1]+v[3])/2,sorted(w for w in W if re.fullmatch(r'\d{3,4}',w[4]) and w[0]>v[0] and abs(w[1]+w[3]-v[1]-v[3])<12)) for v in sorted(G_,key=lambda v:v[1])]
            for i,(y0,C) in enumerate(tete):
                fin=tete[i+1][0] if i+1<len(tete) else 1e9; avant=tete[i-1][0] if i else 0
                B=[b for b in bal if avant<b[0]<y0]
                if len(C)<2 or not B: rejet(f,p,'tableau sans balle ou sans vitesses',str(len(C))); continue
                X=[((w[0]+w[2])/2,int(w[4])) for w in C]; pas=min(b[0]-a[0] for a,b in zip(X,X[1:]))
                E=[]; D=[]
                for y,r in rows:
                    if not y0+5<y<fin: continue
                    r=[w for w in r if not(w[0]<X[0][0]-pas*.35 and re.fullmatch(r'[a-z.]{1,2}|\*|Th|This|Do|not|data|for|indiv\w*|use|only\.?|edit|redis\w*',w[4]))]  # lettres du filigrane
                    l=' '.join(w[4] for w in r)
                    val=[(min(X,key=lambda c:abs(c[0]-(w[0]+w[2])/2)),w) for w in r if w[0]>X[0][0]-pas*.6 and re.fullmatch(r'\d+(\.\d)?',w[4])]
                    if l.startswith('Energy') or 'Energy Ft' in l and 'Special' not in l: E=[(c[1],float(w[4])) for c,w in val]; break
                    nom=' '.join(w[4] for w in r if w[2]<X[0][0]-pas*.35 and len(w[4])>0).strip().lstrip('*')
                    if val and re.search(r'[A-Za-z]',nom+'x'): D.append((nom,val,l))
                if not E: rejet(f,p,'energie absente',B[0][1]); continue
                est=[e*450437/v**2 for v,e in E]; est=sorted(est)[len(est)//2]
                bb_=min(B,key=lambda b:abs(b[3]-est))
                if abs(bb_[3]-est)>.02*est+.6: rejet(f,p,f'energie ne correspond pas aux balles ({est:.0f} gr)',str([b[3] for b in B])); continue
                typ=' ; '.join(f'#{b[1]} {b[3]:g}gr {b[4]}' for b in B)
                for b in B: balle(fab='Sierra',ref=b[1],nom=b[4],diam_mm=mm(b[2]),masse_gr=b[3],source=f)
                for nom,val,l in D:
                    vs=[c[1] for c,_ in val]; ch=[float(w[4]) for _,w in val]
                    if not nom or not re.match(r"[A-Z0-9]",nom) or len(nom)>28: rejet(f,p,'nom de poudre illisible',l); continue
                    if max(abs(c[0]-(w[0]+w[2])/2) for c,w in val)>pas*.42 or len(set(vs))<len(vs) or ch!=sorted(ch): rejet(f,p,'colonnes ambigues ou non croissantes',l); continue
                    for j,(v,c) in enumerate(zip(vs,ch)):
                        ajoute(l+typ,source=f,page=p,statut='fabricant de balles',calibre=cal,balle_gr=bb_[3],balle_fab='Sierra',balle_type=typ,etui=etui,amorce=amorce,col_mm=mm(bb_[5]),canon_mm=canon,poudre=nom,niveau='max' if j==len(vs)-1 else 'depart' if j==0 else 'inter',charge_g=g(c),vitesse_ms=fps(v))

def speer():
    PR=r'(?:CCI|Fed(?:eral|\.)?|Win(?:chester|\.)?|Rem(?:ington|\.)?|RWS|WLR|WSR|WSP|WLP)'
    row=re.compile(rf'^\s*(\S.*?)\s{{2,}}(\S.*?)\s{{2,}}({PR}\b.*?)\s+(\d+\.\d+)\s?([A-Z]*)\s+([\d,]+)\s+(\d+\.\d+)\s?([A-Z]*)\s+([\d,]+)\s*$')
    for q in sorted((S/'speer/fiches').glob('*.pdf')):
        f=str(q.relative_to(S))
        try: P=pdf(f)
        except subprocess.CalledProcessError: rejet(f,0,'PDF illisible',''); continue
        for p,t in enumerate(P,1):
            if 'Propellant' not in t: continue
            get=lambda k:(lambda m:re.split(r'\s{2,}',m[1].strip()) if m else [])(re.search(k+r'\s{2,}(.+)',t))
            m=re.search(r'^\s*(\.\d{3})"',t,re.M); d=mm(m[1]) if m else None
            m=re.search(r'Barrel Length:?\s+([\d.]+)',t); canon=round(float(m[1])*25.4) if m else None
            ti=[l.strip() for l in t.split('\n') if l.strip() and not re.fullmatch(r'\s*\d+\s*',l)]
            c=re.sub(r'\s+with\b.*','',ti[0]); W=[]
            if len(c)>45: rejet(f,p,'titre illisible',c); continue
            for m in re.finditer(r'^.*?\s(\d{4}[A-Z]*)\s{2,}(\d+(?:\.\d+)?)\s{2,}(\d?\.\d+)"?\s+(\d?\.\d+)\s+(\d?\.\d+)\s*$',t,re.M): W.append((m[1],float(m[2]),m[3],float(m[4])))
            if not W:
                w,bc,col,ref=get(r'Weight \(grains\)'),get('Ballistic Coefficient'),get('COAL Tested'),get(r'Speer Part No\.?')
                if w and len(w)==len(ref):
                    W=[(ref[i],float(x),col[i].strip('"') if len(col)==len(w) else None,float(bc[i]) if len(bc)==len(w) and re.fullmatch(r'\d?\.\d+',bc[i]) else None) for i,x in enumerate(w) if re.fullmatch(r'[\d.]+',x)]
            if not W: rejet(f,p,'balle illisible',c); continue
            for x in W: balle(fab='Speer',ref=x[0],masse_gr=x[1],diam_mm=d,bc_g1=x[3],source=f)
            if len({x[1] for x in W})>1: rejet(f,p,'plusieurs masses sur la fiche',c); continue
            cc={x[2] for x in W}; z=next(iter(cc)); cm=mm(z) if len(cc)==1 and z and re.fullmatch(r'\d?\.\d+',z) else None
            for l in t.split('\n'):
                m=row.match(l)
                if not m:
                    if re.search(r'\d\.\d\s?C?\s+[\d,]{3,5}\s*$',l) and 'COAL' not in l: rejet(f,p,'ligne non reconnue',l)
                    continue
                k=dict(source=f,page=p,statut='fabricant de balles',calibre=c,balle_gr=W[0][1],balle_fab='Speer',balle_type='Speer '+'/'.join(x[0] for x in W),etui=m[2],amorce=m[3],col_mm=cm,canon_mm=canon,poudre=m[1])
                for niv,a,s_,v in(('depart',m[4],m[5],m[6]),('max',m[7],m[8],m[9])): ajoute(l+c,niveau=niv,charge_g=g(a),vitesse_ms=fps(v.replace(',','')),comprimee=int('C' in s_),**k)

def alliant():
    f='alliant/guide-2023.pdf'; cal=None
    row=re.compile(r'^\s*([\d.]+)-gr\.?\s+(\S.*?)\s{2,}(\S.*?)\s{2,}(\S.*?)\s{2,}(\S.*?)\s{2,}(\d?\.\d+)\s+([\d.]+)\s?([A-Z]*)\s+([\d,]{3,5})\s*$')
    for p,t in enumerate(pdf(f),1):
        if 'Velocity' not in t: cal=None; continue
        for l in t.split('\n'):
            m=row.match(l)
            if m:
                if not cal: rejet(f,p,'calibre inconnu',l); continue
                ajoute(l,source=f,page=p,statut='fabricant',calibre=cal,balle_gr=float(m[1]),balle_type=m[2],poudre='Alliant '+m[3],amorce=m[4],etui=m[5],col_mm=mm(m[6]),niveau='max',charge_g=g(m[7]),comprimee=int('C' in m[8]),vitesse_ms=fps(m[9].replace(',','')))
            elif re.match(r'^\s*[\d.]+-gr',l): rejet(f,p,'ligne non reconnue',l)
            elif re.match(r'^\s{20,}\S',l) and not re.search(r'Powder|OAL|inches|grains|LOAD DATA|Compressed|fps|DNR',l) and re.search(r'\d|Auto|Colt|Mag',l) and len(l.strip())<60:
                cal=re.sub(r'\s*\(?continued\)?','',l.strip())

def shooters():
    f='shooters-world/manuel.pdf'; pou=None
    N=r'([\d,.]+|N/A)'
    row=re.compile(rf'^\s*(\S.*?)\s{{1,}}(Jagemann|Lapua|Hornady|Starline|Norma|Winchester|Federal|Remington|Lake City|LC|Nosler|Peterson|ADG)\s+([\d.]+)\s*(?:gr|grain)?\s+(.*?)\s+(\d?\.\d+)\s+{N}\s+{N}\s+{N}\s+{N}\s+([\d,]{{5,7}})\s*$')
    for p,t in enumerate(pdf(f),1):
        L=t.split('\n')
        for i,l in enumerate(L):
            m=re.match(r'^\s*(\S.*?)\s+(?:([DS]\d{3}[-.]?\d*)\s+)?RELOAD DATA',l)
            if m: pou='Shooters World '+m[1].title()+(f' ({m[2]})' if m[2] else ''); continue
            m=row.match(l)
            if not m:
                if re.search(r'\d,\d{3}\s+\d\d,\d{3}\s*$',l): rejet(f,p,'ligne non reconnue',l)
                continue
            if not pou: rejet(f,p,'poudre inconnue',l); continue
            suite=L[i+1].strip() if i+1<len(L) else ''; c=m[1]
            if re.fullmatch(r'(Magnum|Auto|Auto \+P|Creedmoor|Winchester|Remington|Special|Colt|Mag)',suite): c+=' '+suite
            if re.match(r'^(\*|MAG|Magnum|carbine|Winchester|Remington|Creedmoor|Springfield|Win Mag|Cartridge|Auto|Special)',c): rejet(f,p,'calibre coupe sur deux lignes',l); continue
            k=dict(source=f,page=p,statut='fabricant',calibre=c,etui=m[2],balle_gr=float(m[3]),balle_type=m[4],col_mm=mm(m[5]),poudre=pou)
            n=[None if x=='N/A' else float(x.replace(',','')) for x in m.groups()[5:10]]
            if n[0] and n[1]: ajoute(l,niveau='depart',charge_g=g(n[0]),vitesse_ms=fps(n[1]),**k)
            if n[2] and n[3]: ajoute(l,niveau='max',charge_g=g(n[2]),vitesse_ms=fps(n[3]),pression=n[4],pression_unite='PSI',**k)

def berger():
    f='berger/catalogue-2024.pdf'
    r=re.compile(r'^\s*(\d{5})\s+(.*?([\d.]+) gr .*?)\s{2,}.*?\s(0\.\d{3})\s+(\d\.\d{3})\s+(FB|[\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(N/A|[\d.]+)')
    for t in pdf(f):
        for l in t.split('\n'):
            m=r.match(l)
            if m:
                sd=float(m[3])/7000/float(m[4])**2
                if abs(sd-float(m[10]))>.004: rejet(f,0,f'densite sectionnelle recalculee {sd:.3f}',l); continue
                balle(fab='Berger',ref=m[1],nom=m[2],masse_gr=float(m[3]),diam_mm=mm(m[4]),long_mm=mm(m[5]),culot_mm=0 if m[6]=='FB' else mm(m[6]),portee_mm=mm(m[9]),bc_g1=float(m[11]),bc_g7=None if m[12]=='N/A' else float(m[12]),source=f)
            elif re.match(r'^\s*\d{5}\s+\S.*\d\.\d{3}\s+\d\.\d{3}',l): rejet(f,0,'balle Berger non reconnue',l)

def communaute():
    d=S/'grt-communaute'
    lire=lambda q:{k:urllib.parse.unquote(v) for k,v in re.findall(r's?var name="([^"]*)" value="([^"]*)"',q.read_text(errors='replace'))}
    fl=lambda x:(float(x) or None) if x and re.fullmatch(r'-?[\d.]+',x) else None
    for q in sorted(d.glob('projectiles/**/*')):
        if q.is_file():
            v=lire(q)
            if v.get('gmass'): balle(fab='[communaute] '+v.get('mname',''),nom=v.get('pname'),masse_gr=fl(v['gmass']),diam_mm=fl(v.get('gdia')),long_mm=fl(v.get('glen')),bc_g1=fl(v.get('g1bc')),bc_g7=fl(v.get('g7bc')),source=str(q.relative_to(S)))
    for q in sorted(d.glob('calibers/**/*')):
        if q.is_file():
            v=lire(q); vol.append((v.get('cipname'),fl(v.get('casevol') or v.get('V') or v.get('volume')),str(q.relative_to(S)),','.join(v)[:400]))

def table_cip():
    f='reload-swiss/guide-2025-de-en.pdf'; r=re.compile(r'(\d[\w.,×x&\- ]*?[A-Za-z.×0-9][^\d]*?|\S.*?)\s{2,}(\d+,\d\d)\s+(\d+,\d\d)\s+(\d+,\d\d)\s+(0,\d{3})\s+(\d{4})\s+(\d+)\s+(\d+,\d)')
    for p in(57,58):
        for l in pdf(f)[p-1].split('\n'):
            for m in r.finditer(l):
                n=lambda x:float(x.replace(',','.'))
                if abs(n(m[4])/25.4-n(m[5]))<.002: cip.append((m[1].strip(),n(m[2]),n(m[3]),n(m[4]),int(m[6]),int(m[7]),f,p))
                else: rejet(f,p,'CIP mm/pouce incoherent',m[0])

if __name__=='__main__':
    for fn in(norma,sierra,speer,alliant,shooters): 
        n=len(lignes),len(rejets); fn(); print(fn.__name__,len(lignes)-n[0],'charges',len(rejets)-n[1],'rejets')
    bon=I.controles(); berger(); communaute(); table_cip()
    c=sqlite3.connect(R/'base/balistique.db')
    c.execute("delete from charges where source like 'norma%' or source like 'sierra%' or source like 'speer%' or source like 'alliant%' or source like 'shooters%'")
    c.execute("delete from rejets where source like 'norma%' or source like 'sierra%' or source like 'speer%' or source like 'alliant%' or source like 'shooters%' or source like 'berger%'")
    c.executemany(f"insert into charges({','.join(CH)}) values({','.join('?'*len(CH))})",[[k[x] for x in CH] for k in bon])
    c.executemany('insert into rejets values(?,?,?,?)',rejets)
    # doublons exacts (Speer publie deux generations de fiches) : on garde la premiere
    cles='calibre,balle_gr,balle_type,etui,amorce,col_mm,canon_mm,poudre,niveau,charge_g,vitesse_ms'
    n=c.execute(f"delete from charges where source like 'speer%' and id not in (select min(id) from charges where source like 'speer%' group by {cles})").rowcount
    print('doublons Speer retires',n)
    B='fab ref nom masse_gr diam_mm long_mm culot_mm portee_mm bc_g1 bc_g7 source'.split()
    c.execute('drop table if exists balles'); c.execute(f"create table balles({','.join(B)})")
    c.executemany(f"insert into balles values({','.join('?'*len(B))})",sorted({tuple(b.get(x) for x in B) for b in balles},key=str))
    c.execute('drop table if exists cip'); c.execute('create table cip(calibre,L6_mm,L3_mm,G1_mm,pmax_bar,pas_mm,source,page)'); c.executemany('insert into cip values(?,?,?,?,?,?,?,?)',cip)
    for q in sorted(S.rglob('*')):
        if q.suffix in('.pdf','.html'): c.execute('insert or ignore into sources values(?,?,?)',(str(q.relative_to(S)),None,hashlib.sha256(q.read_bytes()).hexdigest()))
    c.commit()
    for t in('balles','cip','charges','rejets'):
        z=c.execute(f'select * from {t}')
        with open(R/f'base/{t}.csv','w',newline='') as h: w=csv.writer(h); w.writerow([d[0] for d in z.description]); w.writerows(z)
    print('balles',c.execute('select fab like "[comm%",count(*),count(long_mm),count(portee_mm),count(bc_g1) from balles group by 1').fetchall(),'cip',len(cip))
    print('communaute',vol[:2])
