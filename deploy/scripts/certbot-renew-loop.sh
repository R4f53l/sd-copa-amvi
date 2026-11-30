#!/bin/sh
# Certbot container command: try to renew the certificates twice a day.
# certbot only renews when a certificate is within 30 days of expiry.

trap exit TERM

while :; do
    certbot renew --webroot -w /var/www/certbot --quiet
    sleep 12h &
    wait $!
done
