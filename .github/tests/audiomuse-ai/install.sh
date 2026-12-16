#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "AudioMuse-AI check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-audiomuse-ai
container=${app}_web_1
fixture="$RUNNER_TEMP/audiomuse-ai"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec audiomuse-ai-host "$@"; }
umbrel() { timeout --kill-after=5s 420 docker exec audiomuse-ai-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18008([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-audiomuse-ai/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

if [[ $1 == install ]]; then
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install AudioMuse-AI'
  npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in {1..100}; do
    if [[ -s $fixture/url ]] && timeout -k 2 12 docker exec audiomuse-ai-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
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
  jq -e '.requiresHttps and .port == 18008 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null
  # Only the disposable runner can read this temporary login.
  printf '%s\n' "$password" > "$fixture/owner"
  exit 0
fi

[[ $1 == verify ]]
password=$(cat "$fixture/owner")
rm "$fixture/owner"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n audiomuse-ai-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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

# Use the exact name and image from the official Umbrel Navidrome package.
# Generate a small test album without copying any music or account data.
check_service db
check_service web
check_service worker
network=$(host docker inspect "$container" | jq -er '.[0].NetworkSettings.Networks | keys | first')
host mkdir -p /tmp/audiomuse-songs
host docker exec "$container" ffmpeg -nostdin -loglevel error -f lavfi \
  -i 'aevalsrc=(sin(2*PI*220*t)+0.4*sin(2*PI*330*t)+0.2*sin(2*PI*440*t))*(0.25+0.2*cos(4*PI*t)):s=44100:d=72' \
  -metadata title="Umbrel Pulse" -metadata artist="Test Signals" -metadata album="Wave Test" \
  -c:a flac /tmp/pulse.flac
host docker cp "$container:/tmp/pulse.flac" /tmp/audiomuse-songs/pulse.flac
host chmod 755 /tmp/audiomuse-songs
host chmod 644 /tmp/audiomuse-songs/pulse.flac
host docker run -d --name navidrome_server_1 --network "$network" \
  -p 127.0.0.1:14533:4533 -v /tmp/audiomuse-songs:/music:ro \
  deluan/navidrome:0.65.0@sha256:9e53a54af883627d7c4ca54a7a11c804e4b89844544eb715656fa93badce0ce4
nav_password=$(openssl rand -hex 21)
curl -fsS --retry 30 --retry-all-errors --max-time 5 --retry-delay 2 http://127.0.0.1:14533/ping >/dev/null
printf '{"username":"listener","password":"%s"}' "$nav_password" |
  curl -fsS --max-time 30 -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:14533/auth/createAdmin >/dev/null

# Wait for the first scan, which runs independently of the HTTP listener.
for attempt in {1..45}; do
  if curl -fsS --max-time 10 -G --data-urlencode "p=$nav_password" \
    'http://127.0.0.1:14533/rest/getRandomSongs.view?u=listener&v=1.16.1&c=umbrel-ci&f=json&size=1' |
    jq -e '."subsonic-response".randomSongs.song[0].title == "Umbrel Pulse"' >/dev/null; then
    echo 'Navidrome indexed the FLAC'
    break
  fi
  if [[ $attempt == 45 ]]; then echo 'Test library was not indexed' >&2; exit 1; fi
  sleep 2
done

for phase in install restart; do
  for svc in db web worker; do check_service "$svc"; done
  for svc in web worker; do
    host docker exec "${app}_${svc}_1" sh -ec '
      test "$(id -u)" = 1000
      test -w "$TEMP_DIR"
      test -w /app/plugin/installed
      test ${#POSTGRES_PASSWORD} -ge 32
      test "$POSTGRES_PASSWORD" != "${AUDIOMUSE_PASSWORD:-}"'
  done
  { printf '%s\n' "$password" "$nav_password"
    jq -er '.credentials.password | select(length >= 12)' "$fixture/details.json"
  } | python3 -u .github/tests/audiomuse-ai/browser.py "$domain" "$phase"
  host docker exec "${app}_db_1" psql -U audiomuse -d audiomusedb -Atc \
    "SELECT s.item_id FROM score s JOIN embedding e USING (item_id) WHERE s.title='Umbrel Pulse'" > "$fixture/$phase.track"
  test -s "$fixture/$phase.track"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
cmp "$fixture/install.track" "$fixture/restart.track"
echo "Verified the login, Navidrome, audio embedding and persistence on $arch"
