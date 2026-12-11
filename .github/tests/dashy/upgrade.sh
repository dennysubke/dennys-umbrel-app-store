#!/usr/bin/env bash
set -euo pipefail
umask 077

app=denny-dashy
web=${app}_web_1
fixture="$RUNNER_TEMP/dashy"
repo="$fixture/repositories/umbrel-apps.git"
origin=http://localhost:4444
version=$(yq -r '.version' "$app/umbrel-app.yml")
host() { docker exec dashy-host "$@"; }
umbrel() { host umbreld client "$@"; }
get() { curl --noproxy '*' -fsS --max-time 10 -b "$fixture/cookies" "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Dashy --password disposable-dashy-host >/dev/null

# Start with the actual store package that had no persistent mount.
mkdir -p "$repo/$app"
legacy=9d30cd4e675a26a32b761ae8768d4bc6072d4be5
for file in docker-compose.yml umbrel-app.yml; do
  curl -fsSL --retry 3 "https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-store/$legacy/$app/$file" -o "$repo/$app/$file"
done
cp umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
commit_store() {
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
}
commit_store 'Install Dashy 3.1.1'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .version == "3.1.1")'

host docker exec "$web" sh -ec '
  printf "pageInfo:\n  title: Legacy dashboard\nsections: []\n" > /app/user-data/conf.yml
  mkdir -p /app/user-data/item-icons
  printf "legacy asset\n" > /app/user-data/item-icons/legacy.txt
'
host mkdir -p /tmp/dashy-backup
host docker cp "$web:/app/user-data/." /tmp/dashy-backup/
host test -s /tmp/dashy-backup/conf.yml

cp -R "$app/." "$repo/$app/"
commit_store "Offer Dashy $version"
for attempt in {1..100}; do
  if umbrel appStore.registry.query |
    jq -e --arg id "$app" --arg v "$version" 'any(.[].apps[]; .id == $id and .version == $v)' >/dev/null; then break; fi
  sleep 5
done
umbrel apps.update.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg id "$app" --arg v "$version" 'any(.[]; .id == $id and .version == $v and .port == 4444)'

# The first 4.x start seeds the empty mount with the image's editable sample.
host docker exec "$web" sh -ec 'test "$(id -u)" = 1000 && cmp dist/conf.yml user-data/conf.yml'
status=$(curl --noproxy '*' -sS -o /dev/null -w '%{http_code}' "$origin/conf.yml")
[[ $status =~ ^(302|303|307|308|401|403)$ ]]
curl --noproxy '*' -fsS -c "$fixture/cookies" -H 'Origin: http://localhost' \
  --json '{"password":"disposable-dashy-host"}' http://localhost/trpc/user.login >/dev/null
ready() {
  for attempt in {1..60}; do
    if get "$origin/conf.yml" > "$fixture/config" 2>/dev/null && grep -Fq "$1" "$fixture/config"; then return; fi
    sleep 2
  done
  return 1
}
ready 'Welcome to your new dashboard'
get "$origin/" -o "$fixture/page"
grep -q 'id="app"' "$fixture/page"
get "$origin/healthz" >/dev/null

# Run the restore documented in the package as UID 1000 and recreate the container.
host sh -ec 'tar -C /tmp/dashy-backup -cf - . | docker exec -i --user 1000:1000 denny-dashy_web_1 tar -C /app/user-data -xmf -'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready 'Legacy dashboard'
[[ $(get "$origin/item-icons/legacy.txt") == 'legacy asset' ]]

edited=$'pageInfo:\n  title: Saved after upgrade\nsections: []\n'
jq -nc --arg config "$edited" '{config: $config}' |
  get -H "Origin: $origin" --json @- "$origin/config-manager/save" | jq -e '.success == true'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready 'Saved after upgrade'
[[ $(get "$origin/item-icons/legacy.txt") == 'legacy asset' ]]
host docker exec "$web" sh -ec 'grep -l "Legacy dashboard" user-data/config-backups/conf-*.backup.yml'
