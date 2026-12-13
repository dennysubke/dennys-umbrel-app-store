#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Nightingale check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-nightingale
container=${app}_web_1
fixture="$RUNNER_TEMP/nightingale"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec nightingale-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Nightingale'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-nightingale-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 17000 and .credentials.username == "root"' "$fixture/details.json" >/dev/null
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
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n nightingale-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e --arg limit "$1" '.[0] |
        .State.Health.Status == "healthy" and
        (.Config.Env | index("METRIC_RETENTION=" + $limit) != null)' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
ready 15d
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-nightingale_monitoring"]) and
  (.Config.Env | all(startswith("INITIAL_PASSWORD=") | not))' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web /app/n9e -version | grep -q '^v9\.4\.0-'
web sh -ec 'test "$(stat -c %a /state)" = 700 && test -s /state/main/n9e.db && test -d /state/main/tsdb'
host docker inspect "${app}_setup_1" | jq -e '.[0] | .HostConfig.NetworkMode == "none" and .State.ExitCode == 0' >/dev/null
host docker exec "${app}_collector_1" /usr/bin/categraf -version 2>&1 | grep -q 'v0\.5\.26'
printf '%s' "$password" | python3 .github/tests/nightingale/browser.py "$domain" install

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready 15d
printf '%s' "$password" | python3 .github/tests/nightingale/browser.py "$domain" restart

umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"METRIC_RETENTION","value":"7d"}]' >/dev/null
ready 7d
host docker logs "$container" 2>&1 | grep -F 'retention: 7d'
host docker inspect "${app}_collector_1" | jq -e '.[0].State.Running' >/dev/null
echo "Verified Nightingale on $(uname -m)"
