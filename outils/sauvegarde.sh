#!/bin/bash
# Sauvegarde chiffree du projet sur le serveur, avec restic. Le serveur ne peut rien lire sans la cle, gardee dans ~/.config/balistique-sauvegarde/cle
# sauvegarde.sh            sauvegarde, garde 7 jours, 4 semaines, 12 mois, verifie le lundi
# sauvegarde.sh liste      montre les sauvegardes ;  sauvegarde.sh restaurer DOSSIER    remet la derniere dans DOSSIER ;  sauvegarde.sh restic ...    toute autre commande restic
set -eo pipefail; cd "$(dirname "$0")/.."; export PATH="$HOME/.local/bin:$PATH"; D="$HOME/.config/balistique-sauvegarde"; . deploiement/serveur.env
export RESTIC_PASSWORD_FILE="$D/cle" RESTIC_REPOSITORY="sftp:$H:sauvegarde-projet"; [ -s "$D/cle" ] || { echo "Cle absente : $D/cle"; exit 1; }
r(){ restic -q -o sftp.command="ssh -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=20 $([ -n "$CLE_SSH" ] && echo "-o IdentitiesOnly=yes -i $CLE_SSH") $H -s sftp" "$@"; }
case "$1" in
 liste) r snapshots;;
 restaurer) [ -n "$2" ] && [ ! -e "$2" ] || { echo 'Donne un dossier qui n existe pas encore'; exit 1; }; r restore latest --target "$2"; echo "Remis dans $2";;
 restic) shift; r "$@";;
 '') r unlock || true; r backup --exclude .venv --exclude __pycache__ --exclude deploiement/paquet --tag auto .
  r forget --tag auto --group-by host,paths --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune
  if [ "$(date +%u)" = 1 ]; then r check --read-data-subset=5%; fi; date '+%d/%m/%Y %H:%M' > "$D/derniere"; echo "sauvegarde faite";;
 *) sed -n 2,4p "$0"; exit 1;;
esac
