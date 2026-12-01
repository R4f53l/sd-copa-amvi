#!/bin/sh
# Rotina diária de backup do PostgreSQL (executada no serviço "backup").
#   BACKUP_KEEP_DAYS  quantos dias de cópias manter (padrão: 7)
#   BACKUP_INTERVAL   intervalo entre cópias, em segundos (padrão: 86400 = 1 dia)
set -eu

BACKUP_DIR=/backups
KEEP_DAYS="${BACKUP_KEEP_DAYS:-7}"
INTERVAL="${BACKUP_INTERVAL:-86400}"

write_backup() (
    file=$1
    tmp=$(mktemp -d "$file.XXXXXX") || exit 1
    trap 'rm -f "$tmp/dump"; rmdir "$tmp"' EXIT
    pg_dump --no-owner --clean --if-exists -Z 6 > "$tmp/dump" &&
        mv "$tmp/dump" "$file"
)

# Cópias manuais usam o mesmo formato e só são publicadas quando terminam com sucesso.
if [ "$#" -eq 1 ]; then
    write_backup "$1"
    exit
fi

mkdir -p "$BACKUP_DIR"
while true; do
    file="$BACKUP_DIR/copa_amvi-$(date +%Y%m%d-%H%M%S).sql.gz"
    if write_backup "$file"; then
        echo "$(date -Iseconds) backup ok: $file ($(du -h "$file" | cut -f1))"
    else
        echo "$(date -Iseconds) backup FAILED" >&2
    fi
    find "$BACKUP_DIR" -name 'copa_amvi-*.sql.gz' -mtime +"$KEEP_DAYS" -delete
    sleep "$INTERVAL"
done
