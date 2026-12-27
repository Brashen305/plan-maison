#!/usr/bin/env bash
# Mise à jour automatique d'une application Python tenue dans Git : à lancer chaque heure (minuterie systemd), en root.
# Récupère la dernière version du dépôt ; si elle change, installe les dépendances et lance les tests.
# Tests réussis  -> redémarre l'application.
# Tests ratés    -> revient à la version précédente, l'application continue de tourner sans interruption.
set -euo pipefail

BASE=${BASE:-/opt/maison}
COMPTE=${COMPTE:-maison}
SERVICE=${SERVICE:-maison.service}
PROJET=$BASE/projet
git_() { runuser -u "$COMPTE" -- git -C "$PROJET" "$@"; }

git_ fetch -q origin
AVANT=$(git_ rev-parse HEAD)
APRES=$(git_ rev-parse '@{u}')
if [[ $AVANT == "$APRES" ]]; then
  exit 0
fi

echo "Nouvelle version : ${AVANT:0:7} -> ${APRES:0:7}"
git_ merge -q --ff-only '@{u}'
if runuser -u "$COMPTE" -- "$BASE/venv/bin/pip" install -q -r "$PROJET/app/requirements.txt" \
   && runuser -u "$COMPTE" -- bash -c "cd $PROJET/app && $BASE/venv/bin/python -m pytest -q tests"; then
  systemctl restart "$SERVICE"
  echo "Mise à jour appliquée et application redémarrée (${APRES:0:7})."
else
  echo "Tests en échec : retour à ${AVANT:0:7}, l'application en cours n'est pas touchée." >&2
  git_ reset -q --hard "$AVANT"
  exit 1
fi
