#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-qrdx
fixture="$RUNNER_TEMP/qrdx-test"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec qrdx-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name QRdx --password disposable-qrdx-umbrel >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install QRdx'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0 pngjs@7.0.0 jsqr@1.4.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8923 and .requiresHttps)' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8923"
ca="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
request() { curl --noproxy '*' --cacert "$ca" --resolve "$domain:8923:127.0.0.1" --max-time 60 -fsS "$@"; }
ready() {
  for attempt in {1..120}; do
    if request "$origin/api/auth/ok" 2>/dev/null | jq -e '.ok == true' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
ready
request -L "$origin/" -o "$fixture/editor.html"
grep -qi 'playground' "$fixture/editor.html"
request --get --data-urlencode 'data=https://example.org/printed' \
  --data-urlencode 'format=png' --data-urlencode 'size=420' "$origin/api/v1/qr" -o "$fixture/code.png"
node - "$fixture" <<'NODE'
const path = require('node:path');
const fs = require('node:fs');
const fixture = process.argv[2];
const {PNG} = require(path.join(fixture, 'node_modules/pngjs'));
const jsQR = require(path.join(fixture, 'node_modules/jsqr'));
const png = PNG.sync.read(fs.readFileSync(path.join(fixture, 'code.png')));
const decoded = jsQR(new Uint8ClampedArray(png.data), png.width, png.height);
if (decoded?.data !== 'https://example.org/printed') throw new Error('Printed code did not decode');
NODE

# Upstream's review sign-in exercises real sessions and Postgres in this
# disposable installation without sending mail or storing a provider secret.
email=reader@example.org
otp=$(shuf -i 100000-999999 -n1)
overrides=$(jq -nc --arg email "$email" --arg otp "$otp" '[
  {serviceName:"web",name:"REVIEW_SIGN_IN_EMAIL",value:$email},
  {serviceName:"web",name:"REVIEW_SIGN_IN_CODE",value:$otp}
]')
umbrel apps.setSettings.mutate --appId "$app" --customEnvironment "$overrides" >/dev/null
for attempt in {1..120}; do
  [[ $(host docker exec denny-qrdx_web_1 printenv REVIEW_SIGN_IN_EMAIL 2>/dev/null || true) == "$email" ]] && break
  sleep 2
done
ready
session() { request -b "$fixture/cookies" -c "$fixture/cookies" -H "Origin: $origin" -H 'Content-Type: application/json' "$@"; }
touch "$fixture/cookies"
session "$origin/api/auth/email-otp/send-verification-otp" -d "$(jq -nc --arg email "$email" '{email:$email,type:"sign-in"}')" >/dev/null
session "$origin/api/auth/sign-in/email-otp" -d "$(jq -nc --arg email "$email" --arg otp "$otp" '{email:$email,otp:$otp}')" >/dev/null
session "$origin/api/playground/codes" -d '{"destinationUrl":"https://example.org/before","title":"Printed card"}' > "$fixture/saved.json"
id=$(jq -er '.data.id' "$fixture/saved.json")
short=$(jq -er '.data.shortLink' "$fixture/saved.json")
[[ $short == "$origin/q/"* ]]
destination() { request -o /dev/null -w '%{redirect_url}' -A 'Mozilla/5.0' "$short"; }
[[ $(destination) == 'https://example.org/before' ]]
session -X PATCH "$origin/api/playground/codes/$id" -d '{"destinationUrl":"https://example.org/after"}' | jq -e '.success' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ $(destination) == 'https://example.org/after' ]]
session "$origin/api/auth/get-session" | jq -e --arg email "$email" '.user.email == $email' >/dev/null
