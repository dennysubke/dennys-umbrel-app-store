#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-tutorloom
fixture="$RUNNER_TEMP/tutorloom-ci"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec tutorloom-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name TutorLoom --password disposable-tutorloom-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install TutorLoom'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8924 and .credentials.username == "admin@tutorloom.local" and (.credentials.password | length > 0)' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8924"
ca="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
request() { curl --noproxy '*' --cacert "$ca" --resolve "$domain:8924:127.0.0.1" --max-time 30 -sS "$@"; }
ready() {
  for attempt in {1..120}; do
    if request -f "$origin/admin/login/" -o /dev/null 2>/dev/null; then return; fi
    sleep 2
  done
  return 1
}
ready
request -f "$origin/org-admin/home" -o "$fixture/page"
grep -q '<title>TutorLoom</title>' "$fixture/page"
asset=$(grep -oE 'src="/assets/[^"]+\.js"' "$fixture/page" | head -1 | cut -d '"' -f2)
request -f "$origin$asset" -o "$fixture/bundle"
[[ -s $fixture/bundle ]]
request -f "$origin/static/admin/css/base.css" -o /dev/null
login() {
  jq -nc --arg email 'admin@tutorloom.local' --arg password "$1" '{email:$email,password:$password}' |
    request -f -H 'Content-Type: application/json' --data-binary @- "$origin/api/auth/login/"
}
initial=$(jq -er .credentials.password "$fixture/details.json")
login "$initial" > "$fixture/login"
org=$(jq -er '.user.organizations[] | select(.roles | index("org_admin")) | .org_id' "$fixture/login" | head -1)
bearer=$(jq -er .access "$fixture/login")
api() { request -f -H "Authorization: Bearer $bearer" "$@"; }
# Upload a real PNG as a course thumbnail and retrieve it through the public HTTPS portal.
printf '%s' 'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAGUlEQVR4nGPUr9jLQApgIkn1qIZRDUNKAwBzNgGER12QjAAAAABJRU5ErkJggg==' | base64 -d > "$fixture/cover.png"
courses="$origin/api/organizations/$org/courses/"
api -F 'title=Introduction to astronomy' -F "thumbnail=@$fixture/cover.png;type=image/png" "$courses" > "$fixture/course"
course=$(jq -er .id "$fixture/course")
cover=$(jq -er .thumbnail "$fixture/course")
[[ $cover == "$origin/media/"* ]]
request -f "$cover" -o "$fixture/download"
cmp "$fixture/cover.png" "$fixture/download"
[[ $(request -o /dev/null -w '%{http_code}' "${cover%%\?*}") == 404 ]]
request -f -H 'Range: bytes=0-7' "$cover" -o "$fixture/range"
head -c 8 "$fixture/cover.png" | cmp - "$fixture/range"
host docker exec denny-tutorloom_worker_1 celery -A lms_core inspect ping --timeout 8 > "$fixture/worker-ping"
grep -q pong "$fixture/worker-ping"

request -f -H 'Content-Type: application/json' --data '{"email":"admin@tutorloom.local"}' "$origin/api/auth/forgot-password/" -o /dev/null
host docker exec denny-tutorloom_api_1 python -c "from pathlib import Path; assert any('reset-password' in p.read_text() for p in Path('/app/outbox').glob('*.log'))"

changed='Ci-Course-Password-Changed-8924!'
jq -nc --arg old "$initial" --arg new "$changed" '{current_password:$old,new_password:$new,confirm_password:$new}' |
  api -H 'Content-Type: application/json' --data-binary @- "$origin/api/auth/change-password/" -o /dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
bearer=$(login "$changed" | jq -er .access)
api "$courses$course/" > "$fixture/persisted"
jq -e '.title == "Introduction to astronomy"' "$fixture/persisted" >/dev/null
request -f "$(jq -er .thumbnail "$fixture/persisted")" -o "$fixture/after-restart"
cmp "$fixture/cover.png" "$fixture/after-restart"
# An origin pasted with a final slash still produces usable public file links.
host docker exec -e FRONTEND_URL=https://school.example.org/ denny-tutorloom_api_1 python -c "import django; django.setup(); from django.core.files.storage import default_storage; assert default_storage.url('cover.png').startswith('https://school.example.org/media/cover.png?')"
