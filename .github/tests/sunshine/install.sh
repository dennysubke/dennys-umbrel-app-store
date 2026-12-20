#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "sunshine check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-sunshine
fixture="$RUNNER_TEMP/sunshine"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec sunshine-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec sunshine-host umbreld client "$@"; }

if git grep -nE '(^|[^0-9])(27984|27989|27990|27998|27999|28000|28010)([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-sunshine/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install sunshine'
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
       timeout 12 docker exec sunshine-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.port == 27990' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n sunshine-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
container=${app}_host_1
inside() { host docker exec "$container" "$@"; }
ready() {
  local image
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
    (.HostConfig.PortBindings | keys == ["27984/tcp","27989/tcp","27998/udp","27999/udp","28000/udp","28010/tcp"]) and
    (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
    .Config.User == "1000:1000" and
    (.HostConfig.Devices // [] | length == 0) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    any(.Mounts[]; .Destination == "/home/ubuntu" and .RW) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  inside /opt/desktop/health
  inside xdpyinfo | grep dimensions
  inside pactl list short sinks
  curl -fsS http://127.0.0.1:27989/serverinfo | grep -q '<hostname>Sunshine on Umbrel</hostname>'
}
browse() {
  printf '%s\n%s\n' "$password" "$secret" | python3 -u .github/tests/sunshine/browser.py "$domain" "$1"
}

ready
secret=$(inside printenv INITIAL_PASSWORD)
test -n "$secret"
echo "::add-mask::$secret"
export MOON="$RUNNER_TEMP/moonlight/build/moonlight"
browse initial
"$MOON" list -port 27989 127.0.0.1 | grep -F 'OpenTTD'
for tile in Terminal Net OpenTTD; do
  xvfb-run -a -s '-screen 0 1366x768x24' bash .github/tests/sunshine/stream.sh "$tile"
done
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
ready
inside test -f /home/ubuntu/verified
"$MOON" list -port 27989 127.0.0.1 | grep -F 'Desktop'
browse restart
echo "Verified Sunshine and Moonlight on $arch"
