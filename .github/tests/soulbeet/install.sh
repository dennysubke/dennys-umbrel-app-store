#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
app=denny-soulbeet
fixture="$RUNNER_TEMP/soulbeet"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec soulbeet-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Soulbeet --password disposable-umbrel-fixture >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Soulbeet installation'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId navidrome
# Keep an existing library file with different permissions across installation.
library=/home/umbrel/umbrel/home/Downloads/music
host touch "$library/existing-library-file.txt"
host chmod 0640 "$library/existing-library-file.txt"
ownership=$(host stat -c '%u:%g:%a' "$library/existing-library-file.txt")
umbrel apps.install.mutate --appId "$app"
[[ $(host stat -c '%u:%g:%a' "$library/existing-library-file.txt") == "$ownership" ]]
for service in navidrome_server_1 "${app}_web_1"; do
  host docker inspect "$service" | jq -e --arg lib "$library" '.[0].Mounts | any(.Destination == "/music" and .Source == $lib)' >/dev/null
done
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 9765 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null
password=$(jq -er '.credentials.password | select(length > 8)' "$fixture/details.json")
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() {
  curl --noproxy '*' -fsS --max-time 10 --cacert "$fixture/ca.crt" --resolve "$domain:9765:127.0.0.1" "https://$domain:9765$1"
}
ready() {
  for attempt in {1..90}; do
    if request /healthz 2>/dev/null | grep -q '^ok'; then return; fi
    sleep 2
  done
  return 1
}
check() {
  docker exec -i soulbeet-host docker exec -i -e "SOULBEET_TEST_PASSWORD=$password" "${app}_web_1" /usr/bin/python3 - "$1" < .github/tests/soulbeet/verify.py
}
ready
request / > "$fixture/index.html"
grep -qi 'soulbeet' "$fixture/index.html"
host docker inspect "${app}_slskd_1" | jq -e '.[0].HostConfig.PortBindings | keys == ["50379/tcp"]' >/dev/null
check first
host test -d /home/umbrel/umbrel/home/Downloads/music/Soulbeet/admin
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check restarted
