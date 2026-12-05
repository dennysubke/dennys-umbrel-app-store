#!/usr/bin/env bash
# Use real Docker containers. The stand-in for the Umbrel API checks that the
# old container is stopped before allowing this test to recreate it.
set -euo pipefail
app="denny-$1"
repo=$(pwd)
work=$(mktemp -d)
export UMBREL_ROOT="$work/umbrel" DEVICE_DOMAIN_NAME=127.0.0.1
export APP_DATA_DIR="$UMBREL_ROOT/app-data/$app"
store="$UMBREL_ROOT/app-stores/dennysubke-dennys-umbrel-app-store-fixture"
case "$1" in
  bitplay)    service=web; source=/app/torrent-data; dest="$UMBREL_ROOT/home/Downloads/BitPlay"; db=''; port=3347; health=/ ;;
  blackcandy) service=server; source=/app/storage; dest="$APP_DATA_DIR/data/storage"; db=production.sqlite3; port=3000; health=/up ;;
  papra)      service=web; source=/app/app-data; dest="$APP_DATA_DIR/data/archive"; db=db/db.sqlite; port=1221; health=/api/health ;;
esac
container="${app}_${service}_1"
export expected_app="$app" expected_container="$container"
cleanup() {
  result=$?
  if ((result)); then docker logs --tail 60 "$container" 2>/dev/null || true; fi
  docker rm -f "$container" >/dev/null 2>&1 || true
  rm -rf -- "$work"
}
trap cleanup EXIT
chmod 755 "$work"
mkdir -p "$store/scripts" "$work/bin" "$work/legacy" "$UMBREL_ROOT"/{home/Downloads,home/Documents,app-data}
cp -a "$repo/$app" "$store/" && cp -a "$repo/$app" "$APP_DATA_DIR"
cp "$repo/scripts/adopt-shared-folders" "$store/scripts/"
chown -R 1000:1000 "$UMBREL_ROOT/app-data" "$UMBREL_ROOT/home"
printf 'preserve this attachment or download' > "$work/legacy/fixture.bin"
if [[ -n $db ]]; then
  python3 - "$work/legacy/$db" <<'PY'
import sqlite3, sys
from pathlib import Path
p = Path(sys.argv[1])
p.parent.mkdir(parents=True, exist_ok=True)
with sqlite3.connect(p) as db:
    db.execute("create table legacy_marker(value text)")
    db.execute("insert into legacy_marker values ('old installation')")
PY
fi

# Bind only the new container to loopback, as the test runs each app on its own runner.
jq -n --arg svc "$service" --arg name "$container" --arg port "127.0.0.1:$port:$port" \
  '{services:{app_proxy:{image:"busybox:1.37.0"},($svc):{container_name:$name,ports:[$port]}}}' > "$work/test.json"
if [[ $1 == blackcandy ]]; then
  jq '.services.server.environment.WEB_CONCURRENCY="1"' "$work/test.json" > "$work/blackcandy.json"
  mv "$work/blackcandy.json" "$work/test.json"
fi
compose=(docker compose --project-name "$app" -f "$APP_DATA_DIR/docker-compose.yml" -f "$work/test.json")
image=$("${compose[@]}" config --format json | jq -r --arg svc "$service" '.services[$svc].image')
docker run -d --name "$container" --entrypoint sh "$image" -c 'while :; do sleep 60; done' >/dev/null
docker exec --user 0 "$container" mkdir -p "$source"
docker cp "$work/legacy/." "$container:$source"

cat > "$work/bin/sudo" <<'EXEC'
#!/bin/sh
exec "$@"
EXEC
cat > "$work/bin/umbreld" <<'EXEC'
#!/bin/sh
set -eu
[ "$*" = "client apps.update.mutate --appId $expected_app" ]
[ "$(docker inspect --format '{{.State.Running}}' "$expected_container")" = false ]
EXEC
chmod +x "$work/bin/"*
export PATH="$work/bin:$PATH"
install -d -o 1000 -g 1000 "$work/cli"
as_owner=(setpriv --reuid=1000 --regid=1000 --groups="$(stat -c %g /var/run/docker.sock)" env HOME="$work/cli")
"${as_owner[@]}" "$store/scripts/adopt-shared-folders" "$app"
cmp "$work/legacy/fixture.bin" "$dest/fixture.bin"
# A second adoption of the old container must refuse to overwrite copied data.
if "${as_owner[@]}" "$store/scripts/adopt-shared-folders" "$app"; then exit 1; fi
docker rm "$container" >/dev/null
"$APP_DATA_DIR/hooks/pre-start"
"${compose[@]}" up -d --no-deps "$service"

ready() {
  for attempt in {1..100}; do
    if curl -fsS --max-time 2 "http://127.0.0.1:$port$health" >/dev/null 2>&1; then return; fi
    sleep 1
  done
  return 1
}
ready
"${as_owner[@]}" "$store/scripts/adopt-shared-folders" "$app"
if [[ $1 == blackcandy ]]; then
  touch "$UMBREL_ROOT/home/Music/Shared.mp3" "$UMBREL_ROOT/home/Downloads/Download.flac" "$APP_DATA_DIR/media_data/Existing.mp3"
  docker exec "$container" docker/entrypoint.sh bin/rails runner \
    'paths = MediaFile.file_paths("/media_data"); abort(paths.inspect) unless %w[/media_data/Existing.mp3 /media_data/Umbrel-Music/Shared.mp3 /media_data/Umbrel-Downloads/Download.flac].all? { |p| paths.include?(p) }'
elif [[ $1 == papra ]]; then
  api="http://127.0.0.1:$port/api"
  curl -fsS -c "$work/cookies" -H 'Content-Type: application/json' -d '{"name":"Test","email":"folder@example.com","password":"fixture-password"}' "$api/auth/sign-up/email" >/dev/null
  org=$(curl -fsS -b "$work/cookies" -H 'Content-Type: application/json' -d '{"name":"Documents"}' "$api/organizations" | jq -er '.organization.id')
  inbox="$UMBREL_ROOT/home/Documents/Papra/$org"
  install -d -o 1000 -g 1000 "$inbox"
  printf 'A document from the shared inbox.' > "$inbox/scan.txt"
  for attempt in {1..45}; do
    if curl -fsS -b "$work/cookies" "$api/organizations/$org/documents" | jq -e '.documentsCount == 1' >/dev/null; then break; fi
    sleep 1
  done
  curl -fsS -b "$work/cookies" "$api/organizations/$org/documents" | jq -e '.documentsCount == 1'
  test -n "$(find "$inbox/ingestion-done" -type f -name '*.txt' -print -quit)"
fi
"${compose[@]}" up -d --no-deps --force-recreate "$service"
ready
test "$(docker exec "$container" cat "$source/fixture.bin")" = 'preserve this attachment or download'
if [[ -n $db ]]; then
  python3 - "$dest/$db" <<'PY'
import sqlite3, sys
with sqlite3.connect(sys.argv[1]) as db:
    assert db.execute("select value from legacy_marker").fetchone() == ("old installation",)
    assert db.execute("pragma integrity_check").fetchone() == ("ok",)
PY
fi
