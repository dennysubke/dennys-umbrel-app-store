#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Excaliself check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-excaliself
fixture="$RUNNER_TEMP/excaliself"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec excaliself-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec excaliself-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])13041([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-excaliself/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Excaliself'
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
       timeout 12 docker exec excaliself-host umbreld client user.exists.query >/dev/null 2>&1; then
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
  tail -60 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 13041' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n excaliself-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

web="${app}_web_1"
db="${app}_db_1"

ready() {
  local container="$1"
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null |
      jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return 0
    fi
    sleep 2
  done
  echo "Timed out waiting for $container" >&2
  return 1
}

sql() {
  host docker exec "$db" psql -U excaliself -d excaliself -At -v ON_ERROR_STOP=1 -c "$1"
}

for phase in install restart; do
  for container in "$db" "$web"; do
    ready "$container"
    [[ $(host docker exec "$container" uname -m) == "$(uname -m)" ]]
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.CapDrop | index("ALL") != null) and
      (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  done
  host docker inspect "$web" | jq -e '.[0] |
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    (.NetworkSettings.Networks | keys == ["denny-excaliself_database","denny-excaliself_excaliself"])' >/dev/null
  host docker inspect "$db" | jq -e '.[0] |
    .Config.User == "70:70" and
    (.NetworkSettings.Networks | keys == ["denny-excaliself_database"]) and
    any(.Mounts[]; .Destination == "/var/lib/postgresql/data" and .RW)' >/dev/null
  host docker exec "$web" sh -ec '
    test "$PREVIEW_MODE" = false && test "${#BETTER_AUTH_SECRET}" -eq 64
    test "$BASE_URL" = "$1"
  ' sh "https://$domain:13041"
  [[ $(sql 'SHOW is_superuser') == off ]]
  printf '%s' "$password" | python3 -u .github/tests/excaliself/browser.py "$domain" "$phase" "$fixture"
  [[ $(sql "SELECT count(*) FROM users WHERE role='admin'") == 1 ]]
  # Wait for the room to flush the shape before requesting a clean stop.
  query="SELECT count(*) FROM drawings WHERE name='Trip board' AND data LIKE '%rectangle%'"
  for attempt in {1..30}; do
    if [[ $(sql "$query") == 1 ]]; then break; fi
    sleep 1
  done
  [[ $(sql "$query") == 1 ]]
  if [[ $phase == install ]]; then
    umbrel apps.setSettings.mutate --appId "$app" \
      --environment '[{"name":"IMAGE_UPLOADS_PER_MINUTE","value":"20"}]' >/dev/null
    for attempt in {1..90}; do
      if [[ $(host docker exec "$web" printenv IMAGE_UPLOADS_PER_MINUTE 2>/dev/null || true) == 20 ]]; then break; fi
      sleep 2
    done
    ready "$web"
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    [[ $(host docker exec "$web" printenv IMAGE_UPLOADS_PER_MINUTE) == 20 ]]
  fi
done
echo "Verified Excaliself on $(uname -m)"
