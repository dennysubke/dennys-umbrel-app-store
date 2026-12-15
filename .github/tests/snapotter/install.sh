#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "SnapOtter check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-snapotter
fixture="$RUNNER_TEMP/snapotter"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec snapotter-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec snapotter-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(1349)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-snapotter/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install SnapOtter'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..200}; do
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
jq -e '.requiresHttps and .port == 1349 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n snapotter-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  local container="${app}_$1_1"
  for attempt in {1..150}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].RestartCount > 3' >/dev/null; then
      echo "Service stopped repeatedly" >&2
      return 1
    fi
    sleep 2
  done
  return 1
}


check_app() {
  local service container arch image
  case $(uname -m) in
    x86_64) arch=amd64 ;;
    aarch64) arch=arm64 ;;
    *) exit 1 ;;
  esac

  for service in db redis web; do
    ready "$service"
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "${app}_web_1" | jq -e '.[0] |
    .HostConfig.CapDrop == ["ALL"] and .Config.User == "1000:1000" and
    any(.Mounts[]; .Destination == "/data" and .RW) and
    any(.Mounts[]; .Destination == "/tmp/workspace" and .RW)' >/dev/null
  host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
  for service in db redis; do
    host docker inspect "${app}_${service}_1" | jq -e '.[0].NetworkSettings.Networks | keys == ["denny-snapotter_backend"]' >/dev/null
  done
  test "$(host docker exec "${app}_db_1" psql -U snapotter -d snapotter -Atc "SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname='snapotter_app'")" = f
  host docker exec "${app}_redis_1" sh -ec 'unset REDISCLI_AUTH; redis-cli ping | grep -q NOAUTH'
  jq -er '.credentials.password | select(length >= 10)' "$fixture/details.json" |
    python3 -u .github/tests/snapotter/browser.py "$domain" "$1"
}

check_app install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_app restart
echo "Verified SnapOtter on $(uname -m)"
