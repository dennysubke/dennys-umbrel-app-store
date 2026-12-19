#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Mapforge check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-mapforge
fixture="$RUNNER_TEMP/mapforge"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec mapforge-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec mapforge-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])13043([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-mapforge/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Mapforge'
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
       timeout 12 docker exec mapforge-host umbreld client user.exists.query >/dev/null 2>&1; then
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
  tail -95 "$fixture/install.log" | sed -E 's/[a-fA-F0-9]{64,}/[redacted]/g' >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 13043' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n mapforge-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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

for phase in install restart; do
  for service in mongo redis web; do
    container="${app}_${service}_1"
    echo "Checking $container after $phase"
    ready "$container"
    [[ $(host docker exec "$container" uname -m) == "$(uname -m)" ]]
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.CapDrop | index("ALL") != null) and
      (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock") and
      all(.NetworkSettings.Networks | keys[]; startswith("denny-mapforge_"))' >/dev/null
  done
  # Older Umbrel path migrations rewrite /data/storage. Keep the host
  # directory distinct from Rails' internal path and check both ends.
  host docker inspect "${app}_web_1" | jq -e '.[0] | any(.Mounts[];
    .Destination == "/rails/storage" and (.Source | endswith("/data/uploads")) and .RW)' >/dev/null
  host docker exec "${app}_web_1" sh -ec '
    test "$(id -u)" = 1000 || { echo "Wrong web user"; exit 1; }
    test "$DEVELOPER_LOGIN_ENABLED" = false || { echo "Developer login enabled"; exit 1; }
    test "${#SECRET_KEY_BASE}" = 128 || { echo "Unexpected Rails key length ${#SECRET_KEY_BASE}"; exit 1; }
    test "${#DRAGONFLY_SECRET}" = 64 || { echo "Unexpected media key length ${#DRAGONFLY_SECRET}"; exit 1; }
    test -w /rails/storage || { echo "Storage not writable"; exit 1; }
    test -s /rails/public/mapforge-source.tar.gz
  '
  host docker exec "${app}_redis_1" sh -ec 'unset REDISCLI_AUTH; redis-cli ping 2>&1 | grep -q NOAUTH' ||
    { echo "Expected Redis to require authentication"; exit 1; }
  echo "Testing the app through Umbrel HTTPS after $phase"
  printf '%s' "$password" | python3 -u .github/tests/mapforge/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified Mapforge on $(uname -m)"
