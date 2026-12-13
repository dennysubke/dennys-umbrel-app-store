#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Mindwtr check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-mindwtr
fixture="$RUNNER_TEMP/mindwtr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec mindwtr-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Mindwtr'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-mindwtr-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8978' "$fixture/details.json" >/dev/null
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
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n mindwtr-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

origin="https://$domain:8978"
check_install() {
  local stage=$1 limit=$2 attempt service ready=no
  echo "Waiting for $stage on $(uname -m), attachment limit $limit bytes"
  for attempt in {1..60}; do
    if host docker inspect "${app}_web_1" "${app}_cloud_1" 2>/dev/null |
       jq -e --arg limit "$limit" 'length == 2 and all(.[]; .State.Health.Status == "healthy") and
         (.[1].Config.Env | index("MINDWTR_CLOUD_MAX_ATTACHMENT_BYTES=" + $limit) != null)' >/dev/null &&
       curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "$origin/health" |
       jq -e '.ok' >/dev/null; then ready=yes; break; fi
    sleep 2
  done
  if [[ $ready != yes ]]; then
    host docker inspect "${app}_web_1" "${app}_cloud_1" | jq '.[] | {
      name: .Name, status: .State.Health.Status,
      upload: [.Config.Env[] | select(startswith("MINDWTR_CLOUD_MAX_ATTACHMENT_BYTES="))]
    }'
    curl --noproxy '*' -sS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "$origin/health" \
      -o /dev/null -w 'Health endpoint HTTP %{http_code}\n'
    return 1
  fi
  host docker inspect "${app}_web_1" "${app}_cloud_1" | jq -e '
    all(.[]; (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
      (.HostConfig.PortBindings // {} | length == 0) and .HostConfig.CapDrop == ["ALL"]) and
    (.[0] | .Config.User == "101:101" and
      (.NetworkSettings.Networks | keys == ["denny-mindwtr_frontend", "denny-mindwtr_sync"]) and
      (.Config.Env | all(startswith("MINDWTR_CLOUD_AUTH_TOKENS=") | not))) and
    (.[1] | .Config.User == "1000:1000" and
      (.NetworkSettings.Networks | keys == ["denny-mindwtr_sync"]) and
      (.Mounts | any(.Destination == "/app/cloud_data" and .RW)))' >/dev/null
  host docker network inspect "${app}_sync" | jq -e '.[0].Internal' >/dev/null
  for service in web cloud; do
    [[ $(host docker exec "${app}_${service}_1" uname -m) == "$(uname -m)" ]]
  done
  printf '%s' "$password" | python3 .github/tests/mindwtr/browser.py "$domain" "$stage"
}

check_install install 50000000
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_install restart 50000000
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"MINDWTR_CLOUD_MAX_ATTACHMENT_BYTES","value":"5000000"}]' >/dev/null
check_install settings 5000000
echo "Verified Mindwtr on $(uname -m)"
