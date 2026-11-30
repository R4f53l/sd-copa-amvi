#!/bin/sh
# Container start-up: publish static files, apply migrations, run the app.
set -e

# Nginx serves /static/ from this shared volume.
if [ -d /srv/static ]; then
    cp -r /app/staticfiles/. /srv/static/
fi

if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
    python manage.py migrate --noinput
fi

exec "$@"
