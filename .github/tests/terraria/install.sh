#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Terraria Server check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-terraria
container=${app}_web_1
fixture="$RUNNER_TEMP/terraria"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec terraria-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec terraria-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])(18279|7779)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-terraria/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Terraria Server'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..200}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  tail -60 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18279' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n terraria-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

game=${app}_game_1
ready() {
  for attempt in {1..220}; do
    if host docker inspect "$container" "$game" 2>/dev/null |
      jq -e 'length == 2 and all(.[]; .State.Health.Status == "healthy")' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

for phase in install restart; do
  ready
  [[ $(web uname -m) == "$(uname -m)" ]]
  host docker inspect "$container" "$game" | jq -e '
    all(.[]; .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
      .HostConfig.CapDrop == ["ALL"] and all(.Mounts[]; .Destination != "/var/run/docker.sock")) and
    (.[0].HostConfig.PortBindings // {} | length == 0) and
    (.[0].NetworkSettings.Networks | keys == ["denny-terraria_dashboard"]) and
    (.[0].Mounts | any(.Destination == "/worlds" and (.RW | not))) and
    (.[1].HostConfig.PortBindings | keys == ["7777/tcp"]) and
    (.[1].HostConfig.PortBindings["7777/tcp"][0].HostPort == "7779") and
    (.[1].Mounts | any(.Destination == "/settings" and (.RW | not)))' >/dev/null
  host docker exec "$game" sh -ec 'test "$(stat -c %u /worlds/Pinehaven.wld)" = 1000'
  printf '%s' "$password" | python3 -u .github/tests/terraria/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified Terraria, Umbrel login, world switching, persistence and downloads on $(uname -m)"
