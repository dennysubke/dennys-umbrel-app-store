#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-initiative
export INITIATIVE_TEST_STATE="$RUNNER_TEMP/initiative"
fixture="$INITIATIVE_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec initiative-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Initiative --password disposable-initiative-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Initiative'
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
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 8179 and .requiresHttps)' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export INITIATIVE_ORIGIN="https://$domain:8179"
ca="$INITIATIVE_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
export NODE_EXTRA_CA_CERTS="$ca"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n initiative-umbrel-ci -i "$ca"

wait_ready() {
  for attempt in $(seq 1 150); do
    if curl --noproxy '*' -fsS --cacert "$ca" --max-time 5 "$INITIATIVE_ORIGIN/api/v1/readyz" 2>/dev/null |
        jq -e '.checks.database == "ok" and .checks.database_provisioning == "ok" and .checks.database_system == "ok"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}

wait_ready
python3 .github/tests/initiative/workspace.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/initiative/workspace.py reopen
