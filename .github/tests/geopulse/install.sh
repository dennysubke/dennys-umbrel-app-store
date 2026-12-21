#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "geopulse check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-geopulse
fixture="$RUNNER_TEMP/geopulse"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec geopulse-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec geopulse-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])53946([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-geopulse/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install GeoPulse'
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
       timeout 12 docker exec geopulse-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 53946' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n geopulse-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
app_password="Aa1!$(openssl rand -hex 18)"
echo "::add-mask::$app_password"

ready() {
  local name image
  for service in db backend web; do
    name=${app}_${service}_1
    for attempt in {1..115}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] |
      .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
  psql_app "SELECT NOT (rolsuper OR rolcreaterole OR rolcreatedb) FROM pg_roles WHERE rolname='geopulse'" | grep -qx t
  psql_app "SELECT count(*) FROM pg_extension WHERE extname IN ('postgis','postgis_topology')" | grep -qx 2
  for service in web backend; do
    test "$(host docker exec "${app}_${service}_1" id -u)" = 1000
  done
  host docker exec "${app}_backend_1" sh -ec '
    key=/app/keys/ai-encryption-key.txt
    test "$(base64 -d "$key" | wc -c)" -eq 32
    test "$(stat -c %a "$key")" = 600
    test -w /data/geopulse-backups && test -w /data/geopulse-import
  '
}

psql_app() {
  host docker exec "${app}_db_1" psql -X -v ON_ERROR_STOP=1 -U postgres -d geopulse -Atc "$1"
}

for phase in install restart; do
  ready
  echo "Services and private PostGIS database healthy after $phase"
  host docker exec "${app}_backend_1" sha256sum /app/keys/ai-encryption-key.txt > "$fixture/key-$phase"
  printf '%s\n%s\n' "$password" "$app_password" | python3 -u .github/tests/geopulse/browser.py "$domain" "$phase" "$fixture"
  psql_app "SELECT role FROM users WHERE email = 'traveler@example.com'" | grep -qx ADMIN
  for attempt in {1..30}; do
    points=$(psql_app "SELECT count(*) FROM gps_points WHERE source_type='OWNTRACKS' AND abs(ST_X(coordinates) - 2.2945) < 0.00001 AND abs(ST_Y(coordinates) - 48.8584) < 0.00001")
    if [[ $points == 1 ]]; then break; fi
    sleep 1
  done
  test "$points" = 1
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
cmp "$fixture/key-install" "$fixture/key-restart"
echo "Verified GeoPulse on native $arch including the first administrator, saved GPS point and persistent key"
