#!/usr/bin/env bash
set -euo pipefail

app=denny-yuvomi
state="$RUNNER_TEMP/yuvomi"
mkdir -p "$state"
host() { docker exec yuvomi-host "$@"; }
umbrel() { host umbreld client "$@"; }

case "$1" in
  install)
    for attempt in $(seq 1 90); do
      if umbrel user.exists.query >/dev/null 2>&1; then break; fi
      sleep 3
    done
    umbrel user.register.mutate --name Yuvomi --password disposable-yuvomi-host >/dev/null
    fixture="$state/store"
    repo="$fixture/repositories/umbrel-apps.git"
    mkdir -p "$repo"
    cp -r "$app" umbrel-app-store.yml "$repo/"
    git -C "$repo" init -q --initial-branch=main
    git -C "$repo" add .
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Yuvomi'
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
    umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 8826 and .requiresHttps)' >/dev/null
    origin=$(host docker exec denny-yuvomi_web_1 printenv BASE_URL)
    [[ $origin =~ ^https://([A-Za-z0-9.-]+\.local):8826$ ]]
    printf '127.0.0.1 %s\n' "${BASH_REMATCH[1]}" | sudo tee -a /etc/hosts >/dev/null
    printf '%s\n' "$origin" > "$state/origin"
    umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
    ;;
  restart)
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    ;;
  *) exit 2 ;;
esac

origin=$(cat "$state/origin")
for attempt in $(seq 1 90); do
  if curl --noproxy '*' -fsS --cacert "$state/ca.crt" --max-time 8 "$origin/health" 2>/dev/null | jq -e '.status == "ok"' >/dev/null; then
    host docker exec denny-yuvomi_web_1 sh -ec '
      test -s /data/.secrets/DB_ENCRYPTION_KEY && test -s /data/.secrets/SESSION_SECRET
      test -s /data/yuvomi.db && ! head -c 16 /data/yuvomi.db | grep -aq "SQLite format 3"
    '
    exit 0
  fi
  sleep 3
done
echo 'Yuvomi did not answer over Umbrel LAN HTTPS.' >&2
exit 1
