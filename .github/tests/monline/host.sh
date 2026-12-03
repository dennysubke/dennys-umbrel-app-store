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
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

for attempt in $(seq 1 90); do
  if effective=$(curl --noproxy '*' -fsSL --max-redirs 3 --max-time 5 --proto-redir '=https' \
      --connect-to '::127.0.0.1:' --cacert "$state/ca.crt" --output "$state/health.json" \
      --write-out '%{url_effective}' http://127.0.0.1:8848/api/health 2>/dev/null) &&
      [[ $effective =~ ^(https://[a-zA-Z0-9.-]+\.local:8848)/api/health$ ]] &&
      jq -e '.status == "ok" and .code == 200' "$state/health.json" >/dev/null; then
    if [[ $1 == install ]]; then
      host_name=${effective#https://}
      printf '127.0.0.1 %s\n' "${host_name%%:*}" | sudo tee -a /etc/hosts >/dev/null
    fi
    printf '%s\n' "${effective%/api/health}" > "$state/origin"
    host docker exec denny-monline_web_1 stat -c '%u:%g %a' /data/monline | grep -Fx '1000:1000 700'
    exit 0
  fi
  sleep 2
done
echo 'Monline did not become healthy through the Umbrel HTTPS address.' >&2
exit 1
