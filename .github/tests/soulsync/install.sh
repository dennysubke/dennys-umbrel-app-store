#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "soulsync check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-soulsync
fixture="$RUNNER_TEMP/soulsync"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec soulsync-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec soulsync-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(28390|29390)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-soulsync/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
# Keep third-party services out of this test. Only the local host gateway
# needs to reach SoulSync. The published package allows online integrations.
sed -i 's/^  media: {}$/  media: {internal: true}/' "$repo/$app/docker-compose.yml"
grep -qF 'media: {internal: true}' "$repo/$app/docker-compose.yml"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install SoulSync'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# A slow or failed boot must be detected before account creation. While the
# host is still empty, retry the Umbrel daemon once. Never reset an app test.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec soulsync-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel; then
  echo 'The empty test host is still unavailable. Restarting its Umbrel service.'
  host systemctl is-active docker umbrel || true
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel; then
    host systemctl --failed --no-pager || true
    host journalctl -u umbrel --no-pager -p warning -n 25 || true
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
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
  grep -Eiv 'password|secret|token|key|authorization' "$fixture/install.log" |
    tail -40 | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' >&2 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 28390' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n soulsync-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
app_password=$(openssl rand -hex 21)
echo "::add-mask::$app_password"

web_exec() { host docker exec "$web" "$@"; }

check_app() {
  local image
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]] &&
       web_exec curl -fsS --max-time 8 http://localhost:8008/api/startup-status | jq -e '.status == "ready"' >/dev/null; then
      break
    fi
    sleep 2
  done
  web_exec curl -fsS --max-time 8 http://localhost:8008/api/startup-status | jq -e '.status == "ready"' >/dev/null
  host docker inspect "$web" | jq -e '.[0] | .State.Health.Status == "healthy" and
    .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and
    .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.HostConfig.PortBindings | keys == ["29390/tcp"]) and
    (.NetworkSettings.Networks | keys == ["denny-soulsync_media"]) and
    any(.Mounts[]; .Destination == "/app/data" and .RW) and
    any(.Mounts[]; .Destination == "/app/config" and .RW) and
    any(.Mounts[]; .Destination == "/app/Transfer" and .RW and (.Source | endswith("/Downloads/SoulSync/Music"))) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock" and .Destination != "/media")' >/dev/null
  test "$(host docker network inspect -f '{{.Internal}}' denny-soulsync_media)" = true
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  test "$(web_exec id -u)" = 1000
  test "$(web_exec printenv SOULSYNC_CONNECT_DISABLE)" = 1
  if web_exec curl -ksS --max-time 4 https://127.0.0.1:29390/ >/dev/null 2>&1; then
    echo "Unexpected pairing listener" >&2
    exit 1
  fi
  if [[ $1 == install ]]; then
    web_exec ffmpeg -loglevel error -f lavfi -i 'sine=frequency=440:duration=5' \
      -metadata title=Signal -metadata artist=Studio -c:a flac /app/Transfer/Signal.flac
  else
    test "$(web_exec printenv TZ)" = Europe/Berlin
    web_exec test -s /existing/Signal.flac
    if web_exec touch /existing/should-not-write 2>/dev/null; then exit 1; fi
  fi
  host test -s /home/umbrel/umbrel/home/Downloads/SoulSync/Music/Signal.flac
  printf '%s\n' "$password" "$app_password" | python3 -u .github/tests/soulsync/browser.py "$domain" "$1"
  for file in /app/config/config.json /app/data/music_library.db /app/data/.encryption_key; do
    web_exec test -s "$file"
  done
}

check_app install
original_key=$(web_exec sha256sum /app/data/.encryption_key)
umbrel files.createDirectory.mutate --path /Home/Collection >/dev/null
host setpriv --reuid=1000 --regid=1000 --clear-groups cp \
  /home/umbrel/umbrel/home/Downloads/SoulSync/Music/Signal.flac /home/umbrel/umbrel/home/Collection/
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"existing-music","sourcePath":"/Home/Collection"}]' \
  --environment '[{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
for attempt in {1..100}; do
  if [[ $(web_exec printenv TZ 2>/dev/null || true) == Europe/Berlin ]] &&
     web_exec test -s /existing/Signal.flac &&
     web_exec curl -fs --max-time 8 http://localhost:8008/api/startup-status | jq -e '.status == "ready"' >/dev/null; then
    break
  fi
  sleep 2
done
test "$(web_exec printenv TZ)" = Europe/Berlin
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
check_app restart
test "$original_key" = "$(web_exec sha256sum /app/data/.encryption_key)"
echo "Verified SoulSync on $arch with HTTPS, setup, local FLAC, folder access and persistent login"
