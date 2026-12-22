#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "excalidash check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-excalidash
fixture="$RUNNER_TEMP/excalidash"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec excalidash-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec excalidash-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28407([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-excalidash/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install ExcaliDash'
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
       timeout 12 docker exec excalidash-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28407' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n excalidash-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

backend() { host docker exec "${app}_backend_1" "$@"; }

wait_for_service() {
  local container="${app}_${1}_1"
  for attempt in {1..75}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null || true) == healthy ]]; then
      return 0
    fi
    sleep 2
  done
  echo "$container did not become healthy" >&2
  return 1
}

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null
admin="Aa1!$(openssl rand -hex 18)"
echo "::add-mask::$admin"

for phase in install restart; do
  for service in backend web; do
    wait_for_service "$service"
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] |
      .State.Running and (.HostConfig.Privileged | not) and
      (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | keys == ["denny-excalidash_excalidash"]) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    test "$(host docker exec "$container" id -u)" != 0
  done
  backend sh -ec '
    test "$(id -u)" = 1001
    test -w /app/prisma
    test -s /app/prisma/dev.db
    test "$JWT_SECRET" != "$CSRF_SECRET"
    test "$JWT_SECRET" != "$API_KEY_HASH_PEPPER"
    test "${#API_KEY_HASH_PEPPER}" -ge 32
    test "$(cat /app/prisma/.jwt_secret)" = "$JWT_SECRET"
    test "$(cat /app/prisma/.csrf_secret)" = "$CSRF_SECRET"
  '
  test "$(backend printenv FRONTEND_URL)" = "https://$domain:28407"
  printf '%s\n' "$password" "$admin" | python3 -u .github/tests/excalidash/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    # Exercise the app settings on a populated database in the disposable VM.
    umbrel apps.setSettings.mutate --appId "$app" --appProxyAuthEnabled true \
      --environment '[{"name":"SNAPSHOT_RETENTION_DAYS","value":"7"},{"name":"BACKUP_SCHEDULE","value":"*/10 * * * * *"},{"name":"BACKUP_RETENTION_DAYS","value":"3"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  else
    backend sh -ec '
      test "$SNAPSHOT_RETENTION_DAYS" = 7
      test "$BACKUP_RETENTION_DAYS" = 3
      for i in $(seq 1 25); do
        for db in /app/prisma/backups/excalidash-sqlite-*.db; do
          if test -s "$db"; then
            node -e "const DB = require(\"better-sqlite3\"); const db = new DB(process.argv[1], {readonly:true}); if (!db.prepare(\"SELECT 1 FROM Drawing WHERE length(elements) > 2\").get()) process.exit(1)" "$db"
            exit 0
          fi
        done
        sleep 1
      done
      exit 1
    '
  fi
done
echo "Verified ExcaliDash and its SQLite backup on native $arch"
