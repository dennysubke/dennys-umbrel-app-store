#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Rybbit check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-rybbit
container=${app}_gateway_1
fixture="$RUNNER_TEMP/rybbit"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec rybbit-host "$@"; }
umbrel() { timeout --kill-after=5s 1000 docker exec rybbit-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18494([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-rybbit/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Rybbit'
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
jq -e '.requiresHttps and .port == 18494' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n rybbit-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
read_events() {
  host docker exec "${app}_clickhouse_1" sh -ec \
    'clickhouse-client --password "$CLICKHOUSE_PASSWORD" --database analytics --query "$1"' \
    _ "SELECT count() FROM events WHERE type='pageview' AND pathname='/rybbit-test'"
}
account_password=$(openssl rand -hex 20)
for phase in install restart; do
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then break; fi
    sleep 2
  done
  for service in gateway backend client clickhouse postgres redis; do
    name="${app}_${service}_1"
    host docker inspect "$name" | jq -e '.[0] |
      .State.Running and (.State.Health == null or .State.Health.Status == "healthy") and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      all(.NetworkSettings.Networks | keys[]; startswith("denny-rybbit_")) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
  printf '%s\n' "$password" "$account_password" | python3 -u .github/tests/rybbit/browser.py "$domain" "$phase" "$fixture"
  host docker logs "${app}_client_1" > "$fixture/client.log" 2>&1
  if grep -Fq 'Failed to parse URL from /api/auth/get-session' "$fixture/client.log"; then
    echo "The Rybbit server-side session check used a relative URL" >&2
    exit 1
  fi
  for attempt in {1..30}; do
    if [[ $(read_events) -ge 1 ]]; then break; fi
    sleep 2
  done
  test "$(read_events)" -ge 1
  echo "Confirmed the test pageview in ClickHouse after $phase"
  if [[ $phase == install ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"DISABLE_SIGNUP","value":"true"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done
echo "Verified Rybbit on $arch"
