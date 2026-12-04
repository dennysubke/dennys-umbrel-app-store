#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Narratarr check failed at line %s\n" "$LINENO" >&2' ERR
umask 077

app=denny-narratarr
fixture="$RUNNER_TEMP/narratarr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec narratarr-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Narratarr --password disposable-narratarr-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Narratarr'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8485 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null
password=$(jq -er '.credentials.password | select(length > 8)' "$fixture/details.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8485"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" --resolve "$domain:8485:127.0.0.1" \
    --max-time 15 -sS "$@"
}
ready() {
  for attempt in {1..90}; do
    if request -f "$origin/api/health" 2>/dev/null | jq -e '.ok == true' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
api() {
  request -f -b "$fixture/cookies" -H 'Content-Type: application/json' "$@"
}
login() {
  jq -nc --arg password "$1" '{username:"admin", $password}' |
    request -f -c "$fixture/cookies" -H 'Content-Type: application/json' --data-binary @- "$origin/api/auth/login" |
    jq -e '.user.role == "admin"' >/dev/null
}

ready
echo 'Checking the launch page and the generated admin login'
request -f "$origin/" -o "$fixture/page"
grep -q '<title>Narratarr</title>' "$fixture/page"
request -f "$origin/static/app.js" -o "$fixture/app.js"
[[ -s $fixture/app.js ]]
[[ $(request -o /dev/null -w '%{http_code}' "$origin/api/library") == 401 ]]
login "$password"

# Put a book into the same shared input folder that the user sees in Umbrel Files.
echo 'Checking the shared folders and importing the sample audiobook'
downloads=/home/umbrel/umbrel/home/Downloads
source="$downloads/narratarr-incoming/Harbor Press/Low Tide"
host test -d "$downloads/audiobooks"
host setpriv --reuid=1000 --regid=1000 --clear-groups mkdir -p "$source"
python3 - "$fixture/chapter.wav" <<'PY'
import math, struct, sys, wave
with wave.open(sys.argv[1], "wb") as clip:
    clip.setparams((1, 2, 8000, 0, "NONE", ""))
    clip.writeframes(b"".join(struct.pack("<h", round(4096 * math.sin(i * 2 * math.pi * 220 / 8000))) for i in range(32000)))
PY
for chapter in 'Chapter 1.wav' 'Chapter 2.wav'; do
  docker exec -i --user 1000:1000 narratarr-host sh -c 'cat > "$1"' sh "$source/$chapter" < "$fixture/chapter.wav"
done
host docker inspect ${app}_web_1 | jq -e '.[0].Mounts | any(.Destination == "/downloads" and (.RW == false)) and any(.Destination == "/audiobooks" and .RW)' >/dev/null
api --data '{"folder":"/downloads"}' "$origin/api/import/scan" > "$fixture/scan"
jq -e 'any(.books[]; .title == "Low Tide" and .author == "Harbor Press")' "$fixture/scan" >/dev/null
jq '{folder,mode:"copy",books:[.books[] | {path}]}' "$fixture/scan" |
  api --data-binary @- "$origin/api/import" | jq -e '.added == 1' >/dev/null
for attempt in {1..60}; do
  api "$origin/api/library" > "$fixture/library"
  if jq -e 'any(.[]; .status == "completed")' "$fixture/library" >/dev/null; then break; fi
  sleep 2
done
book=$(jq -er '.[] | select(.title == "Low Tide" and .status == "completed" and (.path | startswith("/audiobooks/"))) | .id' "$fixture/library")
host test -s "$source/Chapter 1.wav"
echo 'Checking chapter information, streaming and per-listener progress'
api "$origin/api/library/$book/media" | jq -e '.duration == 8 and [.chapters[].start] == [0,4]' >/dev/null
[[ $(api -H 'Range: bytes=0-63' -o "$fixture/intro" -w '%{http_code}' "$origin/api/library/$book/stream/1") == 206 ]]
head -c 64 "$fixture/chapter.wav" | cmp - "$fixture/intro"
api -X PUT --data '{"position":5.5,"duration":8}' "$origin/api/library/$book/progress" | jq -e .ok >/dev/null
listener='{"username":"reader","password":"disposable-listener-password","role":"listener"}'
api --data "$listener" "$origin/api/users" | jq -e '.role == "listener"' >/dev/null
request -f -c "$fixture/listener-cookies" -H 'Content-Type: application/json' --data "$listener" \
  "$origin/api/auth/login" | jq -e '.user.role == "listener"' >/dev/null
request -f -b "$fixture/listener-cookies" "$origin/api/library" |
  jq -e --argjson book "$book" 'any(.[]; .id == $book and .listen_position == 0)' >/dev/null

changed=disposable-changed-narratarr-password
echo 'Changing the password and restarting the app through Umbrel'
jq -nc --arg current "$password" --arg password "$changed" '{$current,$password}' |
  api -X PUT --data-binary @- "$origin/api/auth/password" | jq -e '.user.username == "admin"' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
login "$changed"
api "$origin/api/library" | jq -e --argjson book "$book" 'any(.[]; .id == $book and .listen_position == 5.5)' >/dev/null
api -o "$fixture/restored.wav" "$origin/api/library/$book/stream/1"
cmp "$fixture/chapter.wav" "$fixture/restored.wav"
