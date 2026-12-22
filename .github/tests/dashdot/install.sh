#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "dashdot check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-dashdot
fixture="$RUNNER_TEMP/dashdot"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec dashdot-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec dashdot-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28401([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-dashdot/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Dashdot'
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
       timeout 12 docker exec dashdot-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28401' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n dashdot-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

agent="${app}_agent_1"
web="${app}_web_1"
check_app() {
  local name image
  for name in "$agent" "$web"; do
    for attempt in {1..70}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "$name" | jq -e '.[0] |
      .State.Health.Status == "healthy" and
      (.HostConfig.PortBindings | length == 0) and
      all(.Mounts[]; .Source != "/" and (.Source | endswith("docker.sock") | not))' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "$agent" | jq -e '.[0] |
    .HostConfig.Privileged and .HostConfig.PidMode == "host" and .HostConfig.NetworkMode == "none" and
    any(.Mounts[]; .Destination == "/app/config" and .RW and (.Source | endswith("/data/config"))) and
    any(.Mounts[]; .Destination == "/run/dashdot" and .RW)' >/dev/null
  host docker inspect "$web" | jq -e '.[0] |
    .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
    .HostConfig.PidMode != "host" and .HostConfig.CapDrop == ["ALL"] and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | keys == ["denny-dashdot_dashboard"]) and
    any(.Mounts[]; .Destination == "/run/dashdot" and (.RW | not)) and
    all(.Mounts[]; .Destination != "/app/config")' >/dev/null
  host docker exec "$agent" sh -ec 'test -S /run/dashdot/agent.sock && grep -q "^storage:" /app/config/dashdot.yaml'
  printf '%s\n' "$password" | python3 -u .github/tests/dashdot/browser.py "$domain" "$1"
}

check_app install
# A Docker overlay has no physical drive of its own. Exercise Dashdot's
# supported virtual-drive mapping and compare its capacity to the guest OS.
host docker exec "$agent" node -e '
  const fs = require("node:fs")
  const file = "/app/config/dashdot.yaml"
  const config = fs.readFileSync(file, "utf8")
    .replace("page_title: Dashdot", "page_title: RestartCheck")
    .replace(/^  devices:$/m, "  devices:\n    - id: GuestVolume\n      virtual: true\n      mounts: [/]")
  if (!config.includes("GuestVolume")) throw Error("No detected drives in the config")
  fs.writeFileSync(file, config)
'
export GUEST_SIZE
GUEST_SIZE=$(host df -B1 --output=size / | tail -1 | tr -d '[:space:]')
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
check_app restart
echo "Dashdot passed on $arch. The dashboard read the saved configuration after restart."
