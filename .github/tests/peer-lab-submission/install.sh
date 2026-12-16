#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Peer Lab check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=peer-lab
fixture="$RUNNER_TEMP/peer-lab"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec peer-lab-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec peer-lab-host umbreld client "$@"; }

cp -r "candidate/$app" "$repo/"
printf 'id: peer\nname: Peer Lab submission\n' > "$repo/umbrel-app-store.yml"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Peer Lab'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/peer-lab-submission/store.cjs "$fixture" &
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
  host sh -ec 'umbreld client appStore.registry.query > /tmp/peer-lab-registry.json && cat /tmp/peer-lab-registry.json' |
    jq -e '[.[].apps[].id] | contains(["bitcoin", "peer-lab"])' >/dev/null
}
for attempt in {1..80}; do
  if registry_ready; then break; fi
  sleep 2
done
registry_ready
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

install_app bitcoin
btc() { host docker exec bitcoin_app_1 bitcoin-cli -datadir=/data/bitcoin -regtest -rpcconnect=127.0.0.1 -rpcport=8332 "$@"; }
for attempt in {1..100}; do
  if btc getblockchaininfo 2>/dev/null | jq -e '.chain == "regtest"' >/dev/null; then break; fi
  sleep 2
done
btc getblockchaininfo | jq -e '.chain == "regtest" and (.pruned | not)' >/dev/null

# Start with a current regtest tip so the measured block is outside initial sync.
btc generatetodescriptor 1 'raw(51)' >/dev/null
btc getblockchaininfo | jq -e '.blocks == 1 and (.initialblockdownload | not)' >/dev/null
install_app "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.id == "peer-lab" and .port == 8795 and .version == "1.5.0"' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n peer-lab-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

check_services() {
  local s name arch image
  case "$(uname -m)" in x86_64) arch=amd64 ;; aarch64) arch=arm64 ;; *) exit 1 ;; esac
  for s in dashboard peers peer-profiler relay-profiler stratum-race; do
    name="${app}_${s}_1"
    for attempt in {1..60}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name") == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] | .State.Health.Status == "healthy" and
      .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
      .Config.User == "1000:1000" and .HostConfig.CapDrop == ["ALL"] and
      (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock" and (.Destination | contains("bitcoin") | not))' >/dev/null
    if host docker logs "$name" 2>&1 | grep -Eq '\[ERROR\]|panic:|^Fatal error:'; then
      echo "Unexpected errors in $s logs" >&2
      exit 1
    fi
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  echo "All five Peer Lab services healthy on $arch"
}

check_services
block_hash=$(btc generatetodescriptor 1 'raw(51)' | jq -er '.[0]')
check_browser() {
  printf '%s\n' "$password" | python3 -u .github/tests/peer-lab-submission/browser.py "$domain" "$block_hash"
}
check_browser
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_services
check_browser
echo "Verified Peer Lab block history across restart on $(uname -m)"
