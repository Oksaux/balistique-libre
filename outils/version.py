#!/usr/bin/env python3
"""Un seul numero de version pour le site et GitHub (fichier VERSION).
version.py                         verifie que les pages, le README, le CHANGELOG et Git disent la meme chose (exige avant toute mise en ligne)
version.py correctif|nouveaute "texte" ["texte"...]   passe a la version suivante : pages, README, CHANGELOG ; reste a relire puis lancer deploiement/publier.sh"""
import datetime,re,subprocess,sys; from pathlib import Path
R=Path(__file__).resolve().parent.parent; P=sorted((R/'app/static').glob('*.html')); V=(R/'VERSION').read_text().strip()
PAGE=re.compile(r'(<span class="ver">)V[^<]*(</span>)'); LIS=re.compile(r'Version [\d.]+ beta')
git=lambda *a:subprocess.run(['git','-C',str(R),*a],capture_output=True,text=True).stdout.strip()
def ecrit(v):
    for f in P: f.write_text(PAGE.sub(rf'\g<1>V{v} beta\2',f.read_text()))
    f=R/'README.md'; f.write_text(LIS.sub(f'Version {v} beta',f.read_text())); (R/'VERSION').write_text(v+'\n')
def notes(v):
    m=re.search(rf'(?ms)^## {re.escape(v)} \(.*?\)\n+(.*?)(?=^## |\Z)',(R/'CHANGELOG.md').read_text()); return m[1].strip() if m else ''
def ecarts(fichiers=True,depot=True):
    e=[]
    if fichiers:
        e+=[f'{f.name} : {m and m[0]}' for f in P for m in [PAGE.search(f.read_text())] if not m or f'V{V} beta' not in m[0]]
        if f'Version {V} beta' not in (R/'README.md').read_text(): e.append('README.md')
        if not notes(V): e.append('CHANGELOG.md : rien pour '+V)
    if depot:
        if git('status','--porcelain'): e.append('des changements ne sont pas enregistres dans Git')
        if not git('rev-parse','HEAD') or git('rev-parse','HEAD')!=git('rev-parse','-q','--verify',f'v{V}^{{commit}}'): e.append(f"l'etiquette v{V} ne correspond pas au code actuel : il faut une nouvelle version")
    return e
if __name__=='__main__':
    a=sys.argv[1:]
    if a[:1]==['notes']: print(notes(V)); sys.exit()
    if a[:1] in(['correctif'],['nouveaute']) and len(a)>1:
        x,y,z=map(int,V.split('.')); v=f'{x}.{y}.{z+1}' if a[0]=='correctif' else f'{x}.{y+1}.0'; f=R/'CHANGELOG.md'; s=f.read_text(); i=s.index('\n## ')+1
        f.write_text(s[:i]+f"## {v} ({datetime.date.today():%d/%m/%Y})\n\n"+''.join(f'- {t}\n' for t in a[1:])+'\n'+s[i:]); ecrit(v); print(V,'->',v); sys.exit()
    if a not in([],['fichiers']): sys.exit(__doc__)
    e=ecarts(depot=not a); print('version',V,': '+('coherente' if not e else 'INCOHERENTE\n  '+'\n  '.join(e))); sys.exit(bool(e))
