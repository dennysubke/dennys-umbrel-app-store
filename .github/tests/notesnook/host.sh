#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-notesnook
state="$RUNNER_TEMP/notesnook"
mkdir -p "$state"
host() { docker exec notesnook-host "$@"; }
umbrel() { host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Notesnook --password disposable-notesnook-host >/dev/null
  fixture="$state/store"
  repo="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Notesnook'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in $(seq 1 30); do
    [[ -s "$fixture/url" ]] && break
    sleep 1
  done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId "$app"
  umbrel apps.list.query | jq -e 'any(.[]; .id == "denny-notesnook" and .port == 8864 and .requiresHttps)' >/dev/null
  domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
  [[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
  printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
  printf 'https://%s:8864\n' "$domain" > "$state/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
else
  umbrel apps.setSettings.mutate --appId "$app" --environment '[
    {"name":"DISABLE_SIGNUPS","value":"true"},
    {"name":"SMTP_HOST","value":"notesnook-test-mail"},
    {"name":"SMTP_PORT","value":"1025"},
    {"name":"SMTP_USERNAME","value":"sender@example.com"},
    {"name":"SMTP_PASSWORD","value":"test-mail-password"}
  ]' >/dev/null
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
  network=$(host docker inspect -f '{{range $name, $_ := .NetworkSettings.Networks}}{{$name}}{{end}}' denny-notesnook_identity_1)
  host docker run -d --name notesnook-test-mail --network "$network" \
    -e MP_SMTP_AUTH_ACCEPT_ANY=1 -e MP_SMTP_AUTH_ALLOW_INSECURE=1 \
    axllent/mailpit@sha256:1c0beb8db617aa61841cfcbb166529a6c246f606059038e3b0bf08d609fbfb3d >/dev/null
fi

origin=$(cat "$state/origin")
for attempt in $(seq 1 90); do
  if curl --noproxy '*' -fs --cacert "$state/ca.crt" --max-time 4 "$origin/sync/version" | jq -e '.id == "notesnook-sync"' >/dev/null; then
    exit 0
  fi
  sleep 2
done
exit 1
