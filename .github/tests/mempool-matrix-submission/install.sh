#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Mempool Matrix check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=mempool-matrix
fixture="$RUNNER_TEMP/mempool-matrix"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec mempool-matrix-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec mempool-matrix-host umbreld client "$@"; }

cp -r "candidate/$app" "$repo/"
printf 'id: mempool\nname: Mempool Matrix test\n' > "$repo/umbrel-app-store.yml"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Mempool Matrix'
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

# Preconfigure only the disposable CI installation. Never fund a real wallet.
host sh -ec '
  dir=/home/umbrel/umbrel/app-data/bitcoin/data/app
  mkdir -p "$dir"
  test ! -f "$dir/settings.json"
  printf "%s\n" "{\"chain\":\"regtest\",\"txindex\":false,\"prune\":0}" > "$dir/settings.json"
  chown -R 1000:1000 /home/umbrel/umbrel/app-data/bitcoin
'
# The Umbrel CLI exits immediately after writing JSON. Writing to a regular
# file inside the host avoids truncated registry output on a Docker pipe.
registry_ready() {
  host sh -ec 'umbreld client appStore.registry.query > /tmp/mempool-matrix-registry.json && cat /tmp/mempool-matrix-registry.json' |
    jq -e '[.[].apps[].id] | contains(["bitcoin", "electrs", "mempool", "mempool-matrix"])' >/dev/null
}
for attempt in {1..80}; do
  if registry_ready; then break; fi
  sleep 2
done
registry_ready
# Exercise the official dependency chain and service discovery. A regtest
# chain cannot supply historical mainnet data, so use a local API for UI checks.
install_app() {
  local target=$1 status
  # Umbrel rolls back a failed image pull. Retry only transient registry
  # failures, never a migration, startup failure or timed-out CLI operation.
  for attempt in 1 2 3; do
    echo "Installing $target on $(uname -m), attempt $attempt"
    if umbrel apps.install.mutate --appId "$target" >"$fixture/install.log" 2>&1; then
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
  echo "Umbrel installed $target"
}
for target in bitcoin electrs mempool "$app"; do install_app "$target"; done
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .id == "mempool-matrix" and .version == "1.0.7" and .port == 3034 and (.credentials.password | length >= 10)' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n mempool-matrix-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  local container="${app}_$1_1"
  for attempt in {1..150}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].RestartCount > 3' >/dev/null; then
      echo "Service stopped repeatedly" >&2
      return 1
    fi
    sleep 2
  done
  return 1
}



check_app() {
  local container="${app}_web_1" arch image
  case $(uname -m) in
    x86_64) arch=amd64 ;;
    aarch64) arch=arm64 ;;
    *) exit 1 ;;
  esac
  ready web
  host docker inspect "$container" | jq -e '.[0] |
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    .HostConfig.CapDrop == ["ALL"] and .Config.User == "1000:1000" and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    any(.Mounts[]; .Destination == "/data" and .RW) and
    all(.Config.Env[]; startswith("APP_BITCOIN_") | not)' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  echo "Verified native $arch image, read-only root and persistent data mount"
  if host docker logs "$container" 2>&1 | grep -Ei 'EACCES|EROFS|permission denied|uncaught exception|out of memory' > /dev/null; then
    echo "Unexpected startup error in web logs" >&2
    exit 1
  fi
  host docker exec "$container" node -e '
    const url = process.env.MEMPOOL_API_URL;
    if (url !== "http://10.21.21.26:3006/api") process.exit(1);
    fetch(new URL("/", url), {signal: AbortSignal.timeout(15000)})
      .then(r => {if (!r.ok) throw Error(r.status); console.log("Reached local mempool frontend")})'
  # Loopback only. No extra published ports or test code in the app package.
  host docker exec -d "$container" node -e "$(cat .github/tests/mempool-matrix/source.cjs)"
  for attempt in {1..15}; do
    if host docker exec "$container" node -e 'fetch("http://127.0.0.1:3080/api/mempool").then(r=>process.exit(r.ok?0:1))' 2>/dev/null; then break; fi
    sleep 1
  done
  test "$(host docker inspect -f '{{.RestartCount}}' "$container")" = 0
  { printf '%s\n' "$password"; jq -er '.credentials.password' "$fixture/details.json"; } |
    python3 -u .github/tests/mempool-matrix-submission/browser.py "$domain" "$1"
  host docker exec "$container" sh -ec 'test "$(stat -c %a /data/runtime-config.json)" = 600 && test -s /data/runtime-config.json'
}

check_app install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_app restart
container="${app}_web_1"
test "$(host docker exec "$container" printenv MEMPOOL_HISTORY_RETENTION_DAYS)" = 30
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"MEMPOOL_HISTORY_RETENTION_DAYS","value":"7"}]' >/dev/null
for attempt in {1..120}; do
  if [[ "$(host docker exec "$container" printenv MEMPOOL_HISTORY_RETENTION_DAYS 2>/dev/null || true)" == 7 ]]; then break; fi
  sleep 2
done
ready web
test "$(host docker exec "$container" printenv MEMPOOL_HISTORY_RETENTION_DAYS)" = 7
host docker exec "$container" sh -ec 'test -s /data/runtime-config.json && test -d /data/mempool-history'
echo 'Verified the Umbrel retention setting changed from 30 days to 7'
echo "Verified Mempool Matrix on $(uname -m)"
