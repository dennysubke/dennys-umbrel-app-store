#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenList check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-openlist
web=${app}_web_1
fixture="$RUNNER_TEMP/openlist"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec openlist-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenList from the community store'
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
jq -e '.requiresHttps and .port == 5244 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null
password=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/details.json")
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:5244"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" --resolve "$domain:5244:127.0.0.1" \
    --max-time 20 -fsS -H "Origin: $origin" -H 'X-Requested-With: XMLHttpRequest' "$@"
}
ready() {
  for attempt in {1..60}; do
    if request "$origin/api/public/init_status" 2>/dev/null | jq -e '.data.initialized == true' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
login() {
  jq -nc --arg pwd "$1" '{username:"admin",password:$pwd}' |
    request --json @- "$origin/api/auth/login" | jq -er 'select(.code == 200) | .data.token | select(length > 0)'
}
api() { request -H "Authorization: $token" "$@"; }
ready
host docker inspect "$web" | jq -e '.[0] | .Config.User == "1000:1000" and
  (.HostConfig.PortBindings // {} | length == 0) and
  (.Config.Env | all(startswith("INITIAL_PASSWORD=") | not)) and
  (.Mounts | all(.Destination != "/umbrel"))' >/dev/null
[[ "$(host docker exec "$web" uname -m)" == "$(uname -m)" ]]
for part in setup web; do
  host docker logs "${app}_${part}_1" >"$fixture/$part.log" 2>&1
  if grep -Fq "$password" "$fixture/$part.log"; then echo 'Credentials leaked to logs' >&2; exit 1; fi
done
request --json '{"path":"/Local"}' "$origin/api/fs/list" | jq -e '.code == 401' >/dev/null
token=$(login "$password")
api --json '{"path":"/"}' "$origin/api/fs/list" | jq -e 'any(.data.content[]; .name == "Local")' >/dev/null
api -X PUT -H 'File-Path: /Local/example.txt' --data-binary 'Uploaded from Umbrel' "$origin/api/fs/put" |
  jq -e '.code == 200' >/dev/null
request -u "admin:$password" -X PROPFIND -H 'Depth: 1' "$origin/dav/Local/" -o "$fixture/dav.xml"
grep -q 'example.txt' "$fixture/dav.xml"
[[ "$(request -u "admin:$password" "$origin/dav/Local/example.txt")" == 'Uploaded from Umbrel' ]]

new_password='changed-in-openlist-5244'
jq -nc --arg pwd "$new_password" '{username:"admin",password:$pwd}' |
  api --json @- "$origin/api/me/update" | jq -e '.code == 200' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
token=$(login "$new_password")
api "$origin/api/admin/storage/list" | jq -e '.data.total == 1' >/dev/null
[[ "$(request -u "admin:$new_password" "$origin/dav/Local/example.txt")" == 'Uploaded from Umbrel' ]]

umbrel files.createDirectory.mutate --path /Home/OpenList-test >/dev/null
umbrel files.createDirectory.mutate --path /Home/OpenList-test/from-umbrel >/dev/null
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"files","sourcePath":"/Home/OpenList-test"}]' >/dev/null
# Umbrel schedules a container replacement. The previous container can still answer /ping.
for attempt in {1..60}; do
  if host docker exec "$web" test -d /umbrel/from-umbrel 2>/dev/null; then break; fi
  sleep 2
done
host docker exec "$web" test -d /umbrel/from-umbrel
ready
token=$(login "$new_password")
host docker inspect "$web" | jq -e '.[0].Mounts | any(.Destination == "/umbrel" and .RW)' >/dev/null
jq -nc '{driver:"Local",mount_path:"/Umbrel",addition:({root_folder_path:"/umbrel"}|tojson)}' |
  api --json @- "$origin/api/admin/storage/create" | jq -e '.code == 200' >/dev/null
api --json '{"path":"/Umbrel"}' "$origin/api/fs/list" | jq -e 'any(.data.content[]; .name == "from-umbrel")' >/dev/null
api -X PUT -H 'File-Path: /Umbrel/selected.txt' --data-binary 'Selected folder' "$origin/api/fs/put" |
  jq -e '.code == 200' >/dev/null
[[ "$(host docker exec "$web" cat /umbrel/selected.txt)" == 'Selected folder' ]]
umbrel files.list.query --path /Home/OpenList-test | jq -e 'any(.. | objects; .name? == "selected.txt")' >/dev/null
echo "OpenList verified on $(uname -m)"
