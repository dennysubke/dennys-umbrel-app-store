#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Scrob check failed at line %s\n" "$LINENO" >&2' ERR
umask 077

app=denny-scrob
fixture="$RUNNER_TEMP/scrob"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec scrob-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Scrob --password disposable-umbrel-fixture >/dev/null

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Scrob installation'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 7330' "$fixture/details.json" >/dev/null
setup_token=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/details.json")
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:7330"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
[[ $(host docker exec "${app}_web_1" printenv SERVER_URL) == "$origin" ]]

request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" --resolve "$domain:7330:127.0.0.1" \
    --max-time 30 --silent --show-error --fail "$@"
}
ready() {
  for attempt in {1..90}; do
    if request "$origin/api/proxy/auth/has-users" 2>/dev/null | jq -e 'has("has_users")' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
session() { request -b "$fixture/cookies" "$@"; }

ready
echo 'Checking the setup token and first administrator'
request -L "$origin/" -o "$fixture/launch.html"
grep -q 'name="setup_token"' "$fixture/launch.html" || grep -q 'href="/register"' "$fixture/launch.html"
request "$origin/register" -o "$fixture/register.html"
grep -q 'name="setup_token"' "$fixture/register.html"
register() {
  request -o /dev/null -c "$fixture/cookies" --data-urlencode "setup_token=$1" \
    --data 'username=scrob-user&email=scrob%40example.org&password=disposable-scrob-password&confirm_password=disposable-scrob-password' \
    "$origin/register"
}
register invalid-fixture-token
request "$origin/api/proxy/auth/has-users" | jq -e '.has_users == false' >/dev/null
register "$setup_token"
session "$origin/api/proxy/auth/me" | jq -e '.username == "scrob-user" and .is_admin' >/dev/null
session "$origin/api/proxy/auth/registration-status" | jq -e '.enabled == false and .setup_token_required == false' >/dev/null

echo 'Connecting to the official Jellyfin app and discovering its movie library'
umbrel apps.install.mutate --appId jellyfin
jellyfin() {
  local path=$1
  shift
  host docker exec jellyfin_server_1 curl --fail --silent --show-error --max-time 20 "$@" "http://127.0.0.1:8096$path"
}
for attempt in {1..90}; do
  if jellyfin /Startup/User >/dev/null 2>&1; then break; fi
  sleep 2
done
jellyfin /Startup/User --json '{"Name":"screening","Password":"disposable-jellyfin-password"}'
jellyfin /Startup/Complete -X POST
jelly_auth='MediaBrowser Client="Scrob CI", Device="Umbrel", DeviceId="scrob-umbrel-fixture", Version="1.0"'
jellyfin /Users/AuthenticateByName -H "Authorization: $jelly_auth" \
  --json '{"Username":"screening","Pw":"disposable-jellyfin-password"}' > "$fixture/jellyfin-session.json"
jelly_token=$(jq -er .AccessToken "$fixture/jellyfin-session.json")
jelly_user=$(jq -er .User.Id "$fixture/jellyfin-session.json")
host docker exec jellyfin_server_1 mkdir -p /downloads/Screenings
jellyfin '/Library/VirtualFolders?name=Screenings&collectionType=movies&paths=%2Fdownloads%2FScreenings&refreshLibrary=true' \
  -H "Authorization: $jelly_auth, Token=\"$jelly_token\"" --json '{}'
jelly_url=http://jellyfin_server_1:8096
jq -nc --arg url "$jelly_url" --arg token "$jelly_token" --arg user_id "$jelly_user" '{$url,$token,$user_id}' |
  session --json @- "$origin/api/proxy/auth/test-jellyfin" | jq -e '.status == "ok"' >/dev/null
connection=$(jq -nc --arg url "$jelly_url" --arg token "$jelly_token" --arg id "$jelly_user" \
  '{type:"jellyfin",name:"Umbrel Jellyfin",$url,$token,server_user_id:$id}' |
  session --json @- "$origin/api/proxy/auth/connections" | jq -er .id)
for attempt in {1..45}; do
  session "$origin/api/proxy/sync/connection/$connection/libraries" > "$fixture/libraries.json"
  if jq -e 'any(.libraries[]; .name == "Screenings" and .type == "movies")' "$fixture/libraries.json" >/dev/null; then break; fi
  sleep 2
done
jq -e 'any(.libraries[]; .name == "Screenings" and .type == "movies")' "$fixture/libraries.json" >/dev/null
host docker exec jellyfin_server_1 curl -fsS http://denny-scrob_web_1:7330/api/proxy/auth/has-users |
  jq -e '.has_users' >/dev/null

echo 'Receiving a playback event from a client outside the Umbrel login'
api_key=$(session "$origin/api/proxy/auth/me" | jq -er .api_key)
request -H "X-Api-Key: $api_key" --json \
  '{"method":"Player.OnStop","params":{"data":{"end":true}},"item":{"id":17,"type":"movie","title":"Umbrel test screening"},"position_seconds":90,"total_seconds":90}' \
  "$origin/api/proxy/webhooks/kodi" | jq -e '.status == "ok" and .event == "stop"' >/dev/null
history() {
  session "$origin/api/proxy/history" | jq -er '.results[] | select(.media.title == "Umbrel test screening" and .completed and .source == "kodi") | .media.id'
}
media_id=$(history)
list_id=$(session --json '{"name":"Friday screenings","privacy_level":"private"}' "$origin/api/proxy/lists" | jq -er .id)
session --json "$(jq -nc --argjson id "$media_id" '{media_id:$id,media_type:"movie"}')" "$origin/api/proxy/lists/$list_id/items" > /dev/null

host docker inspect "${app}_web_1" | jq -e '
  .[0] | (.HostConfig.PortBindings // {} | length == 0) and
    (.Mounts | any(.Destination == "/app/postgres/data" and .Type == "bind" and .RW)) and
    (.Mounts | any(.Destination == "/app/backend/data" and .Type == "bind" and .RW))' >/dev/null
[[ $(host docker exec "${app}_web_1" cat /app/postgres/data/PG_VERSION) == 17 ]]

echo 'Checking watch history, list contents and sign-in after a stop and start'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ $(history) == "$media_id" ]]
session "$origin/api/proxy/lists/$list_id" | jq -e --argjson id "$media_id" '
  .name == "Friday screenings" and .is_owner and any(.items[]; .media.id == $id)' >/dev/null
request -o /dev/null -c "$fixture/fresh-cookies" --data 'username=scrob-user&password=disposable-scrob-password' "$origin/login"
request -b "$fixture/fresh-cookies" "$origin/api/proxy/auth/me" | jq -e '.is_admin' >/dev/null
