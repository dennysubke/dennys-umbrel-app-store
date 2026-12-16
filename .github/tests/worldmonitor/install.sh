#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "World Monitor check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-worldmonitor
container=${app}_web_1
fixture="$RUNNER_TEMP/worldmonitor"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec worldmonitor-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec worldmonitor-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])7937([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-worldmonitor/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install World Monitor'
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
jq -e '.requiresHttps and .port == 7937' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n worldmonitor-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
redis() { host docker exec "${app}_redis_1" redis-cli --raw "$@"; }
ready() {
  local unit=$1
  for attempt in {1..50}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$unit" 2>/dev/null) == healthy ]]; then
      return 0
    fi
    sleep 3
  done
  echo "Timed out waiting for $unit" >&2
  return 1
}
for phase in install restart; do
  for service in redis redis-rest relay web seeders; do
    unit="${app}_${service}_1"
    if [[ $service != seeders ]]; then ready "$unit"; fi
    image=$(host docker inspect -f '{{.Image}}' "$unit")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$unit" | jq -e '.[0] | .State.Running and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      (.HostConfig.CapDrop | map(ascii_upcase | sub("^CAP_"; "")) == ["ALL"]) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  done
  host docker inspect "$container" | jq -e '.[0].NetworkSettings.Networks | keys == ["denny-worldmonitor_backend","denny-worldmonitor_frontend"]' >/dev/null
  host docker inspect "${app}_redis_1" | jq -e '.[0].NetworkSettings.Networks | keys == ["denny-worldmonitor_database"]' >/dev/null
  host docker exec "$container" node -e '
    const env = process.env
    const keys = [env.RELAY_SHARED_SECRET, env.WM_SESSION_SECRET, env.INCIDENTS_CURSOR_SECRET, env.UPSTASH_REDIS_REST_TOKEN]
    if (new Set(keys).size !== 4 || keys.some(k => !k || k.length < 32)) process.exit(1)
    fetch(env.UPSTASH_REDIS_REST_URL + "/ping").then(async r => {
      if (r.ok) throw Error("Redis REST accepted anonymous request")
      const pong = await fetch(env.UPSTASH_REDIS_REST_URL + "/ping", {headers: {Authorization: "Bearer " + env.UPSTASH_REDIS_REST_TOKEN}})
      if ((await pong.json()).result !== "PONG") throw Error("Redis REST unavailable")
      if (!(await fetch(env.WS_RELAY_URL + "/health")).ok) throw Error("Relay unavailable")
    })'
  host docker exec "${app}_seeders_1" sh -ec 'test -r /app/umbrel-seed.sh && test -x /app/seeders-loop.sh && test "$SEED_PROFILE" = home'
  printf '%s\n' "$password" | python3 -u .github/tests/worldmonitor/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    test "$(redis SET umbrel-ci:restart "$arch")" = OK
    test "$(redis SAVE)" = OK
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    test "$(redis GET umbrel-ci:restart)" = "$arch"
  fi
done
echo "Verified World Monitor on $arch"
