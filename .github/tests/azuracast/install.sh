#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "AzuraCast check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-azuracast
container=${app}_gateway_1
fixture="$RUNNER_TEMP/azuracast"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec azuracast-host "$@"; }
umbrel() { timeout --kill-after=5s 1000 docker exec azuracast-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18495([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-azuracast/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install AzuraCast'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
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
jq -e '.requiresHttps and .port == 18495' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n azuracast-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
account_password=$(openssl rand -hex 22)
web=${app}_web_1
mkdir -p "$fixture/screens"
for phase in install restart; do
  # The two Docker health checks run independently, even when both services
  # can already answer requests. Wait for both results before inspecting them.
  for attempt in {1..120}; do
    states=$(host docker inspect -f '{{.State.Health.Status}}' "$container" "$web" 2>/dev/null || true)
    if [[ $states == $'healthy\nhealthy' ]]; then break; fi
    sleep 2
  done
  for name in "$container" "$web"; do
    host docker inspect "$name" | jq -e '.[0] |
      .State.Running and .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      all(.NetworkSettings.Networks | keys[]; . == "denny-azuracast_radio") and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "$web" | jq -e '.[0].Mounts | length == 10 and all(.[]; .Type == "bind" and (.Source | contains("/denny-azuracast/data/")))' >/dev/null
  host docker exec -u azuracast "$web" sh -ec '
    test "$ENABLE_WEB_UPDATER" = false
    test -w /var/azuracast/stations
    test -w /var/azuracast/backups
    test -w /var/azuracast/storage/uploads
  '
  if [[ $phase == install ]]; then
    # Short synthetic tones keep the test independent of external media and licences.
    for frequency in 220 330 440 550; do
      host docker exec -u azuracast "$web" ffmpeg -loglevel error -f lavfi \
        -i "sine=frequency=$frequency:duration=32" -af 'volume=0.1' \
        -b:a 64k -f mp3 pipe:1 > "$fixture/$frequency.mp3"
    done
  fi
  printf '%s\n' "$password" "$account_password" | python3 -u .github/tests/azuracast/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"SHARED_STATION","value":"northwave"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done

# A valid station must have both an nginx route and the opt-in setting after restart.
host docker exec "$container" sh -ec 'test "$SHARED_STATION" = northwave'
host docker exec "$web" grep -q 'listen/northwave' /var/azuracast/stations/northwave/config/nginx.conf
echo "Station listener route and sharing setting verified"
# Read live audio as a listener without either login.
for attempt in {1..60}; do
  if curl -fsS --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --max-time 8 \
      -D "$fixture/headers" "https://$domain:18495/stream/northwave/radio.mp3" \
      -o "$fixture/stream.mp3" 2>"$fixture/listen.log" || [[ $? == 28 ]]; then
    if grep -qi '^content-type: audio/mpeg' "$fixture/headers" && [[ $(stat -c %s "$fixture/stream.mp3") -gt 8192 ]]; then
      echo "Received live MP3 audio on $arch"
      break
    fi
  fi
  if [[ $attempt == 60 ]]; then
    cat "$fixture/listen.log"
    grep -Ei '^(http/|content-type:)' "$fixture/headers" || true
    host docker exec "$web" supervisorctl status || true
    exit 1
  fi
  sleep 2
done
umbrel apps.setSettings.mutate --appId "$app" --environment '[]' >/dev/null
for attempt in {1..80}; do
  code=$(curl -sS --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --max-time 3 -o /dev/null -w '%{http_code}' \
    "https://$domain:18495/stream/northwave/radio.mp3" || true)
  if [[ $code == 404 ]]; then break; fi
  sleep 2
done
test "$code" = 404
echo "Sharing disabled again. Verified AzuraCast on $arch"
