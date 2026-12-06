#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
trap 'echo "Umbrel installation check failed at line $LINENO" >&2' ERR
app=denny-opentodo
state="$RUNNER_TEMP/opentodo"
repo="$state/repositories/umbrel-apps.git"
mkdir -p "$repo"

host() { docker exec opentodo-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Planner --password disposable-umbrel-fixture >/dev/null
cp -R "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test OpenTodo installation'
npm install --prefix "$state" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$state" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$state/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$state/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$state/details.json"
jq '{name, requiresHttps, port, hasSetupToken: (.credentials.password | type == "string" and length >= 16)}' "$state/details.json"
jq -e '.requiresHttps and .port == 9481' "$state/details.json" >/dev/null
SETUP_TOKEN=$(jq -er '.credentials.password | select(length >= 16)' "$state/details.json")
export SETUP_TOKEN

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
origin="https://$domain:9481"
echo "Testing OpenTodo at $origin"
export CURL_CA_BUNDLE="$state/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
ready() {
  for attempt in {1..90}; do
    if curl --noproxy '*' -fsS --max-time 5 "$origin/api/v1/health" -o "$state/health" 2>/dev/null &&
       [[ -s $state/health ]] && jq -e '.status == "ok"' "$state/health" >/dev/null; then return; fi
    sleep 2
  done
  return 1
}

ready
host docker inspect "${app}_web_1" | jq -e --arg origin "$origin" '.[0] | .Config.User == "1000:1000" and (.Config.Env | index("OPENTODO_BASE_URL=" + $origin) != null) and any(.Mounts[]; .Destination == "/data" and .RW)' >/dev/null
bash .github/tests/opentodo/tasks.sh install "$origin" "$state"
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
bash .github/tests/opentodo/tasks.sh restart "$origin" "$state"
