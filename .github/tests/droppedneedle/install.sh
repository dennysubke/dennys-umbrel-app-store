#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

app=denny-droppedneedle
fixture="$RUNNER_TEMP/droppedneedle"
repo="$fixture/repositories/umbrel-apps.git"
check=.github/tests/droppedneedle/listen.py
host() { docker exec needle-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name DroppedNeedle --password disposable-needle-owner >/dev/null

mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install DroppedNeedle'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8688' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
export SSL_CERT_FILE="$fixture/ca.crt" NEEDLE_ORIGIN="https://$domain:8688" NEEDLE_FIXTURE="$fixture"
export NEEDLE_DASHBOARD="https://$domain"

media=/home/umbrel/umbrel/home/Downloads/DroppedNeedle
host test -d "$media/complete"
python3 "$check" fixture
docker exec -i --user 1000:1000 needle-host sh -c 'cat > "$1"' sh "$media/music/Harbor Signal.wav" < "$fixture/track.wav"
python3 "$check" create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
python3 "$check" reopen

umbrel files.createDirectory.mutate --path /Home/NeedleArchive >/dev/null
host setpriv --reuid=1000 --regid=1000 --clear-groups touch /home/umbrel/umbrel/home/NeedleArchive/selected
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"umbrel-downloads:DroppedNeedle","sourcePath":"/Home/NeedleArchive"}]' >/dev/null
for attempt in {1..60}; do
  if host docker exec "${app}_web_1" test -f /data/selected 2>/dev/null; then break; fi
  sleep 2
done
host docker exec "${app}_web_1" test -f /data/selected
host docker inspect "${app}_web_1" | jq -e '.[0] | (.Mounts | any(.Destination == "/data" and .RW)) and (.NetworkSettings.Networks | length == 1)' >/dev/null
