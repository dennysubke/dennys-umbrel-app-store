#!/usr/bin/env bash
set -euo pipefail

app=denny-grimmory
host() { docker exec grimmory-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Grimmory --password disposable-grimmory-host >/dev/null

fixture="$RUNNER_TEMP/grimmory-store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
cp umbrel-app-store.yml "$repo/"
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  # On a pull request, the merge commit's first parent is the store before the update.
  git archive HEAD^1 -- "$app" | tar -xf - -C "$repo"
else
  cp -r "$app" "$repo/"
fi
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Grimmory'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in $(seq 1 30); do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
store_url=$(cat "$fixture/url")
umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
umbrel apps.install.mutate --appId "$app"
check_install() {
  local version
  version=$(sed -n 's/^version: "\(.*\)"$/\1/p' "$repo/$app/umbrel-app.yml")
  echo "Checking Grimmory $version on $(uname -m)"
  umbrel apps.list.query | jq -e --arg app "$app" --arg version "$version" \
    'any(.[]; .id == $app and .version == $version and .port == 6067 and .requiresHttps)' >/dev/null
}
check_install

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
ca="$RUNNER_TEMP/grimmory-ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
export GRIMMORY_ORIGIN="https://$domain:6067"
export NODE_EXTRA_CA_CERTS="$ca"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n grimmory-umbrel-ci -i "$ca"

wait_ready() {
  for attempt in $(seq 1 120); do
    if curl --cacert "$ca" -fsS --max-time 4 "$GRIMMORY_ORIGIN/api/v1/healthcheck" >/dev/null 2>&1; then return 0; fi
    sleep 2
  done
  return 1
}

wait_ready
python3 .github/tests/grimmory/library.py fixtures
media=/home/umbrel/umbrel/home/Downloads/Grimmory
for entry in Books/lantern.epub BookDrop/almanac.epub; do
  host test -d "$media/${entry%/*}"
  docker exec -i --user 1000:1000 grimmory-host sh -c 'cat > "$1"' sh "$media/$entry" < "$RUNNER_TEMP/${entry##*/}"
done
umbrel files.list.query --path /Home/Downloads/Grimmory/Books | jq -e 'any(.. | objects; .name? == "lantern.epub")' >/dev/null
python3 .github/tests/grimmory/library.py create
if [[ ${SCENARIO:-fresh} == upgrade ]]; then
  git -C "$repo" rm -qr -- "$app"
  cp -r "$app" "$repo/"
  git -C "$repo" add "$app"
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Update Grimmory' --allow-empty
  # Refresh the disposable store immediately instead of waiting for its polling interval.
  umbrel appStore.removeRepository.mutate --url "$store_url" >/dev/null
  umbrel appStore.addRepository.mutate --url "$store_url" >/dev/null
  umbrel apps.update.mutate --appId "$app"
  check_install
  wait_ready
  python3 .github/tests/grimmory/library.py upgraded
fi
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/grimmory/library.py reopen
