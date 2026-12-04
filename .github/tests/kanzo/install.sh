#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-kanzo
fixture="$RUNNER_TEMP/kanzo-ci"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec kanzo-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Kanzo --password disposable-kanzo-ci >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Kanzo'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8925 and (.credentials.password | length > 0)' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
origin="https://$domain:8925"
request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 12 -sS "$@"; }
board() { request -f -b "$fixture/cookies" -H "Origin: $origin" "$@"; }
ready() {
  for attempt in {1..90}; do
    if [[ $(board "$origin/api/ping" 2>/dev/null) == kanzo ]]; then return; fi
    sleep 2
  done
  return 1
}

request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data '{"password":"disposable-kanzo-ci"}' "https://$domain/trpc/user.login" -o /dev/null
ready
[[ $(request -w '%{http_code}' -o /dev/null "$origin/api/board") == 302 ]]
board "$origin/" -o "$fixture/page"
grep -q '<title>Kanzo</title>' "$fixture/page"
[[ $(request -b "$fixture/cookies" -H 'Origin: https://other.example' -w '%{http_code}' -o /dev/null "$origin/api/board") == 403 ]]
board -H 'Content-Type: application/json' --data '{"slug":"release","name":"Release planning"}' "$origin/api/projects" >/dev/null
board -H 'Content-Type: application/json' --data '{"project":"release","title":"Review cover artwork"}' "$origin/api/tasks" > "$fixture/task"
task=$(jq -er .id "$fixture/task")
python3 .github/tests/kanzo/mcp.py "$origin" "$fixture" "$task"
printf '%s' 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aCJkAAAAASUVORK5CYII=' | base64 -d > "$fixture/swatch.png"
attachment=$(board -H 'Content-Type: image/png' --data-binary @"$fixture/swatch.png" "$origin/api/images" | jq -er .file)
board -H 'Content-Type: application/json' --data "{\"file\":\"$attachment\"}" "$origin/api/tasks/$task/images" >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
board "$origin/api/tasks/$task" | jq -e --arg image "$attachment" \
  '.task.status == "review" and any(.comments[]; .body == "Ready for review") and any(.images[]; .file == $image)' >/dev/null
board "$origin/images/$attachment" -o "$fixture/after-restart.png"
cmp "$fixture/swatch.png" "$fixture/after-restart.png"
