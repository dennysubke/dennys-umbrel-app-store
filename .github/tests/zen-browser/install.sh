#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-zen-browser
container=${app}_browser_1
fixture="$RUNNER_TEMP/zen-browser"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec zen-host "$@"; }
umbrel() { host umbreld client "$@"; }
zen() { host docker exec "$container" "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Zen --password disposable-zen-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Zen Browser'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8491' >/dev/null
host docker inspect "$container" | jq -e '.[0].HostConfig | (.Privileged == false) and (.PortBindings | length == 0) and .ShmSize == 1073741824' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
origin="https://$domain:8491"
request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 10 -sS "$@"; }
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data '{"password":"disposable-zen-host"}' "https://$domain/trpc/user.login" -o /dev/null
ready() {
  for attempt in {1..90}; do
    if request -f -b "$fixture/cookies" "$origin/" -o "$fixture/page" 2>/dev/null && grep -Eiq '<title>(Selkies|Zen)' "$fixture/page"; then return; fi
    sleep 2
  done
  return 1
}
ready
[[ $(request -o /dev/null -w '%{http_code}' "$origin/") == 302 ]]
python3 .github/tests/zen-browser/stream.py "$domain" "$origin"
profile=$(zen find /config -name places.sqlite -type f -print -quit)
[[ -n $profile ]]
zen pgrep -u 1000 -f '^/opt/zen/zen' >/dev/null
zen /opt/zen/zen --version
host docker exec --user 1000:1000 "$container" sh -ec 'echo astronomy > "$(dirname "$1")/zen-profile-test"; echo notes > /config/Downloads/zen-test.txt' sh "$profile"
[[ $(host cat '/home/umbrel/umbrel/home/Downloads/Zen Browser/zen-test.txt') == notes ]]
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ $(zen cat "$(dirname "$profile")/zen-profile-test") == astronomy ]]
zen test -s "$profile"
[[ $(zen cat /config/Downloads/zen-test.txt) == notes ]]

umbrel files.createDirectory.mutate --path '/Home/Zen downloads' >/dev/null
umbrel files.createDirectory.mutate --path '/Home/Zen downloads/new-folder' >/dev/null
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"downloads","sourcePath":"/Home/Zen downloads"}]' >/dev/null
for attempt in {1..60}; do
  if zen test -d /config/Downloads/new-folder 2>/dev/null; then break; fi
  sleep 2
done
zen test -d /config/Downloads/new-folder
[[ $(host cat '/home/umbrel/umbrel/home/Downloads/Zen Browser/zen-test.txt') == notes ]]
