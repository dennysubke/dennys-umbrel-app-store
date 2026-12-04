#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "YarrTube check failed at line %s\n" "$LINENO" >&2' ERR
umask 077

app=denny-yarrtube
web=${app}_web_1
fixture="$RUNNER_TEMP/yarrtube"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec yarrtube-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name YarrTube --password disposable-yarrtube-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install YarrTube'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8935' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8935"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" \
    --resolve "$domain:443:127.0.0.1" --resolve "$domain:8935:127.0.0.1" \
    --max-time 20 -sS "$@"
}
client() { request -f -b "$fixture/cookies" -H "Origin: $origin" "$@"; }
api() { client -H 'Content-Type: application/json' "$@"; }
ready() {
  for attempt in {1..120}; do
    if client "$origin/api/version" 2>/dev/null | jq -e '.version == "v1.0.1"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data '{"password":"disposable-yarrtube-host"}' "https://$domain/trpc/user.login" -o /dev/null
ready

echo 'Checking startup without a YouTube key, HTTPS authentication and the release'
[[ -z $(host docker exec "$web" sh -c 'printf %s "${YOUTUBE_API_KEY:-}"') ]]
for path in / /status /api/categories /api/preferences; do
  [[ $(request -o /dev/null -w '%{http_code}' "$origin$path") == 302 ]]
done
api "$origin/api/version" | jq -e \
  '.version == "v1.0.1" and .commit.sha == "ee86d4c3c8bbe19e0a15dc602f9ab471c77c2b0e"' >/dev/null
client "$origin/" -o "$fixture/page"
grep -q '<title>Yarrtube</title>' "$fixture/page"
asset=$(python3 - "$fixture/page" <<'PY'
from html.parser import HTMLParser
from pathlib import Path
import sys

class Scripts(HTMLParser):
    def handle_starttag(self, tag, attrs):
        src = dict(attrs).get("src", "")
        if tag == "script" and src.startswith("/assets/") and src.endswith(".js"):
            print(src)

Scripts().feed(Path(sys.argv[1]).read_text())
PY
)
[[ $asset == /assets/*.js && $asset != *$'\n'* ]]
client "$origin$asset" -o "$fixture/app.js"
[[ -s $fixture/app.js ]]
client "$origin/settings/general" | grep -q '<title>Yarrtube</title>'
host docker inspect "$web" | jq -e '.[0] |
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-yarrtube_yarrtube"]) and
  (.Mounts | any(.Destination == "/config" and .RW) and any(.Destination == "/videos" and .RW))' >/dev/null
# Inspect the daemon inside its own PID namespace. Docker-in-Docker process
# listings can report host namespace IDs or a platform-dependent command name.
host docker exec --user 1000:1000 "$web" deno eval '
let found = false;
for (const process of Deno.readDirSync("/proc")) {
  if (!/^\d+$/.test(process.name)) continue;
  let command;
  try {
    command = Deno.readTextFileSync(`/proc/${process.name}/cmdline`).split("\0")[0];
  } catch { continue; }
  if (command.split("/").pop() !== "yarrtube") continue;
  const status = Deno.readTextFileSync(`/proc/${process.name}/status`);
  const uid = status.match(/^Uid:\s+(.+)$/m)?.[1].trim().split(/\s+/);
  const gid = status.match(/^Gid:\s+(.+)$/m)?.[1].trim().split(/\s+/);
  console.log(JSON.stringify({process: process.name, uid, gid}));
  if (!uid || !gid || ![...uid, ...gid].every(id => id === "1000")) {
    throw new Error("YarrTube must run with UID and GID 1000");
  }
  found = true;
}
if (!found) throw new Error("The running YarrTube daemon was not found");
'
host docker exec --user 1000:1000 "$web" sh -c 'test -w /config && test -w /videos'

echo 'Creating a category and changing preferences through the authenticated API'
api "$origin/api/categories" | jq -e '.categories == []' >/dev/null
api --data '{"name":"Umbrel media","color":"#14b8a6"}' "$origin/api/categories" > "$fixture/category"
category=$(jq -er 'select(.name == "Umbrel media" and .color == "#14b8a6") | .id' "$fixture/category")
[[ $(api -X PATCH --data '{"name":"Persistent library"}' -o /dev/null -w '%{http_code}' \
  "$origin/api/categories/$category") == 204 ]]
api -X PATCH --data '{"theme":"dark","categories_enabled":true,"home_show_quick_watches":false}' \
  "$origin/api/preferences" -o /dev/null
check_state() {
  api "$origin/api/categories" | jq -e --arg id "$category" \
    'any(.categories[]; .id == $id and .name == "Persistent library" and .color == "#14b8a6")' >/dev/null
  api "$origin/api/preferences" | jq -e \
    '.theme == "dark" and .categories_enabled and (.home_show_quick_watches == false)' >/dev/null
}
check_state

echo 'Creating a media fixture as the app user and seeking through HTTPS'
media=/home/umbrel/umbrel/home/Downloads/YarrTube
host test -d "$media/channels"
host test -d "$media/playlists"
make_video() {
  host docker exec --user 1000:1000 "$web" ffmpeg -v error -y \
    -f lavfi -i "color=c=$1:s=160x90:r=8" -t 1 -c:v mpeg4 -threads 1 /videos/umbrel-ci.mp4
}
check_video() {
  [[ $(request -H 'Range: bytes=0-63' -o /dev/null -w '%{http_code}' "$origin/media/umbrel-ci.mp4") == 302 ]]
  [[ $(client -H 'Range: bytes=0-63' -D "$fixture/range.headers" -o "$fixture/intro" \
    -w '%{http_code}' "$origin/media/umbrel-ci.mp4") == 206 ]]
  grep -Eiq '^content-range: bytes 0-63/[0-9]+' "$fixture/range.headers"
  head -c 64 "$1" | cmp - "$fixture/intro"
  client "$origin/media/umbrel-ci.mp4" -o "$fixture/served.mp4"
  cmp "$1" "$fixture/served.mp4"
}
make_video orange
host cat "$media/umbrel-ci.mp4" > "$fixture/original.mp4"
[[ $(host stat -c '%u:%g' "$media/umbrel-ci.mp4") == 1000:1000 ]]
check_video "$fixture/original.mp4"
umbrel files.list.query --path /Home/Downloads/YarrTube |
  jq -e 'any(.. | objects; .name? == "umbrel-ci.mp4")' >/dev/null

echo 'Checking SQLite migrations and persistence across a full app restart'
config_path=$(host docker inspect "$web" | jq -er \
  '.[0].Mounts[] | select(.Destination == "/config" and .Type == "bind") | .Source')
umbrel apps.stop.mutate --appId "$app"
# Umbrel 2 can place app storage outside the legacy app-data directory.
# Read the actual bind source from the host namespace after a clean stop.
mkdir -p "$fixture/config"
host tar -C "$config_path" -cf - . | tar -C "$fixture/config" -xf -
python3 - "$fixture/config/yarrtube.db" <<'PY'
import sqlite3
import sys

with sqlite3.connect(sys.argv[1]) as db:
    assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert db.execute("PRAGMA user_version").fetchone()[0] == 34
PY
umbrel apps.start.mutate --appId "$app"
ready
check_state
check_video "$fixture/original.mp4"

echo 'Saving a disposable YouTube key through Umbrel app settings'
# No YouTube request is made: this checks settings delivery, not a real account.
umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"YOUTUBE_API_KEY","value":"umbrel-ci-no-network-key"}]' >/dev/null
for attempt in {1..120}; do
  if [[ $(host docker exec "$web" printenv YOUTUBE_API_KEY 2>/dev/null || true) == umbrel-ci-no-network-key ]]; then break; fi
  sleep 2
done
[[ $(host docker exec "$web" printenv YOUTUBE_API_KEY) == umbrel-ci-no-network-key ]]
ready
check_state

echo 'Changing the video folder while preserving the original files'
umbrel files.createDirectory.mutate --path /Home/YarrTube-alternate >/dev/null
umbrel files.createDirectory.mutate --path /Home/YarrTube-alternate/folder-marker >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"videos","sourcePath":"/Home/YarrTube-alternate"}]' >/dev/null
for attempt in {1..120}; do
  if host docker exec "$web" test -d /videos/folder-marker 2>/dev/null; then break; fi
  sleep 2
done
host docker exec "$web" test -d /videos/folder-marker
ready
check_state
host cat "$media/umbrel-ci.mp4" | cmp - "$fixture/original.mp4"
[[ $(request -b "$fixture/cookies" -o /dev/null -w '%{http_code}' "$origin/media/umbrel-ci.mp4") == 404 ]]
make_video blue
host cat /home/umbrel/umbrel/home/YarrTube-alternate/umbrel-ci.mp4 > "$fixture/alternate.mp4"
check_video "$fixture/alternate.mp4"
umbrel files.list.query --path /Home/YarrTube-alternate |
  jq -e 'any(.. | objects; .name? == "umbrel-ci.mp4")' >/dev/null

umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"videos","sourcePath":"/Home/Downloads/YarrTube"}]' >/dev/null
for attempt in {1..120}; do
  if host docker exec "$web" sh -c 'test -f /videos/umbrel-ci.mp4 && test ! -d /videos/folder-marker' 2>/dev/null; then break; fi
  sleep 2
done
host docker exec "$web" sh -c 'test -f /videos/umbrel-ci.mp4 && test ! -d /videos/folder-marker'
ready
check_state
check_video "$fixture/original.mp4"
host cat /home/umbrel/umbrel/home/YarrTube-alternate/umbrel-ci.mp4 | cmp - "$fixture/alternate.mp4"
[[ $(host docker exec "$web" printenv YOUTUBE_API_KEY) == umbrel-ci-no-network-key ]]
[[ $(api -X DELETE -o /dev/null -w '%{http_code}' "$origin/api/categories/$category") == 204 ]]
api "$origin/api/categories" | jq -e '.categories == []' >/dev/null
echo 'YarrTube install, authentication, persistence, streaming and settings checks passed'
