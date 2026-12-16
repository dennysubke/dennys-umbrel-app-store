#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Miningpool Observer check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-miningpool-observer
fixture="$RUNNER_TEMP/miningpool-observer"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec miningpool-observer-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec miningpool-observer-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(8349)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-miningpool-observer/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Miningpool Observer'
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
  host sh -ec 'umbreld client appStore.registry.query > /tmp/miningpool-observer-registry.json && cat /tmp/miningpool-observer-registry.json' |
    jq -e '[.[].apps[].id] | contains(["bitcoin", "denny-miningpool-observer"])' >/dev/null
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

# Two mature, wallet-free P2WSH outputs with a single OP_TRUE witness script.
# Serialize each witness for the single input between the outputs and locktime.
blocks=$(btc generatetodescriptor 102 'raw(00204ae81572f06e1b88fd5ced7a1a000945432e83e1551e6f721ee9c00b8cc33260)')
dest=$(btc decodescript 00141111111111111111111111111111111111111111 | jq -er .address)
spend() {
  local txid
  txid=$(btc getblock "$(jq -er ".[$1]" <<<"$blocks")" | jq -er '.tx[0]')
  local tx
  tx=$(btc createrawtransaction "[{\"txid\":\"$txid\",\"vout\":0}]" "{\"$dest\":$2}")
  echo "${tx:0:8}0001${tx:8:-8}010151${tx: -8}"
}
shared=$(btc sendrawtransaction "$(spend 0 49.9999)")
missing=$(btc sendrawtransaction "$(spend 1 49.9999)")
alternate=$(spend 1 49.9998)
btc getblocktemplate '{"rules":["segwit","taproot"]}' | jq -e '.transactions | length == 2' >/dev/null
install_app "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.port == 8349' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n miningpool-observer-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

sql() { host docker exec "${app}_db_1" psql -XAt -U postgres -d observations -c "$1"; }
wait_for_template() {
  for attempt in {1..100}; do
    if host docker logs "${app}_daemon_1" 2>&1 | grep -F 'height 103 | 2 tx' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
wait_for_template
# Include one template transaction and replace the other with a competing spend.
block_hash=$(btc generateblock 'raw(51)' "[\"$shared\",\"$alternate\"]" | jq -er .hash)
for attempt in {1..50}; do
  if [[ $(sql 'SELECT count(*) FROM conflicting_transactions') = 1 ]]; then break; fi
  sleep 2
done
check_app() {
  local s name arch image
  case "$(uname -m)" in x86_64) arch=amd64 ;; aarch64) arch=arm64 ;; *) exit 1 ;; esac
  for s in daemon web db; do
    name="${app}_${s}_1"
    for attempt in {1..60}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name") == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] | .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    if [[ $s != db ]]; then
      host docker image inspect "$image" | jq -e '.[0].Config.Labels["org.opencontainers.image.source"] ==
        "https://github.com/dennysubke/miningpool-observer-umbrel"' >/dev/null
      host docker inspect "$name" | jq -e '.[0] | .HostConfig.ReadonlyRootfs and
        .Config.User == "1000:1000" and .HostConfig.CapDrop == ["ALL"]' >/dev/null
      host docker exec "$name" sh -ec 'test "$(stat -c %a /tmp/*.toml)" = 600'
    fi
  done
  host docker inspect "${app}_web_1" | jq -e '.[0].Config.Env | all(.[]; startswith("RPC_") | not)' >/dev/null
  test "$(sql "SELECT has_table_privilege('dashboard', 'block', 'SELECT'), has_table_privilege('dashboard', 'block', 'INSERT'), has_table_privilege('dashboard', 'block', 'UPDATE')")" = 't|f|f'
  test "$(sql "SELECT encode(hash,'hex'),shared_tx,missing_tx,extra_tx FROM block WHERE height=103")" = "$block_hash|1|1|2"
  test "$(sql 'SELECT count(*) FROM conflicting_transactions')" = 1
  echo "Verified $arch images, dedicated image source, persistent transaction comparison, conflict and read-only web role."
  printf '%s\n' "$password" | python3 -u .github/tests/miningpool-observer/browser.py "$domain" "$block_hash"
}
check_app
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_app
echo "Verified restart and history on $(uname -m)"
