#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Spug check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-spug
container=${app}_web_1
fixture="$RUNNER_TEMP/spug"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec spug-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec spug-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18288([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-spug/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Spug'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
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
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18288 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n spug-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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

for phase in install restart; do
  check_service db
  check_service web
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  host docker inspect "${app}_db_1" | jq -e '.[0] |
    (.NetworkSettings.Networks | keys == ["denny-spug_backend"]) and
    any(.Mounts[]; .Destination == "/var/lib/mysql" and .RW)' >/dev/null
  host docker inspect "$container" | jq -e '.[0] |
    (.NetworkSettings.Networks | keys == ["denny-spug_backend","denny-spug_frontend"]) and
    any(.Mounts[]; .Destination == "/data" and .RW)' >/dev/null
  host docker exec "$container" test ! -f /data/spug/spug_api/db.sqlite3
  host docker exec "$container" supervisorctl -c /etc/supervisord.conf status | awk '
    $2 == "RUNNING" {n++} END {exit (n != 7)}'
  host docker exec "$container" sha256sum /data/spug/spug_api/spug/overrides.py > "$fixture/$phase.sha"
  { printf '%s\n' "$password"
    jq -er '.credentials.password | select(length >= 10)' "$fixture/details.json"
  } | python3 -u .github/tests/spug/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
cmp "$fixture/install.sha" "$fixture/restart.sha"
echo "Verified Spug with MariaDB and persistent settings on $arch"
