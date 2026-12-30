#!/bin/bash
# Une version = un numero : tests, enregistrement Git, etiquette, GitHub, site. A lancer apres outils/version.py correctif|nouveaute "texte"
set -e; cd "$(dirname "$0")/.."; export PATH="$HOME/.local/bin:$PATH"; V=$(cat VERSION); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
python3 outils/version.py fichiers
if git rev-parse -q --verify "refs/tags/v$V" >/dev/null; then echo "La version $V existe deja : lance d'abord outils/version.py"; exit 1; fi
.venv/bin/python outils/tester_langue.py >"$T/l" 2>&1 & a=$!; .venv/bin/python -u outils/tester_comptes.py >"$T/c" 2>&1 & b=$!; .venv/bin/python -u outils/tester_ouvrier.py >"$T/o" 2>&1 & c=$!; .venv/bin/python -u outils/tester_paliers.py >"$T/p" 2>&1 & d=$!; python3 outils/tester_xero.py >"$T/x" 2>&1 & e=$!; .venv/bin/python outils/tester_grt.py >"$T/g" 2>&1 & g=$!; .venv/bin/python outils/tester_essai.py >"$T/s" 2>&1 & h=$!; .venv/bin/python outils/tester_cibles.py >"$T/i" 2>&1 & i=$!; .venv/bin/python outils/tester_ratelier.py >"$T/r" 2>&1 & r=$!
ko=0; for p in $a $b $c $d $e $g $h $i $r; do wait $p || ko=1; done; tail -qn1 "$T/l" "$T/c" "$T/o" "$T/p" "$T/x" "$T/g" "$T/s" "$T/i" "$T/r"; [ $ko = 0 ] || { echo 'Un test echoue : rien n est publie'; grep -hE 'ECHEC|^KO|Chrome' "$T"/* || true; grep -h -A12 Traceback "$T"/* | cut -c1-600 || true; exit 1; }
git add -A; { echo "Version $V"; echo; python3 outils/version.py notes; [ -z "$SIGNATURE" ] || printf '\n%s\n' "$SIGNATURE"; } | git commit -q -F -
git tag -a "v$V" -m "Version $V"; git push -q origin main "v$V"; python3 outils/version.py notes | gh release create "v$V" --verify-tag --prerelease --title "V$V beta" --notes-file -
deploiement/deployer.sh
[ ! -s discord-webhook.txt ] || python3 outils/discord.py annonce "**Balistique libre V$V beta est en ligne**
$(python3 outils/version.py notes)" || echo 'Annonce Discord non envoyee : le site est bien en ligne'
