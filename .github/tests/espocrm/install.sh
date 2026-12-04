#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
app=denny-espocrm
export ESPO_TEST_STATE="$RUNNER_TEMP/espocrm"
fixture="$ESPO_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec espocrm-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name EspoCRM --password disposable-umbrel-test-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install EspoCRM'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -er '
  select(.requiresHttps and .port == 8936 and .credentials.username == "admin")
  | .credentials.password | select(length >= 8)' > "$ESPO_TEST_STATE/password"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export ESPO_ORIGIN="https://$domain:8936"
export NODE_EXTRA_CA_CERTS="$ESPO_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n espocrm-ci -i "$NODE_EXTRA_CA_CERTS"

check_services() {
  for attempt in {1..120}; do
    if curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "$ESPO_ORIGIN/" -o /dev/null 2>/dev/null &&
       host docker exec "${app}_daemon_1" test -s data/cache/application/cronLastRunTime.php; then break; fi
    sleep 2
  done
  host docker exec "${app}_daemon_1" test -s data/cache/application/cronLastRunTime.php
  for service in db web daemon websocket; do
    host docker inspect "${app}_${service}_1" | jq -e '.[0] | .State.Running and ((.HostConfig.PortBindings // {}) | length == 0)' >/dev/null
  done
  host docker exec "${app}_web_1" bin/command app-check
}
check_services
python3 .github/tests/espocrm/contact.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_services
python3 .github/tests/espocrm/contact.py reopen
