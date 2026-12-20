#!/bin/sh
# Inicialização do contêiner: publica arquivos estáticos, aplica migrations e inicia o app.
set -e

# O Nginx serve /static/ a partir deste volume compartilhado.
if [ -d /srv/static ]; then
    cp -r /app/staticfiles/. /srv/static/
fi

if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
    python manage.py migrate --noinput
fi

exec "$@"
