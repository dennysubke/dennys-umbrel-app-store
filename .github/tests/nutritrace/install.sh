#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "NutriTrace check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-nutritrace
fixture="$RUNNER_TEMP/nutritrace"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec nutritrace-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install NutriTrace'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-nutritrace-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8981 and .appProxyAuth.enabled' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n nutritrace-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

web="${app}_web_1"
check_install() {
  local stage=$1 level=$2 attempt ready=no
  for attempt in {1..75}; do
    if host docker inspect "$web" 2>/dev/null |
      jq -e --arg level "$level" '.[0] | .State.Health.Status == "healthy" and
        (.Config.Env | index("LOG_LEVEL=" + $level) != null)' >/dev/null; then
      ready=yes
      break
    fi
    sleep 2
  done
  [[ $ready == yes ]]
  host docker inspect "$web" | jq -e --arg origin "https://$domain:8981" '.[0] |
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    (.HostConfig.Privileged | not) and .HostConfig.CapDrop == ["ALL"] and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-nutritrace_nutrition"]) and
    (.Config.Env | index("PUBLIC_URL=" + $origin) != null) and
    ([.Mounts[] | select(.RW and (.Destination | startswith("/data/"))) | .Destination] |
      sort == ["/data/backups", "/data/db", "/data/uploads"])' >/dev/null
  [[ $(host docker exec "$web" uname -m) == "$(uname -m)" ]]
  [[ $(host docker exec "$web" node -p "require('./package.json').version") == $(awk -F '"' '/^version:/ {print $2}' "$app/umbrel-app.yml") ]]
  host docker exec "$web" node -e '
    const {JWT_SECRET: a, TOKEN_ENC_KEY: b} = process.env
    if (!a || !b || a.length < 32 || b.length < 32 || a === b) process.exit(1)'
  python3 .github/tests/nutritrace/browser.py "$domain" "$stage"
}

check_install install warn
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_install restart warn
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"LOG_LEVEL","value":"error"}]' >/dev/null
check_install settings error
echo "Verified NutriTrace on $(uname -m)"
