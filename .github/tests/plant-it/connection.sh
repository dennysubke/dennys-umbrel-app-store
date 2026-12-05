#!/usr/bin/env bash
set -euo pipefail

umbrel() { docker exec plant-it-host umbreld client "$@"; }
for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Plant-it --password disposable-umbrel-password >/dev/null

fixture="$RUNNER_TEMP/plant-it-store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
cp -r denny-plant-it umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Plant-it'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId denny-plant-it

web=http://localhost:8837
api=http://localhost:8836
request() { curl --noproxy '*' -fsS --max-time 10 "$@"; }
for attempt in {1..90}; do
  if [[ $(request "$web/api/info/ping" 2>/dev/null) == pong ]]; then break; fi
  sleep 2
done
request "$web/" > "$fixture/index.html"
grep -qi 'flutter' "$fixture/index.html"
for address in "$web" "$api"; do
  # The setup screen checks both the status (200) and literal body (pong).
  [[ $(request -w ':%{http_code}' "$address/api/info/ping") == 'pong:200' ]]
done

# A user created through the web address can sign in through the direct API.
request -H "Origin: $web" --json '{"username":"gardener","password":"disposable-plant-password","email":"gardener@example.org"}' \
  "$web/api/authentication/signup" >/dev/null
request -H "Origin: $web" --json '{"username":"gardener","password":"disposable-plant-password"}' \
  "$api/api/authentication/login" | jq -e '.username == "gardener" and (.jwt.value | length > 0)' >/dev/null
