#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "PairDrop check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-pairdrop
container=${app}_web_1
fixture="$RUNNER_TEMP/pairdrop"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec pairdrop-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec pairdrop-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])3230([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-pairdrop/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install PairDrop'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 3230' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n pairdrop-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

for phase in install restart; do
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and .HostConfig.CapDrop == ["ALL"] and
    (.NetworkSettings.Networks | keys == ["denny-pairdrop_pairdrop"]) and
    any(.Mounts[]; .Destination == "/etc/pairdrop" and (.RW | not)) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  host docker network inspect denny-pairdrop_pairdrop | jq -e '.[0].Internal' >/dev/null
  [[ $(host docker exec "$container" uname -m) == "$(uname -m)" ]]
  printf '%s\n' "$password" | python3 -u .github/tests/pairdrop/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified PairDrop on $(uname -m)"
