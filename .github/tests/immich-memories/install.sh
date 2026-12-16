#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Immich Memories check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-immich-memories
container=${app}_web_1
fixture="$RUNNER_TEMP/immich-memories"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec immich-memories-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec immich-memories-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])22830([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-immich-memories/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Immich Memories'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 22830 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n immich-memories-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
check_service() {
  local name="${app}_${1}_1" image
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$name" | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
    (.HostConfig.CapAdd // [] | length == 0) and (.HostConfig.Devices // [] | length == 0) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$name")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
}

# The test server uses the same service name and image as Umbrel's Immich app.
# Publish only to runner loopback for seeding this empty library. No ML service.
check_service web
network=$(host docker inspect "$container" | jq -er '.[0].NetworkSettings.Networks | keys | first')
pgpass=$(openssl rand -hex 20)
host docker run -d --name immich_postgres_1 --network "$network" --shm-size 128m \
  -e POSTGRES_DB=immich -e POSTGRES_PASSWORD="$pgpass" -e POSTGRES_INITDB_ARGS=--data-checksums \
  ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0@sha256:41eacbe83eca995561fe43814fd4891e16e39632806253848efaf04d3c8a8b84
host docker run -d --name immich_redis_1 --network "$network" \
  valkey/valkey:8-bookworm@sha256:fea8b3e67b15729d4bb70589eb03367bab9ad1ee89c876f54327fc7c6e618571
for attempt in {1..60}; do
  if host docker exec immich_postgres_1 pg_isready -U postgres -d immich >/dev/null; then break; fi
  sleep 2
done
host docker run -d --name immich_server_1 --network "$network" -p 127.0.0.1:12283:2283 \
  -e DB_HOSTNAME=immich_postgres_1 -e DB_USERNAME=postgres -e DB_DATABASE_NAME=immich \
  -e DB_PASSWORD="$pgpass" -e REDIS_HOSTNAME=immich_redis_1 -e IMMICH_MACHINE_LEARNING_ENABLED=false \
  -e IMMICH_IGNORE_MOUNT_CHECK_ERRORS=true \
  ghcr.io/immich-app/immich-server:v3.4.2@sha256:fc880c1bf665b4aab1e74c15e56ab871225989cd546536e6b77e771869af06bd
# Only extract data files from the pinned upstream test library. Photo credits
# and licences are recorded alongside each image in library.json.
curl -fsSL --retry 3 https://codeload.github.com/sam-dumont/immich-memories/tar.gz/1e6b1a9d9b51e8ebc15d8ae761163ae847f6b187 |
  tar -xz --strip-components=5 -C "$fixture" --wildcards \
    '*/tests/e2e/fixtures/library/library.json' '*/tests/e2e/fixtures/library/north-*.jpg'
curl -fsS --retry 60 --retry-delay 2 --retry-all-errors --max-time 10 \
  http://127.0.0.1:12283/api/server/ping | jq -e '.res == "pong"'

for phase in install restart; do
  echo "Checking Immich Memories after $phase on $arch"
  check_service web
  host docker inspect "$container" | jq -e '.[0] |
    .Config.User == "1000:1000" and
    any(.Mounts[]; .Destination == "/home/immich/.immich-memories" and .RW) and
    any(.Mounts[]; .Destination == "/app/output" and .RW)' >/dev/null
  host docker exec "$container" sh -ec '
    test ${#IMMICH_MEMORIES_SECRET_KEY} -ge 32
    test "$IMMICH_MEMORIES_AUTH_PASSWORD" != "$IMMICH_MEMORIES_SECRET_KEY"
    test "$IMMICH_MEMORIES_DEPLOYMENT_TIER" = basic
    test -w /app/output && test -w "$HOME/.immich-memories"'
  { printf '%s\n' "$password"
    jq -er '.credentials.password | select(length >= 12)' "$fixture/details.json"
  } | python3 -u .github/tests/immich-memories/browser.py "$domain" "$phase" "$fixture"

  if [[ $phase == install ]]; then
    for attempt in 1 2 3; do
      if host docker exec "$container" immich-memories models fetch; then break; fi
      if [[ $attempt == 3 ]]; then exit 1; fi
      sleep 10
    done
    # Demo JPEGs have no camera EXIF. Match the per-film option in Length and pictures.
    host docker exec "$container" immich-memories generate --from-album "Nordic summer" \
      --include-photos --accept-any-provenance --duration 30 --resolution 720p --quality low --format mp4 \
      --no-upload-to-immich --output /app/output/holiday.mp4
  fi
  host docker exec "$container" sh -ec '
    film=$(find /app/output -name "*.mp4" -size +0c -print -quit)
    test -n "$film"
    ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "$film" | grep -qx video
    ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "$film" | grep -qx audio
    sha256sum "$film"' > "$fixture/$phase.sha"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
cmp "$fixture/install.sha" "$fixture/restart.sha"
echo "Verified a real Immich album, MP4 with sound, saved credentials and film persistence on $arch"
