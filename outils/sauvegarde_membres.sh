#!/bin/bash
# Copie chiffree, sur ce PC, de la base des membres du site (restic). La cle est celle de sauvegarde.sh
# sauvegarde_membres.sh            copie, garde 14 jours, 4 semaines, 3 mois
# sauvegarde_membres.sh liste      montre les copies ;  sauvegarde_membres.sh restaurer DOSSIER    remet la derniere dans DOSSIER
set -eo pipefail; umask 077; cd "$(dirname "$0")/.."; export PATH="$HOME/.local/bin:$PATH"; D="$HOME/.config/balistique-sauvegarde"; . deploiement/serveur.env
export RESTIC_PASSWORD_FILE="$D/cle" RESTIC_REPOSITORY="$HOME/Sauvegardes/balistique-membres"; [ -s "$D/cle" ] || { echo "Cle absente : $D/cle"; exit 1; }
case "$1" in
 liste) restic -q snapshots;;
 restaurer) [ -n "$2" ] && [ ! -e "$2" ] || { echo 'Donne un dossier qui n existe pas encore'; exit 1; }; restic -q restore latest --target "$2"; echo "Remis dans $2";;
 '') [ -e "$RESTIC_REPOSITORY/config" ] || { mkdir -p "$RESTIC_REPOSITORY"; restic -q init; }
  # en memoire vive, jamais en clair sur le disque ; copie coherente meme si quelqu'un ecrit au meme moment
  T=$(mktemp -d -p "${XDG_RUNTIME_DIR:-/dev/shm}"); trap 'rm -rf "$T"' EXIT
  ssh -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=20 ${CLE_SSH:+-o IdentitiesOnly=yes -i "$CLE_SSH"} "$H" 'cd ~/balistique && docker compose exec -T balistique python -' > "$T/membres.db" <<'P'
import sqlite3,sys
a=sqlite3.connect('file:/donnees/utilisateur.db?mode=ro',uri=True); b=sqlite3.connect(':memory:'); a.backup(b); sys.stdout.buffer.write(b.serialize())
P
  python3 - "$T/membres.db" <<'P'
import sqlite3,sys
c=sqlite3.connect(f'file:{sys.argv[1]}?mode=ro',uri=True); assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
n=c.execute('select count(*) from users').fetchone()[0]; assert n>0,'aucun compte'; print(n,'comptes')
P
  restic -q unlock || true; restic -q backup --stdin --stdin-filename membres.db --tag membres < "$T/membres.db"
  restic -q forget --tag membres --group-by host,paths --keep-daily 14 --keep-weekly 4 --keep-monthly 3 --prune
  if [ "$(date +%u)" = 1 ]; then restic -q check --read-data; fi; echo "copie des membres faite";;
 *) sed -n 2,4p "$0"; exit 1;;
esac
