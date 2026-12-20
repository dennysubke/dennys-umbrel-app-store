#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "jitsi-meet check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-jitsi-meet
fixture="$RUNNER_TEMP/jitsi-meet"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec jitsi-meet-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec jitsi-meet-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(18945|18946)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-jitsi-meet/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install jitsi-meet'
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
       timeout 12 docker exec jitsi-meet-host umbreld client user.exists.query >/dev/null 2>&1; then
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
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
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
  grep -Eiv 'password|secret|token|key|authorization' "$fixture/install.log" |
    tail -40 | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' >&2 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.port == 18945' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n jitsi-meet-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 18945 and .requiresHttps) | .credentials | select(.defaultUsername == "host" and (.defaultPassword | length) == 64)' > "$fixture/credentials.json"
echo "::add-mask::$(jq -r .defaultPassword "$fixture/credentials.json")"

ready() {
  local name image service
  for service in prosody jvb jicofo web; do
    name="${app}_${service}_1"
    for attempt in {1..70}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
      sleep 2
    done
    echo "Checking $service on $arch"
    host docker inspect "$name" | jq -e '.[0] |
      .State.Health.Status == "healthy" and .Config.User == "s6" and
      .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
      .HostConfig.CapDrop == ["ALL"] and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock") and
      (if .Name == "/denny-jitsi-meet_jvb_1" then
         (.HostConfig.PortBindings | keys == ["18946/udp"]) and
         .HostConfig.PortBindings["18946/udp"][0].HostPort == "18946"
       else (.HostConfig.PortBindings // {} | length == 0) end)' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  curl -fsS --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --retry 5 --retry-all-errors \
    "https://$domain:18945/config.js" -o "$fixture/config.js"
  grep -q 'guest.meet.jitsi' "$fixture/config.js"
  grep -q "wss://$domain:18945/xmpp-websocket" "$fixture/config.js"
  ! grep -Fqf <(jq -r .defaultPassword "$fixture/credentials.json") "$fixture/config.js" || exit 1
}
account_check() {
  host docker exec "${app}_prosody_1" sha256sum /var/lib/prosody/data/meet%2ejitsi/accounts/host.dat
}
ready
account=$(account_check)

# Keep the two browsers on the same path as an ordinary LAN client. Block
# direct sends to the bridge container before Docker's host port translation.
bridge="${app}_jvb_1"
export MEET_LAN_IP
MEET_LAN_IP=$(host docker exec "$bridge" printenv JVB_ADVERTISE_IPS)
[[ $MEET_LAN_IP =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]
mapfile -t internal_ips < <(host docker inspect "$bridge" | jq -r '.[0].NetworkSettings.Networks[].IPAddress')
[[ ${#internal_ips[@]} == 2 ]]
bridge_filter() {
  local address
  for address in "${internal_ips[@]}"; do
    sudo iptables -t raw "$1" OUTPUT -p udp --dport 18946 -d "$address" -j DROP
  done
}
trap 'bridge_filter -D || true; kill "$server_pid" 2>/dev/null || true' EXIT
bridge_filter -I
python3 -u .github/tests/jitsi-meet/browser.py "$domain" initial
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
ready
test "$(account_check)" = "$account"
python3 -u .github/tests/jitsi-meet/browser.py "$domain" restart
echo "Verified Jitsi Meet on $arch"
