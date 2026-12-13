#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Razzia check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-razzia
container=${app}_web_1
fixture="$RUNNER_TEMP/razzia"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec razzia-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Razzia'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-razzia-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8974' "$fixture/details.json" >/dev/null
password=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/details.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n razzia-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

origin="https://$domain:8974"
check_install() {
  local attempt
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "$origin/manager" >/dev/null; then
      break
    fi
    sleep 2
  done
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-razzia_quiz"]) and
    (.Mounts | any(.Destination == "/app/config" and .RW))' >/dev/null
  host docker network inspect "${app}_quiz" | jq -e '.[0].Internal' >/dev/null
  [[ $(web uname -m) == "$(uname -m)" ]]
  web sh -ec 'test "$(stat -c %u:%g /app/config)" = 1000:1000
    test -n "$MANAGER_PASSWORD" && test "${#JWT_SECRET}" -ge 32 && test "$JWT_SECRET" != "$MANAGER_PASSWORD"'
  printf '%s' "$password" | python3 .github/tests/razzia/browser.py "$origin" "$1"
}

check_install install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_install restart
echo "Verified Razzia on $(uname -m)"
