#!/usr/bin/env bash
set -euo pipefail
umask 077
scenario=$1
architecture=$2
app=denny-joplin
fixture="$RUNNER_TEMP/joplin-store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec joplin-host "$@"; }
umbrel() { host umbreld client "$@"; }
commit_fixture() {
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
}

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Joplin --password disposable-joplin-host >/dev/null
git -C "$repo" init -q --initial-branch=main
cp umbrel-app-store.yml "$repo/"
if [[ $scenario == upgrade ]]; then
  # The original 3.0.1-beta image was published exclusively for amd64.
  git fetch -q --depth=1 origin 71b889b26437d9e7aac8de182b82737b37c45562
  git archive FETCH_HEAD "$app" | tar -x -C "$repo"
else
  cp -r "$app" "$repo/"
fi
commit_fixture 'Install Joplin'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0 >/dev/null
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"

mdns=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $mdns == *.local && $mdns != umbrel-2.local ]]
domain=$mdns
if [[ $scenario == upgrade ]]; then domain=umbrel-2.local; fi
request() {
  local path=$1
  shift
  curl --noproxy '*' --resolve "$domain:22300:127.0.0.1" --max-time 10 -fsS "$@" "http://$domain:22300/$path"
}
ready() {
  for attempt in {1..90}; do
    if request api/ping 2>/dev/null | jq -e '.status == "ok"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
login() {
  request api/sessions --json "$(jq -nc --arg pass "$1" '{email:"admin@localhost",password:$pass}')" | jq -e '{id,user_id} | select(.id and .user_id)'
}

# Use Joplin authentication on the disposable host, as a native sync client does.
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null
umbrel apps.setSettings.mutate --appId "$app" --appProxyAuthEnabled false >/dev/null
ready
session=$(login admin)
token=$(jq -er .id <<<"$session")
user=$(jq -er .user_id <<<"$session")
password=disposable-joplin-sync-password
request "api/users/$user" -X PATCH -H "X-API-AUTH: $token" \
  --json "$(jq -nc --arg pass "$password" '{password:$pass,current_password:"admin"}')" >/dev/null
token=$(login "$password" | jq -er .id)
note_id=aabbccddeeff00112233445566778899
note_path="api/items/root:/$note_id.md:/content"
cat > "$fixture/note.md" <<NOTE
Raspberry Pi sync test

A note saved before the service restart.

id: $note_id
created_time: 2026-01-01T10:00:00.000Z
updated_time: 2026-01-01T10:00:00.000Z
NOTE
# Joplin reads properties backwards starting at the final byte of a sync item.
printf %s 'type_: 1' >> "$fixture/note.md"
request "$note_path" -H "X-API-AUTH: $token" -X PUT -F "file=@$fixture/note.md" >/dev/null
request "$note_path" -H "X-API-AUTH: $token" | grep -Fx 'A note saved before the service restart.'

version=$(sed -n 's/^version: "\([^"]*\)"/\1/p' "$app/umbrel-app.yml")
if [[ $scenario == upgrade ]]; then
  umbrel apps.details.query --appId "$app" | jq -e '.version == "3.0.1"' >/dev/null
  cp -r "$app/." "$repo/$app/"
  commit_fixture 'Update Joplin'
  for attempt in {1..90}; do
    if umbrel apps.updates.query | jq -e --arg app "$app" --arg v "$version" \
        'any(.[]; .id == $app and .version == $v)' >/dev/null; then break; fi
    [[ $attempt -lt 90 ]] || { echo "Umbrel did not offer Joplin $version" >&2; exit 1; }
    sleep 5
  done
  umbrel apps.update.mutate --appId "$app"
  domain=$mdns
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi
ready
for service in server db; do
  image=$(host docker inspect -f '{{.Image}}' "${app}_${service}_1")
  [[ $(host docker image inspect -f '{{.Architecture}}' "$image") == "$architecture" ]]
done
[[ $(host docker exec "${app}_server_1" node -p "require('./package.json').version") == "$version" ]]
session=$(login "$password")
[[ $(jq -er .user_id <<<"$session") == "$user" ]]
token=$(jq -er .id <<<"$session")
request "$note_path" -H "X-API-AUTH: $token" | grep -Fx 'A note saved before the service restart.'
