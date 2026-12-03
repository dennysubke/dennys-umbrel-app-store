#!/usr/bin/env bash
set -euo pipefail

app=denny-openpost
umbrel() { docker exec openpost-host umbreld client "$@"; }
engine() { docker exec openpost-host docker "$@"; }

if [[ "$1" == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name OpenPost --password disposable-openpost-host >/dev/null
  fixture="$RUNNER_TEMP/openpost-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -r "$app" umbrel-app-store.yml "$repository/"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenPost'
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
elif [[ "$1" == public-url ]]; then
  public=https://post.example.org
  umbrel apps.setSettings.mutate --appId "$app" \
    --environment "$(jq -cn --arg url "$public" '[{name:"OPENPOST_APP_URL",value:$url}]')" >/dev/null
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi

for attempt in $(seq 1 100); do
  if [[ "$1" == public-url ]] && [[ $(engine exec denny-openpost_server_1 printenv OPENPOST_APP_URL 2>/dev/null || true) != "$public" ]]; then
    [[ $attempt -lt 100 ]] || { echo "Public origin was not applied"; exit 1; }
    sleep 3
    continue
  fi
  if engine exec denny-openpost_server_1 wget -qO- http://127.0.0.1:8080/api/v1/ready 2>/dev/null |
      jq -e 'select(.status == "ready" and .database == "ok")' >/dev/null; then break; fi
  [[ $attempt -lt 100 ]] || { echo 'OpenPost did not become ready'; exit 1; }
  sleep 3
done
umbrel apps.list.query | jq -e 'any(.[]; .id == "denny-openpost" and .port == 3467 and .requiresHttps)' >/dev/null
engine exec denny-openpost_server_1 sh -ec 'test -s /data/secrets/instance.json && test -s /data/postgres/data/PG_VERSION'
