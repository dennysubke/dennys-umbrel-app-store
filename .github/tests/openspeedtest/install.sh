#!/usr/bin/env bash
set -euo pipefail

app=denny-openspeedtest
host() { docker exec openspeedtest-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 3
done
umbrel user.register.mutate --name OpenSpeedTest --password disposable-openspeedtest-host >/dev/null

# Serve this checkout's package through the same Git interface as the community store.
fixture="$RUNNER_TEMP/openspeedtest-store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenSpeedTest'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 3048)' >/dev/null

wait_healthy() {
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' denny-openspeedtest_web_1 2>/dev/null) == healthy ]]; then return 0; fi
    sleep 2
  done
  return 1
}
wait_healthy
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_healthy
