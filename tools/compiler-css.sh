#!/bin/sh
# Compile le CSS du site avec le binaire Tailwind standalone (sans npm).
set -eu
racine=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
binaire="$racine/tools/tailwindcss"
if [ ! -x "$binaire" ]; then
  echo "Binaire introuvable : $binaire" >&2
  echo "Télécharger tailwindcss-linux-x64 depuis la release Tailwind v4.3.5." >&2
  exit 1
fi
"$binaire" -i "$racine/annuaire/static/css/input.css" -o "$racine/annuaire/static/css/site.css"
