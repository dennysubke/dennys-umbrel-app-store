#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-librehold
export LIBREHOLD_TEST_STATE="$RUNNER_TEMP/librehold"
fixture="$LIBREHOLD_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec librehold-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name LibreHold --password disposable-librehold-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install LibreHold'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8954 and .requiresHttps) | .credentials | select(.defaultUsername == "admin" and (.defaultPassword | length >= 8))' > "$LIBREHOLD_TEST_STATE/credentials.json"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export LIBREHOLD_ORIGIN="https://$domain:8954"
ca="$LIBREHOLD_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
export NODE_EXTRA_CA_CERTS="$ca"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n librehold-umbrel-ci -i "$ca"

check_stack() {
  local part attempt
  for attempt in {1..100}; do
    if curl --noproxy '*' -fsS --max-time 5 --cacert "$ca" "$LIBREHOLD_ORIGIN/healthz" 2>/dev/null | grep -qx ok; then
      break
    fi
    sleep 3
  done
  curl --noproxy '*' -fsS --max-time 5 --cacert "$ca" "$LIBREHOLD_ORIGIN/healthz" | grep -qx ok
  for part in db valkey web; do
    host docker inspect "denny-librehold_${part}_1" | jq -e '.[0] |
      .State.Running and (.HostConfig.Privileged == false) and
      (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | keys | all(startswith("denny-librehold_")))' >/dev/null
  done
  host docker exec denny-librehold_web_1 /app/server healthcheck
  host docker exec denny-librehold_valkey_1 valkey-cli ping | grep -qx PONG
  host docker exec denny-librehold_db_1 psql -U librehold -d librehold -Atc 'SHOW data_directory' |
    grep -q '^/var/lib/postgresql/18/'
}

check_stack
python3 .github/tests/librehold/browser.py install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_stack
python3 .github/tests/librehold/browser.py restart
