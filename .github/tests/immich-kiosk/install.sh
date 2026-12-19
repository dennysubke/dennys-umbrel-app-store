#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Immich Kiosk check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-immich-kiosk
fixture="$RUNNER_TEMP/immich-kiosk"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec immich-kiosk-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec immich-kiosk-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(22832)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-immich-kiosk/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Immich Minigames'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# Retry the Umbrel daemon once while the test host is still empty.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec immich-kiosk-host umbreld client user.exists.query >/dev/null 2>&1; then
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
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null

# The Umbrel CLI exits immediately after writing JSON. Writing to a regular
# file inside the host avoids truncated registry output on a Docker pipe.
registry_ready() {
  host sh -ec 'umbreld client appStore.registry.query > /tmp/immich-kiosk-registry.json && cat /tmp/immich-kiosk-registry.json' |
    jq -e '[.[].apps[].id] | contains(["immich", "denny-immich-kiosk"])' >/dev/null
}
for attempt in {1..80}; do
  if registry_ready; then break; fi
  sleep 2
done
registry_ready
install_app() {
  local target=$1 status delay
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
    if [[ $status != 1 || $attempt == 3 ]]; then exit "$status"; fi
    if grep -Eiq 'HTTP code 429.*toomanyrequests: retry-after: [0-9.]+(µs|us|ms), allowed: [0-9]+/minute' "$fixture/install.log"; then
      # The registry reports a shared per-minute limit. Wait at least a full window.
      delay=$((attempt * 65 + RANDOM % 15))
    elif grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
      delay=$((attempt * 15))
    else
      exit "$status"
    fi
    echo "Temporary registry error. Retrying in $delay seconds."
    sleep "$delay"
  done
  echo "Umbrel installed $target"
}

install_app immich
for attempt in {1..120}; do
  if host docker exec immich_server_1 node -e "fetch('http://127.0.0.1:2283/api/server/ping').then(r=>process.exit(r.ok?0:1))" 2>/dev/null; then break; fi
  sleep 2
done
# Synthetic data in the freshly installed instance. Only the test container sees the owner session.
docker exec -i immich-kiosk-host docker exec -i immich_server_1 node - < .github/tests/immich-kiosk/library.cjs > "$fixture/key"
test -s "$fixture/key"
install_app "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.port == 22832' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n immich-kiosk-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
# Saving settings returns before Umbrel finishes restarting both services.
# Do not accept the previous container's last healthy report during teardown.
declare -A started=()
for phase in setup slideshow restart cleared; do
  for part in kiosk web; do
    name="${app}_${part}_1"
    ready=false
    for attempt in {1..90}; do
      state=$(host docker inspect -f '{{.State.StartedAt}} {{.State.Health.Status}}' "$name" 2>/dev/null || true)
      if [[ $state == *" healthy" && ${state% *} != "${started[$part]:-}" ]]; then
        started[$part]=${state% *}
        ready=true
        break
      fi
      sleep 2
    done
    if [[ $ready != true ]]; then
      echo "$name did not complete startup for $phase" >&2
      exit 1
    fi
    host docker inspect "$name" | jq -e '.[0] | .State.Health.Status == "healthy" and .HostConfig.ReadonlyRootfs and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$name")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  printf '%s' "$password" | python3 -u .github/tests/immich-kiosk/browser.py "$domain" "$phase" "$fixture"

  if [[ $phase == setup ]]; then
    config=$(jq -n --rawfile value "$fixture/key" '[{name:"KIOSK_IMMICH_API_KEY", value:$value},{name:"KIOSK_DURATION",value:"15"}]')
    umbrel apps.setSettings.mutate --appId "$app" --environment "$config" >/dev/null
  elif [[ $phase == slideshow ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  elif [[ $phase == restart ]]; then
    umbrel apps.setSettings.mutate --appId "$app" --environment '[]' >/dev/null
  fi
done
echo "Verified setup, photo delivery, restart and key removal on $arch"
