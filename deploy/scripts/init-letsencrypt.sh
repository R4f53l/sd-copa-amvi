#!/bin/sh
# Primeira emissão HTTP-01, antes de o Nginx ocupar a porta 80. Renovações usam webroot.
set -eu

compose() {
    docker compose -f docker-compose.prod.yml "$@"
}

DOMAIN=$(grep -E '^DOMAIN=' .env | cut -d= -f2- | tr -d "\"'")
EMAIL=$(grep -E '^LETSENCRYPT_EMAIL=' .env | cut -d= -f2- | tr -d "\"'")
[ -n "$DOMAIN" ] || { echo "set DOMAIN in .env" >&2; exit 1; }
[ -n "$EMAIL" ] || { echo "set LETSENCRYPT_EMAIL in .env" >&2; exit 1; }

# Confira dentro do contêiner: o usuário do host talvez não consiga ler live/.
state=$(compose run --rm -T --no-deps --entrypoint sh certbot -ec '
    cd /etc/letsencrypt
    for path in "live/$1" "archive/$1" "renewal/$1.conf"; do
        if [ -e "$path" ] || [ -L "$path" ]; then
            echo existing
            exit 0
        fi
    done
    echo new
' sh "$DOMAIN")
case "$state" in
    existing) echo "Certbot already has files for $DOMAIN. Skipping first issuance."; exit 0 ;;
    new) ;;
    *) echo "Could not check Certbot state for $DOMAIN" >&2; exit 1 ;;
esac

set -- certonly --standalone --non-interactive --agree-tos \
    --email "$EMAIL" --cert-name "$DOMAIN" -d "$DOMAIN"
if [ "${STAGING:-0}" = "1" ]; then
    set -- "$@" --dry-run
fi
compose run --rm -T --no-deps -p 80:80 --entrypoint certbot certbot "$@"

if [ "${STAGING:-0}" != "1" ]; then
    compose up -d nginx
fi
