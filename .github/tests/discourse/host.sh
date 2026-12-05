#!/usr/bin/env bash
set -euo pipefail

app=discourse
result="$RUNNER_TEMP/discourse-test"
mkdir -p "$result"
umbrel() { docker exec discourse-host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Discourse --password disposable-discourse-host >/dev/null
  fixture="$RUNNER_TEMP/discourse-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -a "official-candidate/$app" "$repository/"
  printf '%s\n' 'id: discourse' 'name: Discourse test store' > "$repository/umbrel-app-store.yml"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Discourse'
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
else
  # Exercise mail settings with a disposable inbox on the test host.
  docker exec discourse-host docker run -d --name discourse-test-mail --network umbrel_main_network \
    axllent/mailpit@sha256:1c0beb8db617aa61841cfcbb166529a6c246f606059038e3b0bf08d609fbfb3d >/dev/null
  umbrel apps.setSettings.mutate --appId "$app" --environment '[
    {"name":"UMBREL_ADMIN_EMAIL","value":"owner@forum.example.org"},
    {"name":"DISCOURSE_SMTP_ADDRESS","value":"discourse-test-mail"},
    {"name":"DISCOURSE_SMTP_PORT","value":"1025"},
    {"name":"DISCOURSE_NOTIFICATION_EMAIL","value":"notifications@forum.example.org"}
  ]' >/dev/null
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

umask 077
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 4590 and .requiresHttps)' > "$result/app.json"
host=$(docker exec discourse-host docker exec discourse_web_1 printenv DISCOURSE_HOSTNAME)
[[ $host =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$host:4590"
if [[ $1 == install ]]; then
  printf '127.0.0.1 %s\n' "$host" | sudo tee -a /etc/hosts >/dev/null
  printf '%s\n' "$origin" > "$result/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$result/ca.crt"
fi
for attempt in $(seq 1 180); do
  if [[ $(curl -fsS --noproxy '*' --cacert "$result/ca.crt" --max-time 8 "$origin/srv/status" 2>/dev/null) == ok ]]; then exit 0; fi
  sleep 4
done
echo 'The forum did not answer over LAN HTTPS.' >&2
exit 1
