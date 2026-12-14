#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Linkding check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-linkding
container=${app}_web_1
fixture="$RUNNER_TEMP/linkding"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec linkding-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec linkding-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])9095([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-linkding/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Linkding'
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
jq -e '.requiresHttps and .port == 9095 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n linkding-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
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

ready
host docker inspect "$container" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-linkding_frontend"]) and
  any(.Mounts[]; .Destination == "/etc/linkding/data" and .RW)' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web test -s data/db.sqlite3
web test -s data/secretkey.txt
web test -f data/.provisioned
web sh -ec 'command -v chromium && command -v single-file'
check_ui() {
  jq -er '.credentials.password | select(length >= 10)' "$fixture/details.json" |
    python3 .github/tests/linkding/browser.py "$domain" "$1"
}
check_ui install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check_ui restart
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"LD_ENABLE_SNAPSHOTS","value":"True"}]' >/dev/null
for attempt in {1..60}; do
  if web printenv LD_ENABLE_SNAPSHOTS 2>/dev/null | grep -Fxq True; then break; fi
  sleep 2
done
ready
check_ui snapshots
echo "Verified Linkding on $(uname -m)"
