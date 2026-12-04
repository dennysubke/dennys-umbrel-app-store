#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-doory
state="$RUNNER_TEMP/doory"
fixture="$state/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec doory-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Doory --password disposable-doory-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Doory'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in $(seq 1 30); do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e '.[] | select(.id == "denny-doory" and .port == 8851 and .requiresHttps) |
  .credentials | select(.defaultUsername == "admin@doory.local" and (.defaultPassword | length) > 0)' > "$state/credentials.json"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export DOORY_ORIGIN="https://$domain:8851"
export NODE_EXTRA_CA_CERTS="$state/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n doory-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

wait_ready() {
  for attempt in $(seq 1 90); do
    if curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 4 "$DOORY_ORIGIN/api/v1/health/" 2>/dev/null | jq -e '.status == "ok"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
wait_ready
python3 .github/tests/doory/design.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/doory/design.py reopen
