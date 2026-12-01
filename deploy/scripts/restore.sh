#!/bin/sh
# Restaura um backup criado por backup.sh. Execute na pasta do projeto:
#   sh deploy/scripts/restore.sh backups/copa_amvi-YYYYMMDD-HHMMSS.sql.gz
# A cópia foi criada com --clean, então as tabelas existentes serão substituídas.
set -eu

COMPOSE="docker compose -f docker-compose.prod.yml"
dump="${1:?usage: restore.sh <backup.sql.gz>}"

[ -f "$dump" ] || { echo "file not found: $dump" >&2; exit 1; }

printf 'This REPLACES the current database with %s. Continue? [y/N] ' "$dump"
read -r answer
[ "$answer" = "y" ] || { echo "aborted"; exit 1; }

$COMPOSE stop web
gunzip -c "$dump" | $COMPOSE exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
$COMPOSE start web
echo "restored $dump"
