#!/bin/sh
set -eu
umask 077
# Boucle de sauvegarde : une copie WAL-safe par jour.
# Rétention : 14 jours, en gardant toujours au moins les 3 dernières copies.
while true; do
  python manage.py sauvegarder_sqlite --dossier /backups --jours 14 --minimum 3
  sleep 86400
done
