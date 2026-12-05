#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-ryot
origin=http://localhost:18030
fixture="$RUNNER_TEMP/ryot-store"
repo="$fixture/repositories/umbrel-apps.git"
host() { docker exec ryot-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Ryot --password disposable-umbrel-test >/dev/null

mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Ryot package'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"

web() { curl --noproxy '*' --silent --show-error --fail --max-time 10 "$@"; }
cookies="$fixture/cookies"
open_app() {
  local challenge auth_origin handoff ready=false
  for attempt in {1..60}; do
    challenge=$(web --output /dev/null --write-out '%{redirect_url}' "$origin/") || true
    [[ $challenge == http://localhost*/app-auth\?* ]] && break
    sleep 2
  done
  [[ $challenge == http://localhost*/app-auth\?* ]]
  auth_origin=${challenge%/app-auth\?*}
  handoff=$(web --json '{"password":"disposable-umbrel-test"}' -H "Origin: $auth_origin" \
    "$auth_origin/v1/account/login?${challenge#*\?}")
  [[ $(jq -er .url <<<"$handoff") == "$origin/umbrel_/api/v1/auth/handoff" ]]
  web -c "$cookies" --data-urlencode "handoff=$(jq -er .params.handoff <<<"$handoff")" \
    --data-urlencode 'r=/' "$origin/umbrel_/api/v1/auth/handoff" >/dev/null
  for attempt in {1..90}; do
    if web -L -b "$cookies" "$origin/" -o "$fixture/login.html" &&
       grep -q 'name="username"' "$fixture/login.html" && grep -q 'name="password"' "$fixture/login.html"; then
      ready=true
      break
    fi
    sleep 2
  done
  [[ $ready == true ]]
  [[ $(host docker inspect -f '{{.State.Health.Status}}' denny-ryot-db) == healthy ]]
  [[ $(host docker exec denny-ryot-db cat /var/lib/postgresql/data/PG_VERSION) == 17 ]]
}

graphql() {
  local query=$1
  shift
  web -b "$cookies" "$@" --json "$(jq -nc --arg query "$query" '{query:$query}')" \
    "$origin/backend/graphql" | jq -e 'if .errors then error(.errors | tostring) else .data end'
}
login_ryot() {
  graphql 'mutation { loginUser(input: {password: {username: "ryot-test", password: "disposable-ryot-test"}}) { ... on LoginResponse { apiKey } } }' | jq -er '.loginUser.apiKey'
}

open_app
graphql 'mutation { registerUser(input: {data: {password: {username: "ryot-test", password: "disposable-ryot-test"}}}) { __typename } }' |
  jq -e '.registerUser.__typename == "StringIdObject"' >/dev/null
token=$(login_ryot)
collection=$(graphql 'mutation { createOrUpdateCollection(input: {name: "Umbrel launch test"}) { id } }' \
  -H "Authorization: Bearer $token" | jq -er '.createOrUpdateCollection.id')

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
open_app
token=$(login_ryot)
graphql '{userCollectionsList {response {id name}}}' -H "Authorization: Bearer $token" |
  jq -e --arg id "$collection" 'any(.userCollectionsList.response[]; .id == $id and .name == "Umbrel launch test")'
