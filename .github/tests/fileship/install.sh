#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-fileship
export FILESHIP_TEST_STATE="$RUNNER_TEMP/fileship"
fixture="$FILESHIP_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec fileship-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Fileship --password disposable-fileship-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Fileship'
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
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8854 and .requiresHttps) |
  .credentials | select(.defaultUsername == "admin" and (.defaultPassword | test("^[0-9a-f]{32}$")))' > "$FILESHIP_TEST_STATE/credentials.json"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export FILESHIP_ORIGIN="https://$domain:8854"
export NODE_EXTRA_CA_CERTS="$FILESHIP_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n fileship-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

wait_ready() {
  for attempt in $(seq 1 90); do
    if curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "$FILESHIP_ORIGIN/api/healthz" 2>/dev/null |
        jq -e '.ready and .version == "6.8.1"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}

wait_ready
python3 .github/tests/fileship/sharing.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/fileship/sharing.py reopen
