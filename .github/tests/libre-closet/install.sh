#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Libre Closet check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-libre-closet
container=${app}_web_1
fixture="$RUNNER_TEMP/libre-closet"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec libre-closet-host "$@"; }
umbrel() { timeout --kill-after=5s 840 docker exec libre-closet-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])18274([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-libre-closet/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Libre Closet'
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
jq -e '.requiresHttps and .port == 18274' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n libre-closet-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

for phase in install restart; do
  ready
  [[ $(web uname -m) == "$(uname -m)" ]]
  host docker inspect "$container" | jq -e '.[0] |
    .State.Running and (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length) == 0 and
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and .HostConfig.CapDrop == ["ALL"] and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    any(.Mounts[]; .Destination == "/app/data" and .RW) and
    (.NetworkSettings.Networks | keys == ["denny-libre-closet_frontend"])' >/dev/null
  printf '%s' "$password" | python3 .github/tests/libre-closet/browser.py "$domain" "$phase" "$fixture"
  web test -s /app/data/sqlite3.db
  web test ! -e /app/data/app.log
  host docker logs "$container" > "$fixture/web.log" 2>&1
  if grep -Eq 'closet-query-marker|closet-header-marker' "$fixture/web.log"; then
    echo 'Private request data found in application logs' >&2
    exit 1
  fi
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified Libre Closet on $(uname -m)"
