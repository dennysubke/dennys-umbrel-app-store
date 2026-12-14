#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Wasabi Wallet check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-wasabi-wallet
container=${app}_web_1
fixture="$RUNNER_TEMP/wasabi-wallet"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec wasabi-wallet-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec wasabi-wallet-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])18277([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-wasabi-wallet/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Wasabi Wallet'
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
jq -e '.requiresHttps and .port == 18277' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n wasabi-wallet-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..100}; do
    if host docker inspect "${app}_web_1" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

profile=/config/Wasabi
check_desktop() {
  ready
  [[ $(web uname -m) == "$(uname -m)" ]]
  [[ $(web /opt/wasabi/wassabee --version) == "Wasabi GUI 2.8.5" ]]
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-wasabi-wallet_desktop"]) and
    (.Mounts | any(.Destination == "/config" and .RW)) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  web pgrep -u 1000 -x wassabee >/dev/null
  [[ $(web stat -c '%u:%a' "$profile") == 1000:700 ]]
  [[ $(web stat -c '%u:%a' "$profile/Config.json") == 1000:600 ]]
  web jq -e '.UseTor == "Enabled" and (.JsonRpcServerEnabled | not) and
    (.DownloadNewVersion | not) and .BitcoinRpcEndPoint == ""' "$profile/Config.json" >/dev/null
  web sh -ec 'test ! -e /var/tmp/nginx/term.conf && test ! -e /var/tmp/nginx/fmgr.conf'
  web test -s /opt/wasabi/LICENSE.Wasabi
  # Reject any listening VNC or wallet RPC socket on 5900 or 37128.
  web awk '$4 == "0A" && $2 ~ /:(170C|9108)$/ {bad = 1} END {exit bad}' /proc/net/tcp /proc/net/tcp6
  [[ $(curl --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --max-time 10 -sS -o /dev/null -w '%{http_code}' "https://$domain:18277/") == 302 ]]
  printf '%s' "$password" | python3 -u .github/tests/wasabi-wallet/browser.py "$domain"
  for attempt in {1..35}; do
    if web pgrep -u 1000 -x tor >/dev/null; then break; fi
    sleep 1
  done
  web pgrep -u 1000 -x tor >/dev/null
  web test -s "$profile/UiConfig.json"
  web sh -ec 'test -z "$(find /config/Wasabi/Wallets -name "*.json" -print -quit)"'
}
check_desktop
web jq -r .JsonRpcUser "$profile/Config.json" >"$fixture/id"
host docker exec --user 1000:1000 "$container" touch "$profile/restart-test"
image=$(host docker inspect "$container" -f '{{.Image}}')
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_desktop
web test -f "$profile/restart-test"
web jq -r .JsonRpcUser "$profile/Config.json" | cmp - "$fixture/id"
[[ $(host docker inspect "$container" -f '{{.Image}}') == "$image" ]]
echo "Verified standalone installation, Tor, HTTPS access and restart on $(uname -m)"

# Only the disposable host sees this profile. Do not generate any wallet or funds.
host sh -ec '
  dir=/home/umbrel/umbrel/app-data/bitcoin/data/app
  mkdir -p "$dir"
  test ! -f "$dir/settings.json"
  printf "%s\n" "{\"chain\":\"regtest\",\"blockfilterindex\":true,\"prune\":0}" > "$dir/settings.json"
  chown -R 1000:1000 /home/umbrel/umbrel/app-data/bitcoin
'
umbrel apps.install.mutate --appId bitcoin
btc() { host docker exec bitcoin_app_1 bitcoin-cli -datadir=/data/bitcoin -regtest -rpcconnect=127.0.0.1 -rpcport=8332 "$@"; }
for attempt in {1..90}; do
  if btc getblockchaininfo 2>/dev/null | jq -e '.chain == "regtest"' >/dev/null; then break; fi
  sleep 2
done
btc getblockchaininfo | jq -e '.chain == "regtest"' >/dev/null
echo "Umbrel Bitcoin Node is ready on regtest."
btc logging '["rpc"]' >/dev/null
# Feed the temporary test credentials directly to jq. Never print them.
host sh -ec '
  docker exec bitcoin_app_1 sh -c '\''printf "%s:%s" "$RPC_USER" "$RPC_PASS"'\'' |
    docker exec -i --user 1000:1000 denny-wasabi-wallet_web_1 sh -ec '\''
      cd /config/Wasabi
      umask 077
      jq --rawfile cred /dev/stdin ".BitcoinRpcCredentialString = \$cred | .BitcoinRpcEndPoint = \"http://umbrel-node:8332\"" Config.RegTest.json > regtest.tmp
      mv regtest.tmp Config.RegTest.json
      printf RegTest > network
    '\''
'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
rpc_seen() {
  host docker exec bitcoin_app_1 grep -q 'method=getblockfilter' /data/bitcoin/regtest/debug.log
}
for attempt in {1..60}; do
  if rpc_seen; then break; fi
  sleep 2
done
rpc_seen
web test -d "$profile/BitcoinStore/RegTest"
echo "Wasabi requested block filters from Umbrel Bitcoin Node on regtest."
