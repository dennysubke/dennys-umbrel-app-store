#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-docs
state="$RUNNER_TEMP/docs"
mkdir -p "$state"
host() { docker exec docs-host "$@"; }
umbrel() { host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Docs --password disposable-docs-host >/dev/null
  fixture="$state/store"
  repo="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Docs'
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
  umbrel apps.list.query | jq -e '.[] | select(.id == "denny-docs" and .port == 8849 and .requiresHttps) |
    .credentials | select(.defaultUsername == "admin" and (.defaultPassword | length) > 0)' > "$state/credentials.json"
  domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
  [[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
  printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
  printf 'https://%s:8849\n' "$domain" > "$state/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

origin=$(cat "$state/origin")
for attempt in $(seq 1 120); do
  if curl --noproxy '*' -fsS --cacert "$state/ca.crt" --max-time 5 "$origin/auth/realms/docs/.well-known/openid-configuration" 2>/dev/null |
      jq -e --arg issuer "$origin/auth/realms/docs" '.issuer == $issuer' >/dev/null &&
      curl --noproxy '*' -fsS --cacert "$state/ca.crt" --max-time 5 "$origin/api/v1.0/config/" 2>/dev/null |
      jq -e --arg ws "${origin/https:/wss:}/collaboration/ws/v1/docs" '.COLLABORATION_WS_URL == $ws' >/dev/null; then
    exit 0
  fi
  sleep 3
done
echo 'Waiting for the local identity provider and editor API timed out.' >&2
exit 1
