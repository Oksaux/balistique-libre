#!/bin/bash
# Simulateur local : http://127.0.0.1:8321 (jamais expose sur le reseau)
cd "$(dirname "$0")" || exit 1
export FABRICANTS_DB="$PWD/base/balistique.db"
export SANS_COMPTE=1   # pas de compte en local : accessible depuis ce PC seulement
exec .venv/bin/uvicorn --app-dir app serveur:app --host 127.0.0.1 --port 8321
