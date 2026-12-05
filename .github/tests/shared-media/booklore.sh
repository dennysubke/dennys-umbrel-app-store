#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
export UMBREL_ROOT="$work/umbrel" APP_DATA_DIR="$work/app" DEVICE_DOMAIN_NAME=umbrel.local
mkdir -p "$UMBREL_ROOT/home/Downloads/Incoming" "$UMBREL_ROOT/home/Books/Fiction" "$APP_DATA_DIR/data/books/Existing"
cat > "$work/ci.yml" <<'YAML'
services:
  app_proxy:
    image: busybox:1.37.0
  web:
    ports:
      - "127.0.0.1:16060:6060"
YAML
compose=(docker compose -p books-test -f denny-booklore/docker-compose.yml -f "$work/ci.yml")
cleanup() {
  result=$?
  if ((result)); then "${compose[@]}" logs --tail 30 web db; fi
  "${compose[@]}" down -v
  rm -rf -- "$work"
}
trap cleanup EXIT
"${compose[@]}" up -d web
api=http://127.0.0.1:16060/api/v1
for attempt in {1..120}; do
  if curl -fsS --max-time 2 "$api/setup/status" >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -fsS -H 'Content-Type: application/json' -d '{"username":"reader","name":"Reader","email":"books@example.com","password":"fixture-password"}' "$api/setup" >/dev/null
token=$(curl -fsS -H 'Content-Type: application/json' -d '{"username":"reader","password":"fixture-password"}' "$api/auth/login" | jq -er '.accessToken')
for path in /shared/books/Fiction /downloads/Incoming /books/Existing; do
  curl -fsS -G -H "Authorization: Bearer $token" --data-urlencode "path=$(dirname "$path")" "$api/path" | jq -e --arg p "$path" 'index($p) != null'
done
