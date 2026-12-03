#!/usr/bin/env bash
set -euo pipefail

app=denny-workadventure
result="$RUNNER_TEMP/workadventure-test"
mkdir -p "$result"
umbrel() { docker exec wa-host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name WorkAdventure --password disposable-wa-host >/dev/null
  fixture="$RUNNER_TEMP/workadventure-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -r "$app" umbrel-app-store.yml "$repository/"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test WorkAdventure package'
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

umbrel apps.list.query | jq -e --arg app "$app" \
  '.[] | select(.id == $app and .port == 4785 and .requiresHttps) | {path}' > "$result/app.json"
# Avahi may issue a collision suffix on a shared network.
origin=$(docker exec wa-host docker exec denny-workadventure_gateway_1 printenv WA_PUBLIC_URL)
[[ $origin =~ ^https://([A-Za-z0-9.-]+\.local):4785$ ]]
printf '127.0.0.1 %s\n' "${BASH_REMATCH[1]}" | sudo tee -a /etc/hosts >/dev/null
printf '%s\n' "$origin" > "$result/origin"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$result/ca.crt"
https() { curl --fail --silent --show-error --noproxy '*' --cacert "$result/ca.crt" --max-time 12 "$@"; }
for attempt in $(seq 1 90); do
  if https "$origin/server.json" 2>/dev/null | jq -e '.version | type == "string"' >/dev/null &&
      [[ $(https "$origin/api/ping" 2>/dev/null) == pong ]]; then break; fi
  [[ $attempt -lt 90 ]] || { echo 'WorkAdventure did not answer over LAN HTTPS.' >&2; exit 1; }
  sleep 3
done
https "$origin/map-storage/upload-endpoint" | jq -e --arg url "$origin/map-storage/upload" '.url == $url' >/dev/null
# Exercise both legs of iconserver's fallback redirect without relying on a third-party website.
https -L "$origin/icon/icon?url=https://nonexistent.invalid&size=64..96..256&fallback_icon_color=14304c" > "$result/icon.png"
[[ $(file -b --mime-type "$result/icon.png") == image/png ]]
launcher=$(jq -er '.path' "$result/app.json")
room=$(https -L --max-redirs 5 --output /dev/null --write-out '%{url_effective}' "http://127.0.0.1:4785/${launcher#/}")
[[ $room == "$origin/~/office/office.wam" ]]
https -G --data-urlencode "playUri=$room" "$origin/map" | jq -e --arg origin "$origin" \
  '.wamUrl | select(startswith($origin + "/map-storage/"))' > "$result/map-url.json"
https "$(jq -r . "$result/map-url.json")" | jq -e '.mapUrl | type == "string"' >/dev/null
