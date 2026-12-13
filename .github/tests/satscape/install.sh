#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Satscape verification failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-satscape
fixture="$RUNNER_TEMP/satscape"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec satscape-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Satscape'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password 'disposable-satscape-host' >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null

# Preconfigure only the disposable CI installation. Never fund a real wallet.
host sh -ec '
  dir=/home/umbrel/umbrel/app-data/bitcoin/data/app
  mkdir -p "$dir"
  test ! -f "$dir/settings.json"
  printf "%s\n" "{\"chain\":\"regtest\",\"txindex\":false,\"prune\":1}" > "$dir/settings.json"
  chown -R 1000:1000 /home/umbrel/umbrel/app-data/bitcoin
'
# The Umbrel CLI exits immediately after writing JSON. Writing to a regular
# file inside the host avoids truncated registry output on a Docker pipe.
registry_ready() {
  host sh -ec 'umbreld client appStore.registry.query > /tmp/satscape-registry.json && cat /tmp/satscape-registry.json' |
    jq -e '[.[].apps[].id] | contains(["bitcoin", "denny-satscape"])' >/dev/null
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
btc getblockchaininfo | jq -e '.chain == "regtest" and .pruned' >/dev/null
echo 'Bitcoin Core is running in pruned regtest mode.'
btc createwallet satscape-test >/dev/null
btc generatetoaddress 105 "$(btc getnewaddress)" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.port == 8962' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
export SATSCAPE_ORIGIN="https://$domain:8962"
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n satscape-test -i "$fixture/ca.crt"

check() {
  for attempt in {1..60}; do
    code=$(curl --noproxy '*' -s --max-time 5 --cacert "$fixture/ca.crt" -o /dev/null -w "%{http_code}" "$SATSCAPE_ORIGIN/" || true)
    if [[ $code == 302 ]] && host docker exec denny-satscape_web_1 wget -qO- http://127.0.0.1:8080/api/state 2>/dev/null |
      jq -e '.chain == "regtest" and .status == "live" and .zmq' >/dev/null; then break; fi
    sleep 2
  done
  echo "HTTPS status before login after $1 is $code"
  host docker exec denny-satscape_web_1 wget -qO- http://127.0.0.1:8080/api/state |
    jq -e '{status, chain, zmq, height} | select(.chain == "regtest" and .status == "live" and .zmq)'
  host docker inspect denny-satscape_web_1 | jq -e '.[0] | .State.Running and
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    (.HostConfig.Privileged == false) and (.HostConfig.PortBindings // {} | length == 0) and
    (.Mounts | all(.RW == false))' >/dev/null
  [[ "$(host docker exec denny-satscape_web_1 uname -m)" == "$(uname -m)" ]]
  python3 .github/tests/satscape/browser.py "$1"
}
check install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check restart
