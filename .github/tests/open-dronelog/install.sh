#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "open-dronelog check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-open-dronelog
fixture="$RUNNER_TEMP/open-dronelog"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec open-dronelog-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec open-dronelog-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28399([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-open-dronelog/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Open DroneLog'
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
       timeout 12 docker exec open-dronelog-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28399' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n open-dronelog-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
app_password=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app and .credentials.defaultUsername == "default") | .credentials.defaultPassword | select(length == 64)')
changed=$(openssl rand -hex 20)
echo "::add-mask::$changed"
echo "::add-mask::$app_password"

web_exec() { host docker exec "$web" "$@"; }

check_app() {
  local image
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]]; then
      break
    fi
    sleep 2
  done
  host docker inspect "$web" | jq -e '.[0] | .State.Health.Status == "healthy" and
    .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
    .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.HostConfig.PortBindings | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-open-dronelog_logbook"]) and
    any(.Mounts[]; .Destination == "/data/drone-logbook" and .RW and (.Source | endswith("/data/logbook"))) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  if [[ $1 != install ]]; then
    host docker inspect "$web" | jq -e 'any(.[0].Mounts[]; .Destination == "/flight-logs" and .RW == false)' >/dev/null
    test "$(web_exec printenv SESSION_TTL_HOURS)" = 8
  fi
  printf '%s\n' "$password" "$app_password" "$changed" | python3 -u .github/tests/open-dronelog/browser.py "$domain" "$1"
  web_exec sh -ec '
    cd /data/drone-logbook
    for file in flights.db profile_auth.json uploaded/Harbour.csv; do
      test -s "$file"
      test "$(stat -c %u:%a "$file")" = 1000:600
    done
  '
  if host docker logs "$web" 2>&1 | grep -Ei 'ERROR open_dronelog|emerg|permission denied|read-only file system|panicked at' >/dev/null; then
    echo 'Detected database, permissions or runtime errors' >&2
    exit 1
  fi
}

check_app install
umbrel files.createDirectory.mutate --path /Home/FlightLogs >/dev/null
sed 's/2026-03-10/2026-03-11/' .github/tests/open-dronelog/Harbour.csv |
  docker exec -i open-dronelog-host sh -ec 'cd /home/umbrel/umbrel/home/FlightLogs; cat > Valley.csv; chown 1000:1000 Valley.csv'
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"flight-logs","sourcePath":"/Home/FlightLogs"}]' \
  --environment '[{"name":"SESSION_TTL_HOURS","value":"8"}]' >/dev/null
for attempt in {1..60}; do
  if web_exec test -s /flight-logs/Valley.csv 2>/dev/null; then break; fi
  sleep 2
done
check_app folder
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
check_app restart
echo "Open DroneLog passed on $arch with the changed password, both flights, upload and settings preserved"
