#!/bin/sh
set -u
umask 077
# Boucle hebdomadaire : met à jour les nouveautés BnF.
# Un échec est journalisé ; le conteneur continue.
while true; do
  if python manage.py actualiser_nouveautes_bnf; then
    :
  else
    echo "Échec de actualiser_nouveautes_bnf. Le conteneur continue." >&2
  fi
  sleep 604800
done
