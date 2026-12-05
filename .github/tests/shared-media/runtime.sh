#!/usr/bin/env bash
# Exercise the packaged applications with empty app data and their shared folders.
set -euo pipefail
app="denny-$1"
work=$(mktemp -d)
export UMBREL_ROOT="$work/umbrel" DEVICE_DOMAIN_NAME=127.0.0.1
export APP_DATA_DIR="$UMBREL_ROOT/app-data/$app"
case "$1" in
  bitplay)    service=web; port=3347; health=/ ;;
  blackcandy) service=server; port=3000; health=/up ;;
  papra)      service=web; port=1221; health=/api/health ;;
  *) exit 2 ;;
esac
container="${app}_${service}_1"
cleanup() {
  result=$?
  if ((result)); then docker logs --tail 60 "$container" 2>/dev/null || true; fi
  docker rm -f "$container" >/dev/null 2>&1 || true
  rm -rf -- "$work"
}
trap cleanup EXIT
chmod 755 "$work"
mkdir -p "$UMBREL_ROOT"/{home/Downloads,home/Documents,app-data}
cp -a "$app" "$APP_DATA_DIR"
chown -R 1000:1000 "$UMBREL_ROOT/app-data" "$UMBREL_ROOT/home"

jq -n --arg svc "$service" --arg name "$container" --arg port "127.0.0.1:$port:$port" \
  '{services:{app_proxy:{image:"busybox:1.37.0"},($svc):{container_name:$name,ports:[$port]}}}' > "$work/test.json"
if [[ $1 == blackcandy ]]; then
  jq '.services.server.environment.WEB_CONCURRENCY="1"' "$work/test.json" > "$work/blackcandy.json"
  mv "$work/blackcandy.json" "$work/test.json"
fi
compose=(docker compose --project-name "$app" -f "$APP_DATA_DIR/docker-compose.yml" -f "$work/test.json")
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
case "$1" in
  bitplay)
    docker exec "$container" sh -ec 'echo shared > /app/torrent-data/example.mp4'
    test "$(cat "$UMBREL_ROOT/home/Downloads/BitPlay/example.mp4")" = shared
    ;;
  blackcandy)
    touch "$UMBREL_ROOT/home/Music/Shared.mp3" "$UMBREL_ROOT/home/Downloads/Download.flac" "$APP_DATA_DIR/media_data/Existing.mp3"
    docker exec "$container" docker/entrypoint.sh bin/rails runner '
      paths = MediaFile.file_paths("/media_data")
      expected = %w[/media_data/Existing.mp3 /media_data/Umbrel-Music/Shared.mp3 /media_data/Umbrel-Downloads/Download.flac]
      abort(paths.inspect) unless (expected - paths).empty?
      Playlist.create!(name: "Shared music", user: User.first!)
    '
    ;;
  papra)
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
    ;;
esac

"${compose[@]}" up -d --no-deps --force-recreate "$service"
ready
case "$1" in
  bitplay) test "$(docker exec "$container" cat /app/torrent-data/example.mp4)" = shared ;;
  blackcandy) docker exec "$container" docker/entrypoint.sh bin/rails runner 'abort unless Playlist.exists?(name: "Shared music")' ;;
  papra) curl -fsS -b "$work/cookies" "$api/organizations/$org/documents" | jq -e '.documentsCount == 1' ;;
esac
