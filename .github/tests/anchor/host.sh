#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-anchor
state="$RUNNER_TEMP/anchor"
mkdir -p "$state"
host() { docker exec anchor-host "$@"; }
umbrel() { host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Anchor --password disposable-anchor-host >/dev/null
  fixture="$state/store"
  repo="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Anchor'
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
  umbrel apps.list.query | jq -e 'any(.[]; .id == "denny-anchor" and .port == 8850 and .requiresHttps)' >/dev/null
  domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
  [[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
  printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
  printf 'https://%s:8850\n' "$domain" > "$state/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

origin=$(cat "$state/origin")
for attempt in $(seq 1 90); do
  if curl --noproxy '*' -fsS --cacert "$state/ca.crt" --max-time 5 "$origin/api/health" 2>/dev/null |
      jq -e '.app == "anchor" and .status == "ok" and (.protocols | length > 0)' >/dev/null; then
    host docker exec denny-anchor_web_1 test -s /data/postgres/PG_VERSION
    host docker exec denny-anchor_web_1 test -s /data/.jwt_secret
    test "$(host docker exec denny-anchor_web_1 printenv APP_URL)" = "$origin"
    exit 0
  fi
  sleep 2
done
curl --noproxy '*' -sS --cacert "$state/ca.crt" --max-time 5 --output /dev/null --write-out 'HTTPS health status %{http_code}\n' "$origin/api/health" || true
echo 'Anchor did not become healthy through the Umbrel HTTPS address.' >&2
exit 1
