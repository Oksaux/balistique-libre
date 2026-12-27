"""Demo publique sans compte : liste fermee d'actions, aucun enregistrement, usage limite par adresse IP et au total.
Compteurs en memoire seulement (adresse oubliee le lendemain). DEMO=0 dans .env ferme la demo."""
import asyncio,ipaddress,os,time
from contextvars import ContextVar
ACTIVE=os.environ.get('DEMO','1')=='1'; COOKIE='__Host-demo'; PERSONNE=-1      # proprietaire fictif : ne possede jamais rien
CALIBRES=('223rem','65creedmoor','308win','300blk')      # peu de calibres : les cotes C.I.P. ne sont pas republiees en masse
ACTIONS={('GET','/api/options'),('GET','/api/armes'),('GET','/api/cartouches'),('GET','/api/lunettes'),('POST','/api/simuler'),('POST','/api/vol'),('POST','/api/correction')}
PAR_IP={'/api/simuler':int(os.environ.get('DEMO_SIMULATIONS','20')),'':int(os.environ.get('DEMO_AUTRES','200'))}      # par jour
TOTAL={'/api/simuler':int(os.environ.get('DEMO_TOTAL','500')),'':5000}; VISITEURS=3000
en_demo=ContextVar('en_demo',default=False); _jour=None; _ip={}; _tot={}; _places=None
def _groupe(a):
    '''Une IPv6 change sans cesse dans son /64 : on compte le reseau entier.'''
    try: x=ipaddress.ip_address(a)
    except ValueError: return '?'
    x=getattr(x,'ipv4_mapped',None) or x
    return str(x) if x.version==4 else str(ipaddress.ip_network((x,64),strict=False))
def _nouveau_jour():
    global _jour
    j=time.strftime('%Y-%m-%d')
    if j!=_jour: _jour=j; _ip.clear(); _tot.clear()
def reste(a): _nouveau_jour(); return max(0,PAR_IP['/api/simuler']-_ip.get(_groupe(a),{}).get('/api/simuler',0))
def compte(a,chemin):
    '''Prend une utilisation ; rend le message de refus, ou None.'''
    _nouveau_jour(); k=chemin if chemin in PAR_IP else ''; g=_groupe(a)
    if _tot.get(k,0)>=TOTAL[k] or g not in _ip and len(_ip)>=VISITEURS: return "La démo a atteint sa limite pour aujourd'hui. Reviens demain."
    u=_ip.setdefault(g,{})
    if u.get(k,0)>=PAR_IP[k]: return f"Tu as utilisé tes {PAR_IP[k]} {'simulations' if k else 'calculs'} de démo pour aujourd'hui. Reviens demain, ou crée un compte si tu as un code d'invitation."
    u[k]=u.get(k,0)+1; _tot[k]=_tot.get(k,0)+1
async def passe(req,suite,a):
    '''Traite une requete de demo : (message, code) si elle est refusee, sinon la reponse.'''
    global _places
    m,x=req.method,req.url.path
    if (m,x) not in ACTIONS: return ("La démo n'enregistre rien et n'a pas accès à cette partie : il faut un compte.",403)
    en_demo.set(True)
    if m=='GET': return await suite(req)
    r=compte(a,x)
    if r: return (r,429)
    if _places is None: _places=asyncio.Semaphore(2)      # les membres gardent la priorite
    try: await asyncio.wait_for(_places.acquire(),8)
    except asyncio.TimeoutError: return ('La démo est très demandée. Réessaie dans un instant.',429)
    try: rep=await suite(req)
    finally: _places.release()
    rep.headers['X-Demo-Reste']=str(reste(a)); return rep
def etat(): _nouveau_jour(); return dict(active=ACTIVE,visiteurs=len(_ip),simulations=_tot.get('/api/simuler',0),limite=TOTAL['/api/simuler'])
