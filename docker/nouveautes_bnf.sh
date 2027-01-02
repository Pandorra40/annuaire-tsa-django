#!/bin/sh
set -u
umask 077
# Boucle hebdomadaire : met à jour les nouveautés BnF.
# Un échec est journalisé ; le conteneur continue et réessaie après une heure.
while true; do
  if python manage.py actualiser_nouveautes_bnf; then
    sleep 604800
  else
    echo "Échec de actualiser_nouveautes_bnf. Le conteneur continue." >&2
    sleep 3600
  fi
done
