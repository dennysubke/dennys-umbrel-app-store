#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-rallly
export RALLLY_TEST_STATE="$RUNNER_TEMP/rallly"
fixture="$RALLLY_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"

host() { docker exec rallly-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Rallly --password disposable-rallly-umbrel >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Rallly'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8873 and .requiresHttps)' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export RALLLY_ORIGIN="https://$domain:8873"
ca="$RALLLY_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n rallly-test-umbrel -i "$ca"

wait_ready() {
  for attempt in {1..120}; do
    if curl --noproxy '*' -fsS --cacert "$ca" --max-time 5 "$RALLLY_ORIGIN/api/status" 2>/dev/null |
        jq -e '.database == "connected"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
storage() {
  host docker exec denny-rallly_web_1 sh -ec '
    exec curl -fsS --aws-sigv4 "aws:amz:$S3_REGION:s3" --user "$S3_ACCESS_KEY_ID:$S3_SECRET_ACCESS_KEY" "$@" "$S3_ENDPOINT/$S3_BUCKET_NAME/persistence.txt"
  ' sh "$@"
}
wait_ready
python3 .github/tests/rallly/poll.py welcome

umbrel apps.setSettings.mutate --appId "$app" --environment '[
  {"name":"INITIAL_ADMIN_EMAIL","value":"organizer@example.org"},
  {"name":"SUPPORT_EMAIL","value":"organizer@example.org"},
  {"name":"SMTP_HOST","value":"rallly-test-mail"},
  {"name":"SMTP_PORT","value":"1025"}
]' >/dev/null
# Saving settings restarts the app asynchronously. Wait for the new container
# before attaching the test relay to the recreated app network.
for attempt in {1..120}; do
  if [[ $(host docker exec denny-rallly_web_1 printenv SMTP_HOST 2>/dev/null || true) == rallly-test-mail ]]; then break; fi
  sleep 2
done
[[ $(host docker exec denny-rallly_web_1 printenv SMTP_HOST) == rallly-test-mail ]]
wait_ready
network=$(host docker inspect denny-rallly_web_1 | jq -er '.[0].NetworkSettings.Networks | keys | first')
host docker run -d --name rallly-test-mail --network "$network" -p 127.0.0.1:18825:8025 \
  axllent/mailpit@sha256:1c0beb8db617aa61841cfcbb166529a6c246f606059038e3b0bf08d609fbfb3d >/dev/null
for attempt in {1..30}; do curl -fsS http://127.0.0.1:18825/readyz >/dev/null 2>&1 && break; sleep 1; done
python3 .github/tests/rallly/poll.py create
storage --data-binary 'rallly-upload' -X PUT
host docker rm -f rallly-test-mail >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
[[ $(storage) == rallly-upload ]]
python3 .github/tests/rallly/poll.py reopen
