#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Paperless-AI check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-paperless-ai
container=${app}_web_1
fixture="$RUNNER_TEMP/paperless-ai"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec paperless-ai-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec paperless-ai-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(2350)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-paperless-ai/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Paperless-AI'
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
  tail -60 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 2350 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n paperless-ai-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].RestartCount > 3' >/dev/null; then
      echo "Web service stopped repeatedly" >&2
      return 1
    fi
    sleep 2
  done
  return 1
}

check_app() {
  jq -er '.credentials.password | select(length >= 10)' "$fixture/details.json" |
    python3 -u .github/tests/paperless-ai/browser.py "$domain" "$1"
}

ready
host docker inspect "$container" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
  .HostConfig.ReadonlyRootfs and .Config.User == "1000:1000" and
  (.HostConfig.CapDrop | index("ALL") != null) and
  any(.Mounts[]; .Destination == "/app/data" and .RW) and
  any(.Mounts[]; .Destination == "/scans" and .RW)' >/dev/null
image=$(host docker inspect -f '{{.Image}}' "$container")
case $(uname -m) in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
config=$(host docker inspect "$container" | jq -er '.[0].Mounts[] | select(.Destination=="/app/data") | .Source')
host test -s "$config/paperless-ai.db"
host docker exec -d "$container" node -e "$(cat .github/tests/paperless-ai/providers.cjs)"
check_app install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check_app restart

# Only the inbox follows the user-selected directory. Verify ingestion and retention.
umbrel files.createDirectory.mutate --path /Home/Scans >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"scans","sourcePath":"/Home/Scans"}]' >/dev/null
# Saving settings schedules a restart. The previous container can still be healthy.
for attempt in {1..75}; do
  if host docker inspect "$container" 2>/dev/null | jq -e --arg data "$config" '.[0].Mounts |
    any(.[]; .Destination == "/app/data" and .Source == $data) and
    any(.[]; .Destination == "/scans" and .Source == "/home/umbrel/umbrel/home/Scans" and .RW)' >/dev/null; then
    break
  fi
  if [[ $attempt == 75 ]]; then
    host docker inspect "$container" | jq '.[0].Mounts | map({Destination,Source,RW})'
    exit 1
  fi
  sleep 2
done
ready
host docker exec -d "$container" node -e "$(cat .github/tests/paperless-ai/providers.cjs)"
host sh -c 'umask 022; echo "Scanner delivery confirmation. This is a second test document." > /home/umbrel/umbrel/home/Scans/delivery.txt'
check_app remount
host sh -c 'test -s /home/umbrel/umbrel/home/Scans/.done/*/delivery.txt'
echo "Verified Paperless-AI on $arch"
