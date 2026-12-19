#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Ashigaru Desktop check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-ashigaru-desktop
container=${app}_web_1
fixture="$RUNNER_TEMP/ashigaru-desktop"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ashigaru-desktop-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec ashigaru-desktop-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])18504([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-ashigaru-desktop/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Ashigaru Desktop'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# A slow or failed boot must be detected before account creation. While the
# host is still empty, retry the Umbrel daemon once. Never reset an app test.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec ashigaru-desktop-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel; then
  echo 'The empty test host is still unavailable. Restarting its Umbrel service.'
  host systemctl is-active docker umbrel || true
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel; then
    host systemctl --failed --no-pager || true
    host journalctl -u umbrel --no-pager -p warning -n 25 || true
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
# Use the host's own builder so Umbrel reuses the layers. Its installation
# RPC only reports an exit code for a failed build, hiding verification errors.
tar -C "$app/hooks/build" -cf - . | docker exec -i ashigaru-desktop-host \
  docker build --progress=plain -t ashigaru-desktop-ci -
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
  host journalctl -u umbrel --no-pager -o cat -n 600 |
    grep -Ei '=> ERROR|failed to solve|failed to build|exit code|failed to pull|Error response from daemon|unable to find image' |
    tail -25 | cut -c1-300 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18504' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n ashigaru-desktop-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..100}; do
    if host docker inspect "${app}_web_1" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

profile=/config/Ashigaru
check_desktop() {
  ready
  [[ $(web uname -m) == "$(uname -m)" ]]
  # The JRE can report cgroup warnings on stdout before the version.
  web /opt/ashigaru/bin/Ashigaru --version | tee "$fixture/version"
  grep -Fxq "Ashigaru Desktop 2.0.1" "$fixture/version"
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-ashigaru-desktop_desktop"]) and
    (.Mounts | any(.Destination == "/config" and .RW)) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  web pgrep -u 1000 -f '^/opt/ashigaru/bin/Ashigaru --dir /config/Ashigaru$' >/dev/null
  [[ $(web stat -c '%u:%a' "$profile") == 1000:700 ]]
  [[ $(web stat -c '%u:%a' "$profile/config") == 1000:600 ]]
  echo "Checking offline defaults and profile permissions"
  web jq -e '.mode == "OFFLINE" and .serverType == "PUBLIC_ELECTRUM_SERVER" and
    .publicElectrumServer == null and .electrumServer == null and .exchangeSource == "NONE" and
    .feeRatesSource == "ELECTRUM_SERVER" and .updateCheckConsent == false and
    .swapsEnabled == false and .loadRecentWallets == false' "$profile/config" >/dev/null
  web sh -ec 'test ! -e /var/tmp/nginx/term.conf && test ! -e /var/tmp/nginx/fmgr.conf'
  web awk '$4 == "0A" && $2 ~ /:170C$/ {bad = 1} END {exit bad}' /proc/net/tcp /proc/net/tcp6
  echo "Checking the HTTPS sign-in redirect and authenticated session"
  [[ $(curl --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --max-time 10 -sS -o /dev/null -w '%{http_code}' "https://$domain:18504/") == 302 ]]
  printf '%s' "$password" | python3 -u .github/tests/ashigaru-desktop/browser.py "$domain"
  # Check that JavaFX has mapped the actual main window, not just a splash screen.
  for attempt in {1..60}; do
    if host docker exec --user 1000:1000 "$container" sh -ec '
      proc=$(pgrep -o -f "^/opt/ashigaru/bin/Ashigaru ")
      setting() { tr "\000" "\n" < "/proc/$proc/environ" | sed -n "s/^$1=//p"; }
      export DISPLAY="$(setting DISPLAY)" HOME=/config
      auth=$(setting XAUTHORITY)
      if [ -n "$auth" ]; then export XAUTHORITY="$auth"; fi
      xwininfo -root -tree
    ' >"$fixture/windows" && grep -Eq '"Ashigaru Desktop [^"]*".* [1-9][0-9]{3}x[0-9]{3,4}[+-]' "$fixture/windows"; then
      echo "Ashigaru desktop window is open"
      return 0
    fi
    sleep 1
  done
  head -40 "$fixture/windows"
  return 1
}

check_desktop
image=$(host docker inspect "$container" -f '{{.Image}}')
gateway=$(web getent ahostsv4 umbrel-node | awk 'NR==1 {print $1}')
[[ $gateway =~ ^[0-9.]+$ ]]
host docker exec --user 1000:1000 "$container" touch "$profile/restart-test"
# Limit the test endpoint to Docker's bridge address. It only answers server.version.
python3 -u .github/tests/sparrow/electrum.py "$gateway" "$fixture" &
electrum_pid=$!
trap 'kill "$server_pid" "$electrum_pid" 2>/dev/null || true' EXIT
for attempt in {1..20}; do [[ -f $fixture/listening ]] && break; sleep 1; done
test -f "$fixture/listening"
umbrel apps.stop.mutate --appId "$app"
data=/home/umbrel/umbrel/app-data/denny-ashigaru-desktop/data/Ashigaru
host cat "$data/config" | jq '.hideEmptyUsedAddresses = true' > "$fixture/config"
docker exec -i ashigaru-desktop-host sh -ec 'cat > "$1"' ci "$data/config" < "$fixture/config"
umbrel apps.start.mutate --appId "$app"
check_desktop
web test -f "$profile/restart-test"
web jq -e '.hideEmptyUsedAddresses' "$profile/config" >/dev/null
[[ $(host docker inspect "$container" -f '{{.Image}}') == "$image" ]]
test ! -e "$fixture/connected"
echo "Verified offline startup, HTTPS, login, desktop isolation and persisted settings on $(uname -m)"
umbrel apps.stop.mutate --appId "$app"
# Keep public network services out of CI. The test proxy has no listener.
# The same-host Electrs connection must be direct even when a proxy is set.
host cat "$data/config" | jq '.mode = "ONLINE" | .serverType = "ELECTRUM_SERVER" |
  .isFirstRun = false | .electrumServer = "tcp://umbrel-node:50001" |
  .useProxy = true | .proxyServer = "127.0.0.1:19050"' > "$fixture/config"
docker exec -i ashigaru-desktop-host sh -ec 'cat > "$1"' ci "$data/config" < "$fixture/config"
umbrel apps.start.mutate --appId "$app"
ready
for attempt in {1..45}; do [[ -f $fixture/subscribed ]] && break; sleep 1; done
test -f "$fixture/subscribed"
echo "Ashigaru reached the local Electrum endpoint and requested headers on $(uname -m)"
