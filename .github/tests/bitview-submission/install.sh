#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Bitview check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=bitview
fixture="$RUNNER_TEMP/bitview"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec bitview-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec bitview-host umbreld client "$@"; }

cp -r "candidate/$app" "$repo/"
printf 'id: bitview\nname: Bitview submission\n' > "$repo/umbrel-app-store.yml"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Bitview'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/bitview-submission/store.cjs "$fixture" &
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
  host sh -ec 'umbreld client appStore.registry.query > /tmp/bitview-registry.json && cat /tmp/bitview-registry.json' |
    jq -e '[.[].apps[].id] | contains(["bitcoin", "bitview"])' >/dev/null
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
btc createwallet fixture >/dev/null
address=$(btc -rpcwallet=fixture getnewaddress)
btc generatetoaddress 150 "$address" >/dev/null
install_app "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.id == "bitview" and .version == "0.14.0" and .requiresHttps and .port == 3113' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n bitview-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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
    any(.Mounts[]; .Destination == "/blocks" and (.RW | not) and (.Source | endswith("/regtest/blocks")))' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  echo "Verified native $arch image, read-only root and persistent data mount"
  printf '%s\n' "$password" | python3 -u .github/tests/bitview-submission/browser.py "$domain" "$(btc getblockcount)" "$(btc getbestblockhash)"
  host docker exec "$container" sh -ec '
    test "$(stat -c %a /run/bitview/rpc.cookie)" = 600
    test -d /data/index/regtest/plugins
    test "$(find /data/cache -name "*.gz" | wc -l)" = 1
    test ! -f /blocks/bitcoin.conf
    /run/bitview/bitviewd --version
  '
}
check_app
# The next block is produced with Bitview stopped. Check catch-up and reuse
# of the verified binary and index across a real Umbrel container recreation.
marker() { host docker exec bitview_web_1 sh -ec 'stat -c "%i:%Y" /data/cache/*.gz; stat -c "%i" /data/index/regtest/plugins'; }
before=$(marker)
umbrel apps.stop.mutate --appId "$app"
btc generatetoaddress 1 "$address" >/dev/null
umbrel apps.start.mutate --appId "$app"
check_app
test "$before" = "$(marker)"
echo "Verified Bitview install, restart and chain catch-up on $(uname -m)"

container=bitview_web_1
test "$(host docker exec "$container" printenv SITE_URL)" = "https://$domain:3113"
test "$(host docker exec "$container" printenv BITVIEW_CACHE_MIB)" = 1024
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"BITVIEW_CACHE_MIB","value":"512"}]' >/dev/null
for attempt in {1..120}; do
  if [[ "$(host docker exec "$container" printenv BITVIEW_CACHE_MIB 2>/dev/null || true)" == 512 ]]; then break; fi
  sleep 2
done
ready web
test "$(host docker exec "$container" printenv BITVIEW_CACHE_MIB)" = 512
check_app
test "$before" = "$(marker)"
host docker exec "$container" node -e '
  const fs = require("node:fs")
  const pid=fs.readdirSync("/proc").find(p=>/^\d+$/.test(p)&&fs.readFileSync("/proc/"+p+"/comm","utf8").trim()==="bitviewd")
  const args=fs.readFileSync("/proc/"+pid+"/cmdline","utf8").split("\0")
  if(args[args.indexOf("--cachebudget")+1]!=="536870912" || args.includes("--rpcpassword"))process.exit(1)'
if host docker logs "$container" 2>&1 | grep -iqE 'fatal error|panicked at|bitviewd exited|startup failed'; then
  echo 'Unexpected error in Bitview logs' >&2
  exit 1
fi
echo 'Verified the LAN origin, cache setting, daemon arguments and persistent state after restart'
