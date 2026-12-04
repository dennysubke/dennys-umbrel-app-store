#!/usr/bin/env bash
set -euo pipefail
app=denny-lemmy
state="$RUNNER_TEMP/lemmy"
umask 077
mkdir -p "$state"
umbrel() { docker exec lemmy-host umbreld client "$@"; }

if [[ $1 == install ]]; then
  docker run -d --name lemmy-host --hostname umbrel --privileged --network host --cgroupns host \
    --tmpfs /run --tmpfs /run/lock -v /sys/fs/cgroup:/sys/fs/cgroup:rw \
    -v /home/umbrel/umbrel -v /var/lib/docker -v /var/lib/containerd \
    ghcr.io/getumbrel/umbrelos:2.0.0 /sbin/init
  for ((i=0;i<90;i++)); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Lemmy --password disposable-umbrel-owner >/dev/null
  fixture="$state/store"
  repo="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repo"
  cp -r "$app" umbrel-app-store.yml "$repo/"
  git -C "$repo" init -q --initial-branch=main
  git -C "$repo" add .
  git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Lemmy'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for ((i=0;i<30;i++)); do [[ -s "$fixture/url" ]] && break; sleep 1; done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId "$app"
  umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8536 and .requiresHttps)' > "$state/app.json"
  authority=$(docker exec lemmy-host docker exec denny-lemmy_ui_1 printenv LAN_AUTHORITY)
  [[ $authority =~ ^[a-zA-Z0-9.-]+\.local:8536$ ]]
  printf '127.0.0.1 %s\n' "${authority%:*}" | sudo tee -a /etc/hosts >/dev/null
  printf 'https://%s\n' "$authority" > "$state/origin"
  umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$state/ca.crt"
else
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
fi
