#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"
ENV_FILE="${ENV_FILE:-.env.production}"
COMPOSE_FILES=(-f docker-compose.yml -f docker-compose.prod.yml)
BACKUP_DIR="$(grep -E '^BACKUP_DIR=' "$ENV_FILE" | tail -n 1 | cut -d= -f2-)"
RETENTION_DAYS="$(grep -E '^BACKUP_RETENTION_DAYS=' "$ENV_FILE" | tail -n 1 | cut -d= -f2-)"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/topic-fair}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_FILE="$BACKUP_DIR/topic-fair-$STAMP.sql.gz"

docker compose --env-file "$ENV_FILE" "${COMPOSE_FILES[@]}" exec -T db \
  sh -c 'pg_dump --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --no-owner --no-privileges' \
  | gzip -c > "$BACKUP_FILE"
chmod 600 "$BACKUP_FILE"
gzip -t "$BACKUP_FILE"
find "$BACKUP_DIR" -type f -name 'topic-fair-*.sql.gz' -mtime "+$RETENTION_DAYS" -delete
printf 'Резервная копия создана: %s\n' "$BACKUP_FILE"
