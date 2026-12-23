#!/usr/bin/env bash
# Rejoue tout le banc, une base à la fois (deux heures environ sur une machine chargée).
# Avant : préparer donnees/ (banc-essai/vectoriel/preparer.py). Les volumes restent en place pour un second passage.
set -uo pipefail
cd "$(dirname "$0")/.."
V=banc-essai/vectoriel
MOTEURS="${MOTEURS:-chroma063 chroma159 qdrant pgvector}"
lancer() {
  local libre; libre=$(free -m | awk '/^Mem/{print $7}')
  [ "$libre" -lt 5000 ] && { echo "SAUTE (mémoire libre : $libre Mo) : $*"; return; }
  echo "### $(date +%H:%M:%S) $*"; timeout 1500 uv run python "$@" || echo "ECHEC $*"
}
pour() { [[ " ${ETAPES:-corpus reecritures coupure volume} " == *" $1 "* ]]; }
for m in $MOTEURS; do
  if pour corpus; then
    lancer $V/recherche.py "$m" reel
    lancer $V/hybride.py classer "$m"
    lancer $V/hybride.py agent "$m" reel
  fi
  if pour reecritures; then
    lancer $V/reecritures.py "$m" collection 5
    lancer $V/reecritures.py "$m" documents 5
  fi
  pour coupure && lancer $V/coupure.py "$m"
  if pour volume; then
    lancer $V/recherche.py "$m" x10 --sauvegarde
    lancer $V/hybride.py agent "$m" x10
    [ "$m" = pgvector ] && lancer $V/recherche.py pgvector-ef100 x10 --garder
  fi
  docker stop "banc-vec-$m" >/dev/null
done
