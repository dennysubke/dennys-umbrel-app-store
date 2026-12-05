#!/usr/bin/env bash
set -euo pipefail

app=denny-ente-photos
host() { docker exec ente-host "$@"; }
umbrel() { host umbreld client "$@"; }
fixture="$RUNNER_TEMP/ente-store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Ente Photos'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0 >/dev/null
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..90}; do
  if [[ -s "$fixture/url" ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Ente --password disposable-umbrel-password >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"

ready() {
  for attempt in {1..60}; do
    if curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:38080/ping | jq -e '.message == "pong"' >/dev/null &&
       curl --noproxy '*' -fsSL --max-time 5 http://127.0.0.1:33000/ -o "$fixture/photos.html" &&
       grep -iq 'ente' "$fixture/photos.html" &&
       [[ $(host docker inspect -f '{{.State.Status}}:{{.State.ExitCode}}' "${app}_minio-provision_1") == exited:0 ]]; then return; fi
    sleep 2
  done
  return 1
}
store() {
  docker exec -i ente-host docker exec -i "${app}_minio_1" sh -ec '
    mcli alias set fixture http://127.0.0.1:3200 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null
    exec mcli "$@"
  ' sh "$@"
}
ready
for bucket in b2-eu-cen wasabi-eu-central-2-v3 scw-eu-fr-v3; do store stat "fixture/$bucket" >/dev/null; done
printf %s 'Ente install fixture' | store pipe fixture/b2-eu-cen/restart-check
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ $(store cat fixture/b2-eu-cen/restart-check) == 'Ente install fixture' ]]
