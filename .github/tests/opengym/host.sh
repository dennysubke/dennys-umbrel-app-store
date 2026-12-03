#!/usr/bin/env bash
set -euo pipefail

app=denny-opengym
result="$RUNNER_TEMP/opengym-test"
mkdir -p "$result"
umbrel() { docker exec opengym-host umbreld client "$@"; }

if [[ $1 == install ]]; then
  for attempt in $(seq 1 90); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name openGym --password disposable-opengym-host >/dev/null
  fixture="$RUNNER_TEMP/opengym-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -r "$app" umbrel-app-store.yml "$repository/"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install openGym'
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

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .port == 3487 and .requiresHttps)' >/dev/null
origin=$(docker exec opengym-host docker exec denny-opengym_api_1 printenv ORIGIN)
[[ $origin =~ ^https://([A-Za-z0-9.-]+\.local):3487$ ]]
if [[ $1 == install ]]; then
  printf '127.0.0.1 %s\n' "${BASH_REMATCH[1]}" | sudo tee -a /etc/hosts >/dev/null
  printf '%s\n' "$origin" > "$result/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$result/ca.crt"
fi
https() { curl --fail --silent --show-error --noproxy '*' --cacert "$result/ca.crt" --max-time 10 "$@"; }
for attempt in $(seq 1 60); do
  if https "$origin/api/health" 2>/dev/null | jq -e '.ok == true' >/dev/null; then break; fi
  [[ $attempt -lt 60 ]] || { echo 'openGym did not answer over LAN HTTPS.' >&2; exit 1; }
  sleep 3
done
https "$origin/api/config" | jq -e '.password_login == true' >/dev/null
