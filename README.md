# Balistique libre

Simulateur de balistique pour le rechargement, gratuit et bénévole. Site : https://balistique-libre.fr (démo sans inscription). Version 0.30.0 beta.

*A free interior ballistics simulator for reloaders. The site is available in French and English; the code and comments are in French.*

## Avertissement

**Cet outil ne remplace en aucun cas les règles de sécurité, ni une formation au rechargement.** Les pressions calculées peuvent être fausses de plusieurs dizaines de pour cent, et l'absence d'alerte ne veut pas dire qu'une charge est sûre. Une charge suggérée par l'outil est seulement indicative : seules les tables à jour du fabricant de ta poudre font foi. Tu restes responsable des munitions que tu fabriques et que tu tires.

## Ce que fait le site

- Vitesse et pression estimées pour 45 calibres de carabine, avec leur marge d'erreur
- Fiches d'armes et de cartouches, schéma coté, avertissement si la balle est trop près des rayures
- Carnet de tir : tes mesures au chronographe corrigent la vitesse calculée. Elles ne font jamais baisser la pression affichée
- Râtelier : une place par arme et par lunette ; l'arme prise est présélectionnée dans tous les onglets
- Cibles : une photo de cible C50, et l'outil repère les impacts, compte les points et suit les séries. La photo est lue sur l'appareil, jamais envoyée
- Import des charges de Gordon's Reloading Tool (.grtload) : calibre, balle, étui, longueur, poudre et charge, à relire avant d'enregistrer
- Développement de charge : balles et poudres classées selon l'arme, la distance et l'usage, charge indicative, paliers tirés de la table du fabricant
- Correcteur de lunette (mrad, MOA, clics), contre-visées dessinées sur un réticule générique, plans de mesure en PDF
- Armes de poing : fiches et carnet ; calcul à l'essai pour 9 x 19, 9 mm court, 10 mm Auto, 45 ACP, 38 Special et 44 Magnum, avec certaines poudres seulement
- Limites de pression européenne (C.I.P.) et américaine (SAAMI) sur le graphique

## Ce que contient ce dépôt

| Dossier | Contenu |
|---|---|
| `moteur/` | équations de balistique intérieure, réglage et vérifications |
| `app/` | site (FastAPI, SQLite) et pages (`static/`) |
| `outils/` | lecture des sources, tests, calcul réparti |
| `deploiement/` | image Docker et mise en ligne |

**Les données n'y sont pas, donc le site ne démarre pas tel quel.** Les cotes de la C.I.P., les catalogues de balles et d'étuis, les tables des fabricants et les réglages qui en sont tirés ne peuvent pas être redistribués ici sans accord. Il manque `app/modele.json`, `poing.json`, `modele_poing.json`, `balles.json` et `etuis.json` (`lunettes_vector.json` et `saami.json` sont facultatifs). Les scripts d'`outils/` et `app/construire_modele.py` montrent comment ils sont construits à partir des documents d'origine. Respecte les conditions de chaque source.

## Installation (avec les données)

```
python3 -m venv .venv
.venv/bin/pip install -r app/requirements.txt
./lancer.sh      # http://127.0.0.1:8321, sans compte, sur ce PC seulement
```

Tests : `outils/tester_comptes.py`, `outils/tester_ouvrier.py`, `outils/tester_langue.py`, `outils/tester_grt.py`.

## Sources et crédits

Voir https://balistique-libre.fr/sources.html. Le moteur ne contient ni code, ni réglage de Gordon's Reloading Tool (GRT).

## Licence

Code sous [GNU AGPL 3.0](LICENSE) : si tu proposes une version modifiée en ligne, tu dois aussi en partager le code. `app/lunettes.json` vient de [bal_calc](https://github.com/vetalguru/bal_calc), sous GNU GPL 3.0. Police Saira sous licence SIL Open Font (`app/static/police/OFL.txt`).
