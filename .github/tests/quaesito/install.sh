#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Quaesito check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-quaesito
container=${app}_web_1
fixture="$RUNNER_TEMP/quaesito"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec quaesito-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec quaesito-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18483([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-quaesito/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Quaesito'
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
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18483' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
jq -er '.credentials.password | select(length == 64)' "$fixture/details.json" > "$fixture/admin"
origin="https://$domain:18483"
printf '%s' "$password" > "$fixture/owner"
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n quaesito-ci -i "$fixture/ca.crt"

for phase in install restart; do
  ready=false
  for attempt in {1..120}; do
    if curl --noproxy '*' -fs --max-time 4 --cacert "$fixture/ca.crt" "$origin/" | grep -q '<title>Quaesito</title>'; then
      ready=true
      break
    fi
    sleep 2
  done
  if [[ $ready != true ]]; then echo "Timed out waiting for $phase" >&2; exit 1; fi
  host docker inspect "$container" | jq -e '.[0] |
    .State.Running and .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    .HostConfig.CapDrop == ["ALL"] and
    ((.HostConfig.PortBindings // {}) | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-quaesito_quiz"]) and
    any(.Mounts[]; .Destination == "/data" and .RW) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  printf 'Testing %s on %s\n' "$phase" "$(uname -m)"
  python3 -u .github/tests/quaesito/browser.py "$origin" "$phase" "$fixture"
  cache=$(host docker exec "$container" stat -c '%Y:%s' /cache/quaesito.tar.gz)
  if [[ $phase == install ]]; then
    original=$cache
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    [[ "$cache" == "$original" ]]
  fi
done
