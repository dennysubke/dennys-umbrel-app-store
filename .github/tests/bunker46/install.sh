#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

app=denny-bunker46
fixture="$RUNNER_TEMP/bunker46"
repo="$fixture/repositories/umbrel-apps.git"
tests="$PWD/.github/tests"
host() { docker exec bunker-host "$@"; }
umbrel() { host umbreld client "$@"; }

mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
cp "$tests/bunker46/"*.mjs "$fixture/"
cd "$fixture"
npm install --no-audit --no-fund --ignore-scripts node-git-server@1.0.0 nostr-tools@2.25.2 ws@8.21.3
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=relay.bunker46.test' \
  -addext 'subjectAltName=DNS:relay.bunker46.test' -keyout relay.key -out relay.crt 2>/dev/null
node relay.mjs &
relay_pid=$!
node "$tests/putzonaut/umbrel-git-server.cjs" "$fixture" &
git_pid=$!
trap 'kill "$git_pid" "$relay_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s relay.port && -s url ]] && break; sleep 1; done
export TEST_RELAY="wss://relay.bunker46.test:$(cat relay.port)"
export NODE_EXTRA_CA_CERTS="$fixture/relay.crt"

# Both signer and client use only the CI relay. Trust its certificate in the test package.
cp relay.crt "$repo/$app/hooks/test-relay.crt"
chmod 0644 "$repo/$app/hooks/test-relay.crt"
python3 - "$repo/$app/docker-compose.yml" <<'PY'
import os, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
s = s.replace('  server:\n    build:', '''  server:
    extra_hosts:
      - relay.bunker46.test:host-gateway
    volumes:
      - ${APP_DATA_DIR}/hooks/test-relay.crt:/tmp/relay.crt:ro
    build:''')
s = s.replace('      NODE_ENV: production', '      NODE_EXTRA_CA_CERTS: /tmp/relay.crt\n      NOSTR_DEFAULT_RELAYS: ' + os.environ['TEST_RELAY'] + '\n      NODE_ENV: production')
p.write_text(s)
PY
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Bunker46'
for attempt in {1..100}; do umbrel user.exists.query >/dev/null 2>&1 && break; sleep 2; done
umbrel user.register.mutate --name Bunker46 --password disposable-bunker-owner >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat url)" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8466' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s relay.bunker46.test\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > ca.crt
origin="https://$domain:8466"
request() { curl --noproxy '*' -sS --max-time 12 --cacert ca.crt "$@"; }
owner() { request -b cookies -H "Origin: $origin" "$@"; }
authorized() { owner -f -H "Authorization: Bearer $access" "$@"; }
ready() {
  for attempt in {1..90}; do
    if owner -f "$origin/api/auth/config" 2>/dev/null | jq -e 'has("registrationEnabled")' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}

request -fc cookies -H "Origin: https://$domain" --json '{"password":"disposable-bunker-owner"}' \
  "https://$domain/trpc/user.login" -o /dev/null
ready
[[ $(request -o /dev/null -w '%{http_code}' "$origin/api/auth/config") == 302 ]]
owner -f "$origin/" | grep -q '<title>Bunker46</title>'
owner -f "$origin/api/auth/config" | jq -e '.registrationEnabled' >/dev/null
account='{"username":"meetup","password":"Disposable!Bunker46Password"}'
access=$(owner -f -D session.headers --json "$account" "$origin/api/auth/register" | jq -er .accessToken)
grep -i '^set-cookie:' session.headers | grep -qi 'secure'
owner -f "$origin/api/auth/config" | jq -e '.registrationEnabled == false' >/dev/null
[[ $(owner --json '{"username":"second","password":"Disposable!SecondPassword"}' -o /dev/null \
  -w '%{http_code}' "$origin/api/auth/register") == 403 ]]
authorized "$origin/api/auth/passkey/register/options" | jq -e --arg host "$domain" '.rp.id == $host' >/dev/null

node client.mjs keys
key_id=$(authorized --json @import.json "$origin/api/connections/nsec-keys" | jq -er .id)
payload=$(jq -nc --arg id "$key_id" '{nsecKeyId:$id,name:"Meetup client",permissions:[{method:"sign_event",kind:1}]}')
authorized --json "$payload" "$origin/api/bunker/generate-bunker-uri" | jq -er .uri > pairing
timeout 65 node client.mjs sign
host docker exec "${app}_db_1" psql -U bunker46 -d bunker46 -Atc \
  "SELECT count(*) FROM nsec_keys WHERE encrypted_nsec LIKE 'v2:%'" | grep -qx 1

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
access=$(owner -f --json "$account" "$origin/api/auth/login" | jq -er .accessToken)
authorized "$origin/api/connections/nsec-keys" | jq -e --arg id "$key_id" 'any(.[]; .id == $id)' >/dev/null
timeout 65 node client.mjs sign
