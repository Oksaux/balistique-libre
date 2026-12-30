#!/bin/bash
# Assemble deploiement/paquet : uniquement moteur + modele + pages, aucune table de fabricant
set -e; cd "$(dirname "$0")/.."; P=deploiement/paquet; rm -rf "$P"; mkdir -p "$P"
cp deploiement/{Dockerfile,docker-compose.yml} app/{requirements.txt,calcul.py,repartition.py,plan_pdf.py,demo.py,retours.py,schema_pdf.py,vol.py,carnet.py,amorces.py,conseil.py,paliers.py,langue.py,comptes.py,demandes.py,stats.py,serveur.py,modele.json,couples.json,subsonique.json,poing.json,modele_poing.json,saami.json,balles.json,etuis.json,lunettes.json,lunettes_vector.json,lunettes_points.json,armes_types.json} moteur/moteur.py "$P/"; cp -r app/static "$P/"
