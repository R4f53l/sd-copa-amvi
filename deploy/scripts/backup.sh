#!/bin/sh
# Daily PostgreSQL backup loop (runs inside the "backup" service).
#   BACKUP_KEEP_DAYS  how many days of dumps to keep (default 7)
#   BACKUP_INTERVAL   seconds between dumps (default 86400 = 1 day)
set -eu

BACKUP_DIR=/backups
KEEP_DAYS="${BACKUP_KEEP_DAYS:-7}"
INTERVAL="${BACKUP_INTERVAL:-86400}"

mkdir -p "$BACKUP_DIR"

while true; do
    file="$BACKUP_DIR/copa_amvi-$(date +%Y%m%d-%H%M%S).sql.gz"
    if pg_dump --no-owner --clean --if-exists | gzip > "$file.tmp"; then
        mv "$file.tmp" "$file"
        echo "$(date -Iseconds) backup ok: $file ($(du -h "$file" | cut -f1))"
    else
        rm -f "$file.tmp"
        echo "$(date -Iseconds) backup FAILED" >&2
    fi
    find "$BACKUP_DIR" -name 'copa_amvi-*.sql.gz' -mtime +"$KEEP_DAYS" -delete
    sleep "$INTERVAL"
done
