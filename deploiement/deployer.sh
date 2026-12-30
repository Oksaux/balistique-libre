#!/bin/bash
# Sauvegarde la base du serveur, envoie le paquet, reconstruit le conteneur, verifie que rien n'est perdu
set -e; cd "$(dirname "$0")/.."; export PATH="$HOME/.local/bin:$PATH"; python3 outils/version.py; deploiement/preparer.sh; . deploiement/serveur.env      # H=utilisateur@serveur ; U=https://adresse-du-site (voir serveur.env.exemple)
ssh -o BatchMode=yes $H 'mkdir -p ~/balistique/static; rm -rf ~/balistique/.nouveau'; scp -qr deploiement/paquet $H:balistique/.nouveau
ssh -o BatchMode=yes $H 'bash -s' <<'F'
set -e; cd ~/balistique; mkdir -p -m 700 sauvegardes
emp(){ docker compose exec -T balistique python -c "
import sqlite3,hashlib;c=sqlite3.connect('file:/donnees/utilisateur.db?mode=ro',uri=True)
for t in('armes','cartouches','etuis','tirs','simulations','plans','retours','balles','lunettes','cibles','configs'):
    r=c.execute(f'select * from {t} order by id').fetchall() if c.execute('select 1 from sqlite_master where name=?',(t,)).fetchone() else [];print(t,len(r),hashlib.sha256(repr(r).encode()).hexdigest()[:12])" </dev/null; }
A=$(emp); f=sauvegardes/utilisateur-$(date +%Y%m%d%H%M%S).db; docker compose cp balistique:/donnees/utilisateur.db $f </dev/null >/dev/null 2>&1; test -s $f; chmod 600 $f; echo "sauvegarde faite"
# essai de demarrage dans une image a part : si elle ne marche pas, le site en place n'est pas touche
docker build -q -t balistique-essai .nouveau >/dev/null; docker run --rm --network none -e ARMES_DB=/tmp/essai.db balistique-essai python -c "import serveur" </dev/null || { echo "ARRET : la nouvelle version ne demarre pas, le site n est pas modifie"; docker rmi -f balistique-essai >/dev/null; exit 1; }
docker rmi -f balistique-essai >/dev/null; echo "demarrage essaye"
cp -r .nouveau/. .; rm -r .nouveau; docker compose up -d --build </dev/null 2>&1 | tail -1
for i in $(seq 40); do docker compose exec -T balistique python -c "import urllib.request as u;u.urlopen('http://127.0.0.1:8000/')" </dev/null 2>/dev/null && break; sleep .7; done
B=$(emp); echo "$B"; [ "$A" = "$B" ] && echo "bibliotheques conservees" || { echo "ATTENTION : donnees differentes"; exit 1; }
echo "deploiement termine"
F
curl -s -o /dev/null -w 'sans compte : %{http_code} (401 attendu)\n' "$U/api/armes"
L=$(curl -s "$U/accueil.html" | grep -o 'class="ver">[^<]*' | cut -d'>' -f2); [ "$L" = "V$(cat VERSION) beta" ] && echo "version en ligne : $L" || { echo "ATTENTION : le site affiche « $L »"; exit 1; }
systemctl --user is-enabled -q balistique-ouvrier 2>/dev/null && systemctl --user restart balistique-ouvrier && echo "ouvrier de ce PC relance" || true      # seulement si le PC participe aux calculs
