#!/usr/bin/env bash
set -euo pipefail
umask 077
umbrel() { docker exec alexandrie-host umbreld client "$@"; }
result="$RUNNER_TEMP/alexandrie-test"
mkdir -p "$result"

if [[ $1 == install ]]; then
  for attempt in $(seq 1 100); do
    if umbrel user.exists.query >/dev/null 2>&1; then break; fi
    sleep 3
  done
  umbrel user.register.mutate --name Alexandrie --password disposable-alexandrie-host >/dev/null
  fixture="$RUNNER_TEMP/alexandrie-store"
  repository="$fixture/repositories/umbrel-apps.git"
  mkdir -p "$repository"
  cp -r denny-alexandrie umbrel-app-store.yml "$repository/"
  git -C "$repository" init -q --initial-branch=main
  git -C "$repository" add .
  git -C "$repository" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Alexandrie package'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
  node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
  server_pid=$!
  trap 'kill "$server_pid" 2>/dev/null || true' EXIT
  for attempt in $(seq 1 30); do
    [[ -s "$fixture/url" ]] && break
    sleep 1
  done
  umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
  umbrel apps.install.mutate --appId denny-alexandrie
else
  umbrel apps.stop.mutate --appId denny-alexandrie
  umbrel apps.start.mutate --appId denny-alexandrie
fi

umbrel apps.list.query | jq -e '.[] | select(.id == "denny-alexandrie" and .port == 8294 and .requiresHttps and .path == "/login")' >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$result/ca.crt"
for attempt in $(seq 1 100); do
  if effective=$(curl -fsSL --max-redirs 3 --max-time 5 --noproxy '*' --proto-redir '=https' \
      --connect-to '::127.0.0.1:' --cacert "$result/ca.crt" --output "$result/ready.json" \
      --write-out '%{url_effective}' http://127.0.0.1:8294/api/auth/oidc/providers 2>/dev/null) &&
      [[ $effective =~ ^https://[a-zA-Z0-9.-]+\.local:8294/api/auth/oidc/providers$ ]] &&
      jq -e '.status == "success"' "$result/ready.json" >/dev/null; then
    printf '%s\n' "${effective%/api/auth/oidc/providers}" > "$result/origin"
    exit 0
  fi
  sleep 2
done
echo 'The installed app did not return its API through the Umbrel HTTPS gateway.' >&2
exit 1
