#!/bin/sh
set -eu
umask 077

mkdir -p /data/media /backups

if [ -f /data/annuaire.sqlite3 ]; then
  python manage.py sauvegarder_sqlite --dossier /backups --jours 14 --minimum 3
fi

python manage.py migrate --noinput
python manage.py createcachetable
python manage.py reconstruire_fts

exec "$@"
