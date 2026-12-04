#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-boxbox
web=denny-boxbox_web_1
host() { docker exec boxbox-host "$@"; }
umbrel() { host umbreld client "$@"; }
export BOXBOX_TEST_STATE="$RUNNER_TEMP/boxbox"
fixture="$BOXBOX_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name BoxBox --password disposable-boxbox-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install BoxBox'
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
umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app and .port == 8856 and .requiresHttps) |
  .credentials | select(.defaultUsername == "admin") | .defaultPassword | select(length == 64)' > "$BOXBOX_TEST_STATE/password"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export BOXBOX_TEST_ORIGIN="https://$domain:8856"
export NODE_EXTRA_CA_CERTS="$BOXBOX_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n boxbox-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

wait_ready() {
  for attempt in $(seq 1 90); do
    if curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 4 "$BOXBOX_TEST_ORIGIN/health" 2>/dev/null |
        jq -e '.status == "ok"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}

wait_ready
test "$(host docker exec "$web" id -u)" = 1000
python3 .github/tests/boxbox/files.py create
umbrel files.list.query --path /Home/Downloads/BoxBox | jq -e 'any(.. | objects; .name? == "field-notes.txt")' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/boxbox/files.py reopen

umbrel files.createDirectory.mutate --path /Home/BoxBox-collection >/dev/null
umbrel files.createDirectory.mutate --path /Home/BoxBox-collection/from-umbrel >/dev/null
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"files","sourcePath":"/Home/BoxBox-collection"}]' >/dev/null
# Saving settings schedules a container replacement. The old instance can still answer health requests.
for attempt in $(seq 1 60); do
  if host docker exec "$web" test -d /files/from-umbrel 2>/dev/null; then break; fi
  sleep 2
done
host docker exec "$web" test -d /files/from-umbrel || { echo "The selected folder did not appear in BoxBox." >&2; exit 1; }
wait_ready
python3 .github/tests/boxbox/files.py remap
umbrel files.list.query --path /Home/BoxBox-collection | jq -e 'any(.. | objects; .name? == "second-drive.txt")' >/dev/null
