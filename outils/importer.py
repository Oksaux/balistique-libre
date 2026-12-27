#!/usr/bin/env python3
"""Construit base/balistique.db depuis les PDF officiels de sources/.
Chaque ligne garde sa source et sa page PDF. Les lignes incoherentes vont dans
la table rejets, jamais dans charges."""
import re, sqlite3, subprocess, csv, hashlib, collections
from pathlib import Path
R = Path(__file__).resolve().parent.parent; S = R/'sources'; GR = 0.06479891
def pdf(f, *a): return subprocess.run(['pdftotext','-layout',*map(str,a),str(S/f),'-'],capture_output=True,text=True,check=True).stdout.split('\f')
def num(s): return float(s.replace(',','.'))
CH = 'source page statut calibre balle_gr balle_fab balle_type etui amorce col_mm canon_mm poudre niveau charge_g vitesse_ms pression pression_unite remplissage_pct comprimee'.split()
lignes, rejets = [], []
def rejet(src,p,why,l): rejets.append((src,p,why,' '.join(l.split())[:250]))
def ajoute(l, **k): lignes.append((l, {c:k.get(c) for c in CH}))

def vihtavuori():
    f='vihtavuori/guide-2026-fr.pdf'
    row=re.compile(r'^(.*)(?<!\S)(N\d{3}|3N\d\d|24N41|20N29|N32C|Tin Star)\s+((?:[\d.,]+\s?[A-Z]?\s+){1,3}.*)$')
    cal=canon=amorce=etui=None; b=None
    for p,t in enumerate(pdf(f),1):
        for l in t.split('\n'):
            m=re.search(r'Test barrel:\s*(\d+) mm',l)
            if m: canon=int(m[1]); b=None; continue
            m=re.match(r'^\s*(\S.*?)?\s*Primers:\s*(.*)$',l)
            if m:
                amorce=m[2].strip()
                if m[1]: cal=m[1].strip()
                b=None; continue
            m=re.match(r'^\s*(\S.*?)\s+cont\.',l)
            if m:
                if m[1].strip()!=cal: b=None  # sinon la balle continue depuis la page precedente
                cal=m[1].strip(); continue
            m=re.search(r'Cases:\s*([^,]*)',l)
            if m: etui=m[1].strip(); continue
            m=row.match(l)
            if not m or not cal: continue
            v=re.findall(r'(\d+(?:[.,]\d+)?)\s?([A-Z]?)(?=\s|$)',m[3])
            avant=m[1].strip()
            if avant:
                if b and re.match(r'^[A-Za-z]',avant):  # suite du nom de balle
                    nom=f"{b['balle_type'] or ''} {avant}".strip()
                    for _,k in reversed(lignes):
                        if k['page']!=p or k['balle_type']!=b['balle_type'] or k['balle_gr']!=b['balle_gr'] or k['col_mm']!=b['col_mm']: break
                        k['balle_type']=nom
                    b=dict(b,balle_type=nom); avant=''
            if avant:
                avant,note=re.subn(r'^(\d+[.,]\d)\d\)',r'\1',avant)  # note = autre canon d'essai
                q=re.match(r'^(\d+[.,]\d+)\s+(\d+(?:[.,]\d+)?)\s+(.*?)(?:\s+(\d+[.,]\d+)\s+(\d+[.,]\d+))?$',avant)
                if not q: b=None; rejet(f,p,'balle illisible',l); continue
                g,gr=num(q[1]),num(q[2])
                if abs(g-gr*GR)>max(.12,.02*g): b=None; rejet(f,p,'masse balle g/gr incoherente',l); continue
                w=re.split(r'\s{2,}',q[3].strip(),maxsplit=1); col=num(q[4]) if q[4] else None
                if col and abs(col/25.4-num(q[5]))>.02: rejet(f,p,'COL mm/in incoherente',l); b=None; continue
                b=dict(balle_gr=gr,balle_fab=w[0],balle_type=w[1] if len(w)>1 else None,col_mm=col,canon_mm=None if note else canon)
            if not b: rejet(f,p,'balle inconnue',l); continue
            if len(v) not in (4,8): rejet(f,p,f'{len(v)} valeurs au lieu de 8',l); continue
            blocs=[v[i:i+4] for i in range(0,len(v),4)]; ok=[]
            for x in blocs:
                g,gr,ms,fps=(num(y[0]) for y in x)
                ok.append(abs(g-gr*GR)<=.0125 and abs(ms-fps*.3048)<=1.6)
            if not all(ok): rejet(f,p,'conversion g/gr ou m/s/fps incoherente',l); continue
            for n,x in zip(('depart','max') if len(blocs)==2 else ('unique',),blocs):
                ajoute(l,source=f,page=p,statut='fabricant',calibre=cal,etui=etui,amorce=amorce,poudre='Vihtavuori '+m[2],niveau=n,charge_g=num(x[0][0]),vitesse_ms=num(x[2][0]),comprimee=int('C' in x[0][1]+x[1][1]),**b)

