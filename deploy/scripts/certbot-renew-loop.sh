#!/bin/sh
# Comando do contêiner Certbot: tenta renovar os certificados duas vezes por dia.
# O certbot só renova quando faltam 30 dias ou menos para o vencimento.

trap exit TERM

while :; do
    certbot renew --webroot -w /var/www/certbot --quiet
    sleep 12h &
    wait $!
done
