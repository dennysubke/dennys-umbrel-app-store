#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Fluxer check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-fluxer
container=${app}_fluxer_1
fixture="$RUNNER_TEMP/fluxer"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec fluxer-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^0-9])(8984|7881|7882)([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-fluxer/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Fluxer'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-fluxer-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8984' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n fluxer-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..160}; do
    if (( attempt % 15 == 0 )); then
      host docker inspect --format '{{.State.Status}} (restarts {{.RestartCount}})' "$container"
      web fluxerd health || true
    fi
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

ready
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings | keys == ["7881/tcp","7882/udp"]) and
  (.NetworkSettings.Networks | keys == ["denny-fluxer_chat"]) and
  any(.Config.Env[]; test("^FLUXER_LIVEKIT_NODE_IP=[0-9]+[.]")) and
  any(.Mounts[]; .Destination == "/var/lib/fluxer" and .RW and (.Source | endswith("/data/fluxer")))' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web fluxerd health
web fluxerd ps
jq -e '.credentials.password | length >= 32' "$fixture/details.json" >/dev/null
python3 .github/tests/fluxer/check.py "$domain" install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
python3 .github/tests/fluxer/check.py "$domain" restart
echo "Verified Fluxer on $(uname -m)"
