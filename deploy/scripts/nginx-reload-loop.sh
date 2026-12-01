#!/bin/sh
# Comando do contêiner Nginx: inicia o serviço e o recarrega a cada 12 horas
# para reconhecer os certificados renovados pelo serviço certbot.
set -e

(
    while :; do
        sleep 12h
        nginx -s reload
    done
) &

exec /docker-entrypoint.sh nginx -g 'daemon off;'
