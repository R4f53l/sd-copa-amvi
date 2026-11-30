#!/bin/sh
# First HTTPS certificate for the domain in .env (run once per server).
#   sh deploy/scripts/init-letsencrypt.sh            # real certificate
#   STAGING=1 sh deploy/scripts/init-letsencrypt.sh  # test run, no limits
#
# Nginx refuses to start without a certificate, and Let's Encrypt needs
# Nginx running to validate the domain. So: create a throw-away
# self-signed certificate, start Nginx, request the real one, reload.
set -eu

COMPOSE="docker compose -f docker-compose.prod.yml"

# Reads DOMAIN and LETSENCRYPT_EMAIL from .env.
DOMAIN=$(grep -E '^DOMAIN=' .env | cut -d= -f2- | tr -d '"' | tr -d "'")
EMAIL=$(grep -E '^LETSENCRYPT_EMAIL=' .env | cut -d= -f2- | tr -d '"' | tr -d "'")
[ -n "$DOMAIN" ] || { echo "set DOMAIN in .env" >&2; exit 1; }
[ -n "$EMAIL" ] || { echo "set LETSENCRYPT_EMAIL in .env" >&2; exit 1; }

CONF=deploy/certbot/conf
LIVE="$CONF/live/$DOMAIN"
mkdir -p "$LIVE" deploy/certbot/www

echo "### Temporary self-signed certificate for $DOMAIN"
$COMPOSE run --rm --entrypoint "\
  openssl req -x509 -nodes -newkey rsa:2048 -days 1 \
    -keyout /etc/letsencrypt/live/$DOMAIN/privkey.pem \
    -out /etc/letsencrypt/live/$DOMAIN/fullchain.pem \
    -subj /CN=localhost" certbot

echo "### Starting Nginx"
$COMPOSE up -d nginx

echo "### Removing the temporary certificate"
$COMPOSE run --rm --entrypoint "\
  rm -rf /etc/letsencrypt/live/$DOMAIN \
         /etc/letsencrypt/archive/$DOMAIN \
         /etc/letsencrypt/renewal/$DOMAIN.conf" certbot

STAGING_ARG=""
if [ "${STAGING:-0}" = "1" ]; then
    STAGING_ARG="--staging"
fi

echo "### Requesting the Let's Encrypt certificate"
$COMPOSE run --rm --entrypoint "\
  certbot certonly --webroot -w /var/www/certbot $STAGING_ARG \
    --email $EMAIL --agree-tos --no-eff-email \
    -d $DOMAIN" certbot

echo "### Reloading Nginx"
$COMPOSE exec nginx nginx -s reload

echo "### Done: https://$DOMAIN"
