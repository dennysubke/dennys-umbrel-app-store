#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Haben check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-haben
container=${app}_web_1
fixture="$RUNNER_TEMP/haben"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec haben-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec haben-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])7936([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-haben/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Haben'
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
jq -e '.requiresHttps and .port == 7936 and (.credentials.password | length >= 32)' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n haben-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
setup_code=$(jq -er '.credentials.password' "$fixture/details.json")
account_password=$(openssl rand -hex 20)
db() { host docker exec "${app}_db_1" psql -X -U haben -d haben -At -v ON_ERROR_STOP=1 -c "$1"; }
backup() { host docker exec "${app}_backup_1" "$@"; }
ready() {
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then
      return 0
    fi
    sleep 2
  done
  return 1
}
for phase in install restart; do
  ready
  for service in db web backup; do
    unit="${app}_${service}_1"
    image=$(host docker inspect -f '{{.Image}}' "$unit")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$unit" | jq -e '.[0] | .State.Running and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  done
  host docker inspect "$container" | jq -e --arg origin "https://$domain:7936" '.[0] |
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    (.NetworkSettings.Networks | keys == ["denny-haben_database","denny-haben_frontend"]) and
    any(.Config.Env[]; . == ("BETTER_AUTH_URL=" + $origin))' >/dev/null
  test "$(db "SELECT NOT (rolsuper OR rolcreaterole OR rolcreatedb OR has_database_privilege(rolname, current_database(), 'TEMP')) FROM pg_roles WHERE rolname='haben_app'")" = t
  printf '%s\n' "$password" "$setup_code" "$account_password" | python3 -u .github/tests/haben/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    host docker exec "$container" sh -ec 'echo fixture > /var/lib/haben/belege/ci-proof'
    backup backup.sh
    backup restore-check.sh
    test "$(db "SELECT count(DISTINCT kind) FROM backup_status WHERE ok")" = 2
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    test "$(backup restic dump latest /belege/ci-proof)" = fixture
    test "$(host docker exec "$container" cat /var/lib/haben/belege/ci-proof)" = fixture
  fi
done
echo "Verified Haben, restricted database access and encrypted backups on $arch"
