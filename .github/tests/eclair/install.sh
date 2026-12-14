#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Eclair verification failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-eclair
fixture="$RUNNER_TEMP/eclair"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec eclair-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Eclair'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password 'disposable-eclair-host' >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null

# Preconfigure only the disposable CI installation. Never fund a real wallet.
host sh -ec '
  dir=/home/umbrel/umbrel/app-data/bitcoin/data/app
  mkdir -p "$dir"
  test ! -f "$dir/settings.json"
  printf "%s\n" "{\"chain\":\"regtest\",\"txindex\":true,\"prune\":0}" > "$dir/settings.json"
  chown -R 1000:1000 /home/umbrel/umbrel/app-data/bitcoin
'
# The Umbrel CLI exits immediately after writing JSON. Writing to a regular
# file inside the host avoids truncated registry output on a Docker pipe.
registry_ready() {
  host sh -ec 'umbreld client appStore.registry.query > /tmp/eclair-registry.json && cat /tmp/eclair-registry.json' |
    jq -e '[.[].apps[].id] | contains(["bitcoin", "denny-eclair"])' >/dev/null
}
for attempt in {1..80}; do
  if registry_ready; then break; fi
  sleep 2
done
registry_ready
echo 'Both apps are visible. Installing Bitcoin Node on a disposable chain.'
umbrel apps.install.mutate --appId bitcoin
btc() { host docker exec bitcoin_app_1 bitcoin-cli -datadir=/data/bitcoin -regtest -rpcconnect=127.0.0.1 -rpcport=8332 "$@"; }
for attempt in {1..90}; do
  if btc getblockchaininfo 2>/dev/null | jq -e '.chain == "regtest"' >/dev/null; then break; fi
  sleep 2
done
btc getblockchaininfo | jq -e '.chain == "regtest" and (.pruned | not)' >/dev/null
btc getnetworkinfo | jq -e '.version >= 320000' >/dev/null
btc getindexinfo | jq -e '.txindex.synced' >/dev/null
echo "Bitcoin Core is running on an isolated chain on $(uname -m)"
btc createwallet control >/dev/null
btc generatetoaddress 105 "$(btc -rpcwallet=control getnewaddress)" >/dev/null
if git grep -nE '(^|[^0-9])(9742|19735)([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-eclair/*' | grep -v 'sha256:'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" >"$fixture/app.json"
jq -e '.requiresHttps and .port == 9742' "$fixture/app.json" >/dev/null
DASHBOARD_PASSWORD=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/app.json")
export DASHBOARD_PASSWORD
node=denny-eclair_node_1
web=denny-eclair_web_1
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
export ECLAIR_ORIGIN="https://$domain:9742"
export UMBREL_CA="$fixture/ca.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n eclair-test -i "$fixture/ca.crt"
wait_node() {
  local wanted=$1
  for i in {1..125}; do
    if host docker exec "$node" cat /view/status.json 2>/dev/null |
      jq -e --arg wanted "$wanted" '.phase==$wanted and .network=="regtest"' >/dev/null; then
      if [[ $wanted == checked ]] || host docker exec "$node" bash /app/cli getinfo 2>/dev/null | jq -e '.network=="regtest"' >/dev/null; then
        echo "Node phase $wanted"
        return
      fi
    fi
    sleep 3
  done
  return 1
}
wait_node checked
host docker exec "$node" test ! -e /state/live
btc listwalletdir | jq -e '[.wallets[].name]==["control"]' >/dev/null
for service in "$node" "$web"; do
  [[ "$(host docker exec "$service" uname -m)" == "$(uname -m)" ]]
  host docker inspect "$service" | jq -e '.[0] | .State.Running and
    .Config.User=="1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.Mounts | all(.Destination != "/var/run/docker.sock"))' >/dev/null
done
host docker inspect "$web" | jq -e '.[0] | (.HostConfig.PortBindings // {} | length == 0) and
  (.Mounts | all(.RW == false)) and (.Config.Env | all(test("BTC_|DASHBOARD_PASSWORD")|not))' >/dev/null
echo 'Enabling regtest through Umbrel app settings'
python3 - <<'PY'
import os
import requests
s = requests.Session()
s.trust_env = False
s.verify = os.environ["UMBREL_CA"]
base = os.environ["ECLAIR_ORIGIN"].rsplit(":", 1)[0]
s.headers["Origin"] = base
for method, params in [
    ("user.login", {"password": "disposable-eclair-host"}),
    ("apps.setSettings", {"appId": "denny-eclair", "environment": [{"name": "ECLAIR_NETWORK", "value": "regtest"}]})
]:
    r = s.post(base + "/trpc/" + method, json=params, timeout=180)
    assert r.ok and "result" in r.json(), (method, r.status_code)
PY
wait_node online
btc -rpcwallet=denny-eclair-regtest getwalletinfo | jq -e '.descriptors and (.private_keys_enabled|not)' >/dev/null
btc -rpcwallet=denny-eclair-regtest listdescriptors | jq -e '.descriptors | length == 4 and all(.active)' >/dev/null

# An independent regtest peer signs using the throwaway control wallet.
host mkdir -p /tmp/peer/live
host docker cp "$node:/state/cache/eclair-node-0.14.9-685cea5-bin.zip" /tmp/peer/release.zip
host docker cp "$node:/app/cli" /tmp/peer/cli
host docker cp "$node:/state/live/eclair.conf" /tmp/peer/initial.json
host sh -ec '
  cd /tmp/peer
  umask 077
  openssl rand -hex 32 | tr -d "\n" > live/api.token
  jq --rawfile pw live/api.token ".eclair.api.password=\$pw | .eclair.api.port=38081 | .eclair.server.port=19736 | .eclair.bitcoind.wallet=\"control\" | .eclair[\"node-alias\"]=\"Regtest peer\"" initial.json > live/eclair.conf
  chown -R 1000:1000 /tmp/peer
'
image=$(host docker inspect "$node" | jq -er '.[0].Config.Image')
network=$(host docker inspect "$node" | jq -er '.[0].NetworkSettings.Networks | keys[0]')
host docker run -d --name peer --user 1000:1000 --network "$network" -v /tmp/peer:/peer -w /peer \
  -e STATE=/peer -e ECLAIR_API_PORT=38081 --entrypoint bash "$image" -ec '
  jar xf release.zip eclair-node-0.14.9-685cea5/lib
  exec java -XX:-UseBASE64Intrinsics -XX:ActiveProcessorCount=2 -Xmx600m -Declair.datadir=/peer/live -cp "eclair-node-0.14.9-685cea5/lib/*" fr.acinq.eclair.Boot' >/dev/null
for i in {1..75}; do
  if host docker exec peer bash /peer/cli getinfo 2>/dev/null | jq -e '.network=="regtest"' >/dev/null; then break; fi
  sleep 2
done
peer_id=$(host docker exec peer bash /peer/cli getinfo | jq -er .nodeId)
ip() { host docker inspect "$1" | jq -er '.[0].NetworkSettings.Networks[].IPAddress' | head -1; }
export PEER="$peer_id@$(ip peer):19736"
python3 .github/tests/eclair/browser.py install
host docker exec "$node" test -s /state/live/regtest/eclair.sqlite.bak
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_node online
node_id=$(host docker exec "$node" bash /app/cli getinfo | jq -er .nodeId)
export NODE_URI="$node_id@$(ip "$node"):19735"
python3 .github/tests/eclair/browser.py restart
