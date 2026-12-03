#!/usr/bin/env bash
set -euo pipefail

app=denny-thingport
umbrel() { docker exec thingport-host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Thingport --password disposable-thingport-host >/dev/null
  fixture="$RUNNER_TEMP/thingport-store"
  repo="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Thingport'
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
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 3846)' >/dev/null
for attempt in $(seq 1 90); do
  if curl -fsS --noproxy '*' -H 'Host: umbrel.local:3846' http://127.0.0.1:3846/api/health 2>/dev/null | jq -e '.ok and .auth_required' >/dev/null; then exit 0; fi
  sleep 3
done
echo 'Thingport did not answer through the Umbrel gateway.' >&2
exit 1
