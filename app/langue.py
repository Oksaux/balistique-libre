"""Meme dictionnaire et memes regles que static/langue.js, pour le PDF et les mails."""
import json,re
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
langue=ContextVar('langue',default='fr')
def choisit(cookies): langue.set('en' if cookies.get('langue')=='en' else 'fr')
def _net(s): return ' '.join(re.sub('[’‘]',"'",s).split())
@lru_cache(1)
def _dico():
    X={}; P=[]
    for f,e in json.loads((Path(__file__).resolve().parent/'static/en.js').read_text().split('=',1)[1].strip().rstrip(';')):
        for k in {_net(f),re.sub(r'(\d),(\d)',r'\1.\2',_net(f))}:
            if not re.search(r'#|\{\}',k): X[k]=e; continue
            P.append((re.compile('^'+''.join(r'([+\-−]?\d[\d ., ]*|–)' if x=='#' else '(.+?)' if x=='{}' else re.escape(x) for x in re.split(r'(#|\{\})',k))+'$'),e,len(re.sub(r'#|\{\}','',k))))
    return X,sorted(P,key=lambda p:-p[2])
def _exact(k):
    X,_=_dico(); b,h=k[:1].lower()+k[1:],k[:1].upper()+k[1:]
    if k in X: return X[k]
    if b!=k and b in X: return X[b][:1].upper()+X[b][1:]
    if h!=k and h in X: return X[h][:1].lower()+X[h][1:]
def _pose(e,m):
    v=[x if re.fullmatch(r'[+\-−\d ., –]+',x) else trad(x)[0] for x in m]
    if re.search(r'\$\d',e): return re.sub(r'\$(\d)',lambda z:v[int(z[1])-1],e)
    i=iter(v); return re.sub(r'#|\{\}',lambda z:next(i),e)
def _entier(k):
    e=_exact(k)
    if e is not None: return e
    if ' · ' in k: l=[trad(x) for x in k.split(' · ')]; return ' · '.join(x[0] for x in l) if all(x[1] for x in l) else None
    for x,e,_ in _dico()[1]:
        m=x.match(k)
        if m: return _pose(e,m.groups())
    b=k[:1].lower()+k[1:]
    if b!=k and not re.search('[.!?…] ',k):
        for x,e,_ in _dico()[1]:
            m=x.match(b)
            if m: e=_pose(e,m.groups()); return e[:1].upper()+e[1:]
@lru_cache(4000)
def trad(s):
    '''(anglais, traduit entierement ou non).'''
    k=_net(s)
    if not re.search('[A-Za-zÀ-ÿ]{2}|[À-ÿ]',k): return s,True
    e=_entier(k)
    if e is not None: return e,True
    l=re.split(r'(?<=[.!?…]) (?=[A-ZÀ-Ý«⚠])',k); o=[]; i=0
    while len(l)>1 and i<len(l):
        for j in range(len(l),i,-1):
            e=_entier(' '.join(l[i:j]))
            if e is not None: break
        if e is None: break
        o.append(e); i=j
    if len(l)>1 and i==len(l): return ' '.join(o),True
    return (' · '.join(trad(x)[0] for x in k.split(' · ')) if ' · ' in k else s),False
def T(s): return trad(s)[0] if langue.get()=='en' else s
def dec(s): return s.replace(',','.') if langue.get()=='en' else s
