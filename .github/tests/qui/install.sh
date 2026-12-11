#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "qui check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-qui
web=${app}_web_1
fixture="$RUNNER_TEMP/qui"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec qui-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install qui from the community store'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password 'disposable-umbrel-fixture' >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 7476 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null
password=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/details.json")
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:7476"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" --resolve "$domain:7476:127.0.0.1" \
    --max-time 20 -fsS -H "Origin: $origin" -H 'X-Requested-With: XMLHttpRequest' "$@"
}
api() { request -b "$fixture/qui.cookies" "$@"; }
ready() {
  for attempt in {1..60}; do
    if request "$origin/healthz/readiness" 2>/dev/null | jq -e '.status == "ready"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
login() {
  jq -nc --arg pwd "$1" '{username:"admin",password:$pwd}' |
    request -c "$fixture/qui.cookies" --json @- "$origin/api/auth/login" | jq -e '.user.username == "admin"' >/dev/null
}
ready
request "$origin/api/auth/check-setup" | jq -e '.setupRequired == false' >/dev/null
login "$password"
host docker exec "$web" qui --version
host docker inspect "$web" | jq -e '.[0] | .Config.User == "1000:1000" and (.HostConfig.PortBindings // {} | length == 0) and (.Mounts | all(.Destination != "/downloads"))' >/dev/null

umbrel apps.install.mutate --appId qbittorrent
id=$(api --json '{"name":"Umbrel","host":"http://qbittorrent_server_1:8080","username":"admin","password":"adminadmin"}' "$origin/api/instances" | jq -er .id)
instance="$origin/api/instances/$id"
for attempt in {1..60}; do
  if api --json '{}' "$instance/test" | jq -e .connected >/dev/null; then break; fi
  sleep 2
done
api --json '{}' "$instance/test" | jq -e .connected >/dev/null
api --json '{"name":"Field maps","savePath":"/downloads/maps"}' "$instance/categories" >/dev/null
# The category list is refreshed asynchronously after qBittorrent accepts the write.
for attempt in {1..30}; do
  if api "$instance/categories" | jq -e 'has("Field maps")' >/dev/null; then break; fi
  sleep 2
done
api "$instance/categories" | jq -e 'has("Field maps")' >/dev/null

# A password changed in qui and the saved instance must survive the next start.
new_password='changed-qui-fixture-password'
jq -nc --arg old "$password" --arg new "$new_password" '{currentPassword:$old,newPassword:$new}' |
  api -X PUT --json @- "$origin/api/auth/change-password" >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
login "$new_password"
api "$origin/api/instances" | jq -e --argjson id "$id" 'any(.[]; .id == $id and .name == "Umbrel")' >/dev/null
api --json '{}' "$instance/test" | jq -e .connected >/dev/null

umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"downloads","sourcePath":"/Home/Downloads"}]' >/dev/null
host docker exec qbittorrent_server_1 sh -c 'echo selected > /downloads/qui-ci-check.txt'
for attempt in {1..60}; do
  if host docker exec "$web" test -f /downloads/qui-ci-check.txt 2>/dev/null; then break; fi
  sleep 2
done
[[ $(host docker exec "$web" cat /downloads/qui-ci-check.txt) == selected ]]
