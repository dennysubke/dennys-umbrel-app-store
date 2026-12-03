#!/usr/bin/env bash
set -euo pipefail

app=denny-ownflick
web=denny-ownflick_web_1
host() { docker exec ownflick-host "$@"; }
umbrel() { host umbreld client "$@"; }
inside() { host docker exec "$web" "$@"; }
export OWNFLICK_URL=http://umbrel.local:8846
echo '127.0.0.1 umbrel.local' | sudo tee -a /etc/hosts >/dev/null

wait_for_app() {
  for attempt in $(seq 1 90); do
    if curl --noproxy '*' -fsS --max-time 4 "$OWNFLICK_URL/login" 2>/dev/null | grep -q 'Enter OwnFlick'; then return 0; fi
    sleep 2
  done
  echo 'OwnFlick login did not appear at the Umbrel address.' >&2
  return 1
}

for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 3
done
umbrel user.register.mutate --name OwnFlick --password disposable-ownflick-host >/dev/null
fixture="$RUNNER_TEMP/ownflick-store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OwnFlick'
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
wait_for_app
test "$(inside id -u)" = 1000
inside python -c "from PIL import Image; Image.new('RGB', (32, 24), 'navy').save('/media/coast.jpg')"
umbrel files.list.query --path /Home/Downloads/OwnFlick | jq -e 'any(.. | objects; .name? == "coast.jpg")' >/dev/null

umbrel files.createDirectory.mutate --path /Home/OwnFlick-archive >/dev/null
host cp /home/umbrel/umbrel/home/Downloads/OwnFlick/coast.jpg /home/umbrel/umbrel/home/OwnFlick-archive/archive.jpg
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"archive","sourcePath":"/Home/OwnFlick-archive"}]' >/dev/null
for attempt in $(seq 1 90); do
  if inside test -r /archive/archive.jpg 2>/dev/null; then break; fi
  sleep 2
done
host docker inspect "$web" | jq -e '.[0].Mounts | any(.[]; .Destination == "/archive" and .RW == false)' >/dev/null
wait_for_app
password=$(umbrel apps.details.query --appId "$app" | jq -er '.credentials.password | select(length >= 8)')
export OWNFLICK_PASSWORD="$password"
python3 .github/tests/ownflick/library.py save
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_for_app
python3 .github/tests/ownflick/library.py reopen
