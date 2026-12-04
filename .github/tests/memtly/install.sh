#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-memtly
export MEMTLY_TEST_STATE="$RUNNER_TEMP/memtly"
fixture="$MEMTLY_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec memtly-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Memtly --password disposable-memtly-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Memtly'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 4877 and .requiresHttps) | .credentials | select(.defaultUsername == "admin" and (.defaultPassword | length >= 8))' > "$MEMTLY_TEST_STATE/credentials.json"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export MEMTLY_TEST_ORIGIN="https://$domain:4877"
ca="$MEMTLY_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
export NODE_EXTRA_CA_CERTS="$ca"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n memtly-umbrel-ci -i "$ca"
wait_ready() {
  for attempt in {1..120}; do
    if curl --noproxy '*' -fsS --cacert "$ca" --max-time 6 "$MEMTLY_TEST_ORIGIN/Account/Login" 2>/dev/null | grep -q 'id="frmLogin"'; then return 0; fi
    sleep 2
  done
  return 1
}
wait_ready
media() { host docker exec denny-memtly_web_1 sh -ec 'exec "/app/tool-cache/$(uname -m)/ffmpeg/ffmpeg" -nostdin -loglevel error "$@"' sh "$@"; }
media -f lavfi -i 'testsrc=size=320x240' -frames:v 1 -threads 1 -c:v png -f image2pipe - > "$MEMTLY_TEST_STATE/party.png"
media -f lavfi -i 'testsrc2=size=160x96:rate=5' -t 1 -c:v libx264 -pix_fmt yuv420p -movflags frag_keyframe+empty_moov -f mp4 - > "$MEMTLY_TEST_STATE/clip.mp4"
python3 .github/tests/memtly/gallery.py upload
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/memtly/gallery.py reopen