def reloadswiss():
    f='reload-swiss/guide-2025-de-en.pdf'
    for p,t in enumerate(pdf(f),1):
        client = p>=59
        for l in t.split('\n'):
            m=re.match(r'^\s*(\S.*?)\s{2,}(RS\s?\d\d)\s+(.*)$',l)
            if not m: continue
            a=re.split(r'\s{2,}',m[1].strip()); reste=re.split(r'\s{2,}',m[3].strip())
            if len(a)<2 or not re.fullmatch(r'\d+([.,]\d+)?',a[1]): rejet(f,p,'balle illisible',l); continue
            bal=num(a[1]); n=[]
            for x in reste:
                if re.fullmatch(r"\d+([.,]\d+)?",x): n.append(num(x))
                elif x in('-','n.a.','–'): n.append(None)
                else: break
            suite=reste[len(n):]
            k=dict(source=f,page=p,calibre=a[0],balle_gr=bal,poudre='Reload Swiss '+m[2].replace(' ',''))
            if not client:
                if len(a)==6: k.update(balle_type=a[2],balle_fab=a[3],etui=a[4],amorce=a[5])
                if len(n)<11: rejet(f,p,f'{len(n)} valeurs au lieu de 11',l); continue
                bl=[('depart',n[0:5]),('max',n[5:10])]; E=n[10]
                c=re.match(r'(\d{2,3})\s*\(?',suite[0]) if suite else None
                k.update(statut='fabricant',canon_mm=int(c[1]) if c else None,pression_unite='bar')
                if len(suite)>1 and re.fullmatch(r'\d+[.,]\d+',suite[1]): k['col_mm']=num(suite[1])
                if len(suite)>2 and suite[2].strip()=='C': k['comprimee']=1
            else:
                if len(n) in(3,4): bl=[('unique',n[:3]+[None]*2)]; E=n[3] if len(n)==4 else None
                elif len(n)==5: bl=[('unique',n[:4]+[None])]; E=n[4]; k['pression_unite']='bar'
                elif len(n) in(6,7): bl=[('depart',n[:3]+[None]*2),('max',n[3:6]+[None]*2)]; E=n[6] if len(n)==7 else None
                else: rejet(f,p,f'{len(n)} valeurs (client)',l); continue
                c=re.match(r'(\d{2,3})\s*mm',suite[0]) if suite else None
                k.update(statut='client',canon_mm=int(c[1]) if c else None)
            if any(None in x[1][:3] or abs(x[1][0]-x[1][1]*GR)>.0125 for x in bl): rejet(f,p,'charge g/gr absente ou incoherente',l); continue
            e=bal*GR*bl[-1][1][2]**2/2000
            if E is not None and abs(e-E)>.03*E: rejet(f,p,f'energie {E:.0f} J, recalculee {e:.0f} J',l); continue
            for niv,x in bl: ajoute(l,niveau=niv,charge_g=x[0],vitesse_ms=x[2],pression=x[3],remplissage_pct=x[4],**k)

