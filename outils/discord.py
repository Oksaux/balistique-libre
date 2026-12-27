"""Discord du projet, par l'API officielle et un robot. Relancable sans risque : ne cree que ce qui manque, n'efface rien.
python3 outils/discord.py installer          jeton du robot dans discord-jeton.txt
python3 outils/discord.py annonce "texte"    dans #annonces, par le webhook de discord-webhook.txt
Ces deux fichiers sont prives : jamais dans le depot."""
import json,os,sys,time,urllib.error,urllib.request as u
from pathlib import Path
R=Path(__file__).resolve().parent.parent; API=os.environ.get('DISCORD_API','https://discord.com/api/v10'); D=Path(os.environ.get('DISCORD_DOSSIER',R)); SITE='https://balistique-libre.fr'
VOIR,ECRIRE,GERER_MSG,HISTO,EPINGLER,FILS=1<<10,1<<11,1<<13,1<<16,1<<51,1<<35|1<<36
DROITS=VOIR|ECRIRE|GERER_MSG|HISTO|EPINGLER|FILS|1<<4|1<<5|1<<28|1<<29      # + salons, serveur, roles, webhooks ; pas « administrateur »
SALONS=[('bienvenue','Règles du serveur, à lire en premier',True),('annonces','Nouvelles versions du site',True),('aide','Comment utiliser le site',False),('bugs-et-idées','Problèmes rencontrés et suggestions',False),('calcul-et-précision','Écarts entre calcul et mesures, sans charges ni recettes',False),('chronos-et-matériel','Garmin Xero, radars, réglages',False),('développement','Code source et GitHub',False),('discussion','Tout le reste',False)]
ROLES=[('Administrateur',0xEB9A62,GERER_MSG),('Contributeur certifié',0x8FD3E8,0)]
REGLES=f'''**Bienvenue sur Balistique libre !**
Ce serveur parle du logiciel {SITE} : aide, bugs, idées et précision du calcul.

**1.** Aucune charge ni recette ici. Les données de tir se partagent sur le site.
**2.** Aucun achat, vente, don ou échange d'armes, de munitions, de poudre ou de composants.
**3.** Le site ne remplace ni la table du fabricant de poudre, ni une formation au rechargement.
**4.** Pas d'informations personnelles : adresse, lieu de stockage, numéros de série.
**5.** Reste courtois, on est tous bénévoles.'''
def lit(n):
    p=D/n
    if not p.exists() or not p.read_text().strip(): sys.exit(f'Il manque le fichier {p}')
    p.chmod(0o600); return p.read_text().strip()
def appel(m,url,b=None,jeton=None):
    for _ in range(6):
        r=u.Request(url,method=m,data=None if b is None else json.dumps(b).encode(),headers={'Content-Type':'application/json','User-Agent':'DiscordBot (https://discord.com, 1.0)',**({'Authorization':'Bot '+jeton} if jeton else {})})
        try:
            with u.urlopen(r,timeout=20) as x: t=x.read(); return json.loads(t) if t else None
        except urllib.error.HTTPError as e:
            t=e.read().decode(errors='replace')
            if e.code==429: time.sleep(min(30,float(json.loads(t).get('retry_after',2))+.2)); continue
            sys.exit(f"Discord refuse ({e.code}) : {m} {url.split('/api/')[-1].split('webhooks/')[0]} : {t[:300]}")
    sys.exit('Discord demande trop d\'attente : relance plus tard.')
def installer():
    j=lit('discord-jeton.txt'); q=lambda m,c,b=None:appel(m,API+c,b,j); moi=q('GET','/users/@me'); G=q('GET','/users/@me/guilds')
    if len(G)!=1: sys.exit(f"Le robot doit etre invite sur un seul serveur (trouve : {len(G)}). Lien : https://discord.com/oauth2/authorize?client_id={moi['id']}&scope=bot&permissions={DROITS}")
    g=G[0]['id']; s=q('GET',f'/guilds/{g}'); print('serveur :',s['name'])
    if s['verification_level']<2: q('PATCH',f'/guilds/{g}',dict(verification_level=2)); print('verification : moyenne')
    noms={r['name'].casefold() for r in q('GET',f'/guilds/{g}/roles')}
    for n,c,p in ROLES:
        if n.casefold() not in noms: q('POST',f'/guilds/{g}/roles',dict(name=n,color=c,hoist=True,mentionable=False,permissions=str(p))); print('role cree :',n)
    T=q('GET',f'/guilds/{g}/channels'); C={c['name']:c for c in T if c['type'] in(0,5)}; cat=next((c['id'] for c in T if c['type']==4 and 'textuel' in c['name'].casefold()),None)
    for n,sujet,lecture in SALONS:
        dr=[dict(id=g,type=0,deny=str(ECRIRE|FILS),allow='0'),dict(id=moi['id'],type=1,allow=str(VOIR|ECRIRE|HISTO),deny='0')] if lecture else []
        if n in C:
            c=C[n]
            if lecture and not any(o['id']==g and int(o['deny'])&ECRIRE for o in c.get('permission_overwrites',[])):
                for o in reversed(dr): q('PUT',f"/channels/{c['id']}/permissions/{o['id']}",o)
                print('lecture seule :',n)
            if cat and not c.get('parent_id'): q('PATCH',f"/channels/{c['id']}",dict(parent_id=cat)); print('range :',n)
            continue
        C[n]=q('POST',f'/guilds/{g}/channels',dict(name=n,type=0,topic=sujet,parent_id=cat,permission_overwrites=dr)); print('salon cree :',n)
    b=C['bienvenue']['id']
    if not any(m['pinned'] for m in q('GET',f'/channels/{b}/messages?limit=50')):      # un message deja epingle : ce sont les regles, on n'y touche pas
        m=q('POST',f'/channels/{b}/messages',dict(content=REGLES,allowed_mentions=dict(parse=[]))); q('PUT',f"/channels/{b}/messages/pins/{m['id']}"); print('regles ecrites et epinglees')
    f=D/'discord-webhook.txt'
    if not f.exists():
        w=q('POST',f"/channels/{C['annonces']['id']}/webhooks",dict(name='Balistique libre')); f.touch(0o600); f.write_text(f"{API}/webhooks/{w['id']}/{w['token']}\n"); print('webhook des annonces enregistre')
    print('termine')
def annonce(t): appel('POST',lit('discord-webhook.txt')+'?wait=true',dict(content=t[:1900],allowed_mentions=dict(parse=[]))); print('annonce envoyee')
if __name__=='__main__':
    a=sys.argv[1:]
    if a==['installer']: installer()
    elif len(a)==2 and a[0]=='annonce': annonce(a[1])
    elif a==['droits']: print(DROITS)
    else: sys.exit(__doc__)
