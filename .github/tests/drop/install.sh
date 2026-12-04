#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-drop
version=$(awk -F'"' '/^version:/{print $2}' "$app/umbrel-app.yml")
export DROP_TEST_STATE="$RUNNER_TEMP/drop"
fixture="$DROP_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec drop-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Drop --password disposable-drop-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Drop'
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
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 8857 and .requiresHttps)' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export DROP_ORIGIN="https://$domain:8857"
export NODE_EXTRA_CA_CERTS="$DROP_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n drop-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

wait_ready() {
  for attempt in $(seq 1 150); do
    if curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "$DROP_ORIGIN/api/v1" 2>/dev/null |
        jq -e --arg origin "$DROP_ORIGIN" --arg version "v$version" '.appName == "Drop" and .version == $version and .external == $origin' >/dev/null &&
        [[ $(host docker inspect -f '{{.State.Health.Status}}' denny-drop_web_1) == healthy ]]; then return; fi
    sleep 2
  done
  return 1
}

wait_ready
host docker inspect denny-drop_web_1 | jq -e '.[0].Mounts | any(.Destination == "/library" and .RW == false)' >/dev/null
host docker logs denny-drop_web_1 2>&1 | grep -Eo 'https://[^ ]+/setup\?token=[0-9a-f-]+' | tail -1 > "$DROP_TEST_STATE/setup-url"
# Write through the Files user, as someone copying a game to the default folder would.
host setpriv --reuid=1000 --regid=1000 --clear-groups sh -ec '
  dir="/home/umbrel/umbrel/home/Downloads/Drop/Star Orchard/1.0"
  mkdir -p "$dir"; printf "#!/bin/sh\\nexit\\n" > "$dir/play.sh"; chmod 755 "$dir/play.sh"'
python3 .github/tests/drop/library.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/drop/library.py reopen