def hodgdon():
    f='hodgdon/digital-2026.pdf'
    G=r"(\d+(?:\.\d+)?)\s?(C?)\s+(\d{3,4})\s+([\d,]{4,7})\s+(PSI|CUP)"
    row=re.compile(rf'^\s*(\S.*?)\s+{G}(?:\s+{G})?\s*$')
    norm=lambda x: re.sub(r'[^a-z0-9]','',x.lower())
    som=set(); vus=set()
    for t in pdf(f,'-f',5,'-l',7):
        for m in re.finditer(r'(\S(?:[^.\n]|\.(?!\.)){2,60}?)\s*\.{3,}\s*\d+',t): som.add(norm(m[1]))
    bb=subprocess.run(['pdftotext','-bbox',str(S/f),'-'],capture_output=True,text=True,check=True).stdout.split('<page ')[1:]
    L,D=[],[]
    for p,t in enumerate(bb,1):
        if t.count('PSI')+t.count('CUP')<5: L.append(''); D.append(''); continue
        w=[(float(x),float(y)) for x,y in re.findall(r'<word xMin="([\d.]+)" yMin="[\d.]+" xMax="([\d.]+)"',t)]
        c={x:sum(i<x<j for i,j in w) for x in range(290,360)}; m0=min(c.values())
        z=[x for x in c if c[x]==m0]; x=z[len(z)//2]
        L.append(pdf(f,'-f',p,'-l',p,'-x',0,'-y',0,'-W',x,'-H',783)[0]); D.append(pdf(f,'-f',p,'-l',p,'-x',x,'-y',0,'-W',648-x,'-H',783)[0])
    cal=canon=None; b=None; prev=''
    for p,(g,d) in enumerate(zip(L,D),1):
        for t in(g,d):
            for l in t.split('\n'):
                if not l.strip(): continue
                m=re.match(r'^\s*Barrel:\s*([\d.]+)',l)
                if m:
                    cal=' '.join(prev.split())
                    cal=re.sub(r'\s+(mag|win)$',lambda m:' Magnum' if m[1].lower()=='mag' else ' Winchester',cal.replace('REM ','Remington '),flags=re.I)
                    cal={'6mmcreedmoor':'6 Creedmoor','300remingtonultramagnum':'300 Remington Ultra Mag'}.get(norm(cal),cal)
                    vus.add(norm(cal))
                    if norm(cal) not in som: rejet(f,p,'TITRE hors sommaire',cal); cal=None
                    canon=round(float(m[1])*25.4); b=None; continue
                m=re.match(r'^\s*Bullet:\s*([\d.]+)\s*GR\.?\s*(.*?)\s*(?:Dia:.*)?$',l,re.I)
                if m: b=dict(balle_gr=float(m[1]),balle_type=m[2]); prev=l; continue
                m=re.match(r'^\s*Case:\s*(.*?)\s+Primer:\s*(.*?)(?:\s+Col:\s*([\d.]+).*)?$',l,re.I)
                if m:
                    if b is not None: b.update(etui=m[1],amorce=m[2],col_mm=round(float(m[3])*25.4,2) if m[3] else None)
                    prev=l; continue
                m=row.match(l)
                if m and cal:
                    if not b: rejet(f,p,'balle inconnue',l); continue
                    x=[m.groups()[1:6]]+([m.groups()[6:11]] if m[7] else [])
                    for n,y in zip(('depart','max') if len(x)==2 else ('max',),x):
                        ajoute(l,source=f,page=p,statut='fabricant',calibre=cal,canon_mm=canon,poudre='Hodgdon/IMR/Win/Acc/Ramshot '+m[1].strip(),niveau=n,charge_g=round(float(y[0])*GR,3),vitesse_ms=round(int(y[2])*.3048,1),pression=int(y[3].replace(',','')),pression_unite=y[4],comprimee=int(y[1]=='C'),**b)
                elif re.search(r'\d (PSI|CUP)',l): rejet(f,p,'ligne non reconnue',l)
                prev=l
    print('Hodgdon, calibres du sommaire sans titre reconnu:',sorted(som-vus))

def controles():
    """Vitesse/pression plausibles et max >= depart, par ligne d'origine."""
    par=collections.OrderedDict()
    for l,k in lignes: par.setdefault((k['source'],k['page'],l,k['calibre'],k['balle_gr'],k['balle_type'],k['col_mm']),[]).append(k)
    out=[]
    for key,ks in par.items():
        w=None
        for k in ks:
            bar=(k['pression'] or 0)*(.0689476 if k['pression_unite']=='PSI' else 1 if k['pression_unite']=='bar' else 0)
            if not 90<=k['vitesse_ms']<=1500: w='vitesse hors plage'
            if bar and not 200<=bar<=4700: w='pression hors plage'
        d={k['niveau']:k for k in ks}
        if 'depart' in d and 'max' in d:
            if d['max']['charge_g']<d['depart']['charge_g']: w='max < depart'
            elif d['max']['vitesse_ms']<d['depart']['vitesse_ms']: w='vitesse max < depart'
        if w: rejet(key[0],key[1],w,key[2])
        else: out+=ks
    return out

def poudres():
    o=[]; f='vihtavuori/guide-2026-fr.pdf'
    for p,t in enumerate(pdf(f),1):
        if 'Contenu énergétique' not in t: continue
        noms=dens=None
        for l in t.split('\n'):
            n=re.findall(r'\b(N\d{3}|3N\d\d|24N41|20N29)\b',l)
            if 'Poudres' not in l and len(n)>3: noms=n
            if 'Densité' in l: dens=re.findall(r'\d{3,4}',l)
            if 'Contenu' in l:
                e=re.findall(r'\d{4}',l); assert len(noms)==len(dens)==len(e),(noms,dens,e)
                o+=[('Vihtavuori '+a,int(c),int(d),None,None,f,p) for a,d,c in zip(noms,dens,e)]
    for q in sorted((S/'reload-swiss').glob('RS*-en.pdf')):
        t=pdf(q.relative_to(S))[0].replace('’','')
        g=lambda r:(lambda m:num(m[1]) if m else None)(re.search(r+r'\s+approx\.\s+([\d.,]+)',t))
        o.append(('Reload Swiss '+q.name[:4],g('Explosion heat'),g('Bulk density'),g('Grain diameter'),g('Grain length'),str(q.relative_to(S)),1))
    return o

if __name__=='__main__':
    vihtavuori(); reloadswiss(); hodgdon(); bon=controles(); P=poudres()
    urls=dict(x.split('\t') for x in (S/'liste.tsv').read_text().splitlines())
    db=R/'base/balistique.db'; db.unlink(missing_ok=True); c=sqlite3.connect(db)
    c.execute('create table sources(fichier primary key,url,sha256)')
    for q in sorted(S.glob('*/*.pdf')):
        r=str(q.relative_to(S)); c.execute('insert into sources values(?,?,?)',(r,urls.get(r),hashlib.sha256(q.read_bytes()).hexdigest()))
    c.execute('create table poudres(nom primary key,energie_J_g,densite_g_l,grain_diam_mm,grain_long_mm,source,page)'); c.executemany('insert into poudres values(?,?,?,?,?,?,?)',P)
    c.execute(f"create table charges(id integer primary key,{','.join(CH)})"); c.executemany(f"insert into charges({','.join(CH)}) values({','.join('?'*len(CH))})",[[k[x] for x in CH] for k in bon])
    c.execute('create table rejets(source,page,raison,ligne)'); c.executemany('insert into rejets values(?,?,?,?)',rejets); c.commit()
    for t in('poudres','charges','rejets'):
        q=c.execute(f'select * from {t}')
        with open(R/f'base/{t}.csv','w',newline='') as h: w=csv.writer(h); w.writerow([d[0] for d in q.description]); w.writerows(q)
