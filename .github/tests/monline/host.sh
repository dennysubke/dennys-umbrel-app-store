#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-monline
state="$RUNNER_TEMP/monline"
mkdir -p "$state"
host() { docker exec monline-host "$@"; }
umbrel() { host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Monline --password disposable-monline-host >/dev/null
  fixture="$state/store"
  repo="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Monline'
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
  umbrel apps.list.query | jq -e 'any(.[]; .id == "denny-monline" and .port == 8848 and .requiresHttps)' >/dev/null
  domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
  [[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
  printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
  printf 'https://%s:8848\n' "$domain" > "$state/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

origin=$(cat "$state/origin")
for attempt in $(seq 1 90); do
  if curl --noproxy '*' -fsS --cacert "$state/ca.crt" --max-time 5 "$origin/api/health" 2>/dev/null |
      jq -e '.status == "ok" and .code == 200' >/dev/null; then
    host docker exec denny-monline_web_1 stat -c '%u:%g %a' /data/monline | grep -Fx '1000:1000 700'
    exit 0
  fi
  sleep 2
done
curl --noproxy '*' -sS --cacert "$state/ca.crt" --max-time 5 --output /dev/null --write-out 'HTTPS health status %{http_code}\n' "$origin/api/health" || true
echo 'Monline did not become healthy through the Umbrel HTTPS address.' >&2
exit 1
