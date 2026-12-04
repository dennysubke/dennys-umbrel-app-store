#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
app=denny-oxynote
state="$RUNNER_TEMP/oxynote"
mkdir -p "$state"
host() { docker exec oxynote-host "$@"; }
umbrel() { host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in {1..100}; do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
  done
  umbrel user.register.mutate --name Oxynote --password disposable-umbrel-test-host >/dev/null
  repo="$state/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Oxynote'
  npm install --prefix "$state" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$state" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in {1..30}; do [[ -s "$state/url" ]] && break; sleep 1; done
  umbrel appStore.addRepository.mutate --url "$(cat "$state/url")" >/dev/null
  umbrel apps.install.mutate --appId "$app"
  umbrel apps.details.query --appId "$app" > "$state/details"
  jq -e '.requiresHttps and .port == 8932 and .credentials.username == "admin@example.com"' "$state/details" >/dev/null
  jq -er '.credentials.password | select(length >= 16)' "$state/details" > "$state/password"
  domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
  [[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
  printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
  printf 'https://%s:8932\n' "$domain" > "$state/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

origin=$(cat "$state/origin")
for attempt in {1..90}; do
  if curl --noproxy '*' -fsS --cacert "$state/ca.crt" --max-time 5 "$origin/auth-realtime/api/auth-config" 2>/dev/null |
      jq -e '.singleOrganization and .defaultAdmin.email == "admin@example.com" and .defaultAdmin.password == null' >/dev/null; then
    host docker exec denny-oxynote_web_1 test -s /oxynote/data/postgres/PG_VERSION
    test "$(host docker exec denny-oxynote_web_1 printenv OXYNOTE_PUBLIC_URL)" = "$origin"
    exit 0
  fi
  sleep 2
done
echo 'The initialized wiki was unavailable through the Umbrel HTTPS address.' >&2
exit 1
