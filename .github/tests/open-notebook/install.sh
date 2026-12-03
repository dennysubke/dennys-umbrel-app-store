#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-open-notebook
host() { docker exec open-notebook-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 3
done
umbrel user.register.mutate --name Researcher --password disposable-notebook-host >/dev/null
fixture="$RUNNER_TEMP/open-notebook-store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Open Notebook'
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
port=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app) | .port')
export OPEN_NOTEBOOK_URL="http://localhost:$port"
password=$(umbrel apps.details.query --appId "$app" | jq -er '.credentials.password | select(length >= 8)')
export OPEN_NOTEBOOK_PASSWORD="$password"

wait_for_database() {
  for attempt in {1..90}; do
    if curl --noproxy '*' -fsS --max-time 15 "$OPEN_NOTEBOOK_URL/api/config" 2>/dev/null |
        jq -e '.dbStatus == "online"' >/dev/null; then return 0; fi
    sleep 2
  done
  echo 'Open Notebook could not reach SurrealDB through the Umbrel app address.' >&2
  return 1
}
wait_for_database
python3 .github/tests/open-notebook/notebook.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_for_database
python3 .github/tests/open-notebook/notebook.py reopen
