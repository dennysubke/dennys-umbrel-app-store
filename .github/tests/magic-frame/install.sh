#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Magic Frame check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-magic-frame
fixture="$RUNNER_TEMP/magic-frame"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec magic-frame-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec magic-frame-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(8841)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-magic-frame/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Magic Frame'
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
jq -e '.requiresHttps and .port == 8841' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n magic-frame-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  local container="${app}_$1_1"
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].RestartCount > 3' >/dev/null; then
      echo "Web service stopped repeatedly" >&2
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

  for service in db web; do
    ready "$service"
    container="${app}_${service}_1"
    host docker inspect "$container" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "${app}_web_1" | jq -e '.[0] |
    .HostConfig.ReadonlyRootfs and .HostConfig.CapDrop == ["ALL"] and .Config.User == "1000:1000" and
    any(.Mounts[]; .Destination == "/app/wallpapers" and .RW) and
    any(.Mounts[]; .Destination == "/app/configs" and .RW)' >/dev/null
  host docker inspect "${app}_db_1" | jq -e '.[0].NetworkSettings.Networks | keys == ["denny-magic-frame_database"]' >/dev/null
  test "$(host docker exec "${app}_db_1" psql -U postgres -d magicdashboard -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='magicframe'")" = f
  printf '%s' "$password" | python3 -u .github/tests/magic-frame/browser.py "$domain" "$1" "$fixture"
}

check_app install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_app restart
echo "Verified Magic Frame on $(uname -m)"
