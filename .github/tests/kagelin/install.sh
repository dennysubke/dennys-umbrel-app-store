#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Kagelin check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-kagelin
container=${app}_web_1
fixture="$RUNNER_TEMP/kagelin"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec kagelin-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Kagelin'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-kagelin-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8967' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n kagelin-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

ready
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-kagelin_planner"]) and
  (.Config.Env | index("KAGELIN_TRUST_PROXY=true") != null) and
  (.Config.Env | index("KAGELIN_WEBDAV_ALLOW_PRIVATE_IPS=false") != null) and
  any(.Mounts[]; .Destination == "/data" and .RW and (.Source | endswith("/data/kagelin")))' >/dev/null
[[ $(web node -p 'require("node:os").machine()') == "$(uname -m)" ]]
web node -e 'const fs = require("node:fs");
  if (!fs.statSync("/data/kagelin.db").size || (fs.statSync("/data/secrets.json").mode & 0o077)) process.exit(1)'
python3 .github/tests/kagelin/browser.py "$domain" install

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
python3 .github/tests/kagelin/browser.py "$domain" restart
echo "Verified Kagelin on $(uname -m)"
