#!/bin/sh
# Nginx container command: start Nginx and reload it every 12 hours so
# certificates renewed by the certbot service are picked up.
set -e

(
    while :; do
        sleep 12h
        nginx -s reload
    done
) &

exec /docker-entrypoint.sh nginx -g 'daemon off;'
