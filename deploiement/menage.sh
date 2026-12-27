#!/bin/bash
# Supprime les copies de la base des membres de plus de 30 jours, d'apres la date inscrite dans leur nom. Lance chaque jour par cron sur le serveur
# menage.sh [DOSSIER]
set -e; cd "${1:-$HOME/balistique/sauvegardes}"; L=$(date -d '30 days ago' +%Y%m%d%H%M%S); [[ $L =~ ^[0-9]{14}$ ]]; n=0
for f in utilisateur-*.db; do [[ $f =~ ^utilisateur-([0-9]{14})\.db$ && -f $f && ! -L $f ]] || continue
 if [ "${BASH_REMATCH[1]}" -lt "$L" ]; then rm -- "$f"; n=$((n+1)); fi; done
echo "$(date '+%F %T') $n copie(s) supprimee(s)"
