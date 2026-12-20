#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "ev-trip-log check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-ev-trip-log
fixture="$RUNNER_TEMP/ev-trip-log"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ev-trip-log-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec ev-trip-log-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18527([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-ev-trip-log/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install ev-trip-log'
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
       timeout 12 docker exec ev-trip-log-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18527' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n ev-trip-log-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
credential=$(jq -er '.credentials.password | select(length >= 10)' <<< "$details")
echo "::add-mask::$credential"
db="${app}_db_1"
logger="${app}_logger_1"
query() { host docker exec "$db" psql -X -v ON_ERROR_STOP=1 -At -U postgres -d evlog -c "$1"; }
check_services() {
  local container service image
  for service in db mqtt migrate logger dashboards grafana web; do
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    if [[ $service == dashboards || $service == migrate ]]; then
      host docker inspect "$container" | jq -e '.[0].State | .Status == "exited" and .ExitCode == 0' >/dev/null
    else
      for attempt in {1..75}; do
        [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container") == healthy ]] && break
        sleep 2
      done
      test "$(host docker inspect -f '{{.State.Health.Status}}' "$container")" = healthy
    fi
  done
  test "$(query "SELECT count(*) FROM pg_roles WHERE rolname IN ('vehicle','reports') AND NOT rolsuper")" = 2
  test "$(query "SELECT has_table_privilege('reports','drives','SELECT') AND NOT has_table_privilege('reports','settings','UPDATE') AND NOT has_schema_privilege('reports','private','USAGE') AND NOT has_table_privilege('reports','private.tokens','SELECT')")" = t
  test "$(query 'SELECT count(*) FROM private.tokens')" = 0
  host docker exec "$logger" sh -ec 'test "${#ENCRYPTION_KEY}" -ge 32 && test "$ENCRYPTION_KEY" != "$DATABASE_PASS"'
  host docker exec "${app}_grafana_1" test -s /var/lib/grafana/grafana.db
  if host docker exec "${app}_mqtt_1" mosquitto_pub -h 127.0.0.1 -t test -n -q 1 2>/dev/null; then
    echo "Unexpected anonymous MQTT access" >&2
    exit 1
  fi
  echo "Healthy $arch services, private tokens, read-only reporting and authenticated MQTT verified"
}
for phase in install import restart; do
  echo "Verifying $phase"
  check_services
  printf '%s\n%s' "$password" "$credential" | python3 -u .github/tests/ev-trip-log/browser.py "$domain" "$phase"
  test "$(query 'SELECT unit_of_length FROM settings')" = mi
  if [[ $phase != install ]]; then
    test "$(query "SELECT count(*) FROM cars WHERE name='Test Drive'")" = 1
    test "$(query "SELECT count(*) FROM positions")" -ge 2
  fi
  if [[ $phase == restart ]]; then break; fi
  imports=/home/umbrel/umbrel/home/TripCSV
  if [[ $phase == install ]]; then
    umbrel files.createDirectory.mutate --path /Home/TripCSV >/dev/null
    # Write inside the booted host's mount namespace, where Umbrel Files lives.
    docker exec -i --user 1000:1000 ev-trip-log-host sh -ec 'umask 022; cat > "$1"' sh "$imports/TeslaFi12024.csv" < .github/tests/ev-trip-log/TeslaFi12024.csv
    umbrel files.list.query --path /Home/TripCSV | jq -e 'any(.. | objects; .name? == "TeslaFi12024.csv")' >/dev/null
    umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"import","sourcePath":"/Home/TripCSV"}]' >/dev/null
    for attempt in {1..100}; do
      if host docker exec "$logger" test -r /opt/app/import/TeslaFi12024.csv 2>/dev/null; then break; fi
      sleep 2
    done
    host docker exec "$logger" test -r /opt/app/import/TeslaFi12024.csv
    host docker inspect "$logger" | jq -e 'any(.[0].Mounts[]; .Destination=="/opt/app/import" and .RW==false)' >/dev/null
  else
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    host rm "$imports/TeslaFi12024.csv"
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified EV Trip Log on $arch"
