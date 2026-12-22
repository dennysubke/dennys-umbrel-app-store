#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "rackula check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-rackula
fixture="$RUNNER_TEMP/rackula"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec rackula-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec rackula-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28397([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-rackula/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Rackula'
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
       timeout 12 docker exec rackula-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28397' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n rackula-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
api=${app}_api_1

check_service() {
  local container="$1" user="$2" image
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null || true) == healthy ]]; then
      break
    fi
    sleep 2
  done
  host docker inspect "$container" | jq -e --arg user "$user" '.[0] |
    .State.Health.Status == "healthy" and .Config.User == $user and
    (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
    .HostConfig.CapDrop == ["ALL"] and any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.HostConfig.PortBindings | length == 0) and all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
}

check_app() {
  check_service "$api" 1000:1000
  check_service "$web" 101:101
  host docker inspect "$api" | jq -e '.[0] |
    (.NetworkSettings.Networks | keys == ["denny-rackula_storage"]) and
    any(.Mounts[]; .Destination == "/data" and .RW and (.Source | endswith("/data/rackula")))' >/dev/null
  host docker network inspect denny-rackula_storage | jq -e '.[0].Internal' >/dev/null
  test "$(host docker exec "$api" printenv CORS_ORIGIN)" = "https://$domain:28397"
  host docker exec "$web" sh -ec 'test -n "$API_WRITE_TOKEN" && test "$RACKULA_STORAGE_MODE" = server'
  host docker exec "$api" sh -ec 'test -n "$RACKULA_API_WRITE_TOKEN" && test -w /data'
  printf '%s\n' "$password" | python3 -u .github/tests/rackula/browser.py "$domain" "$1"
  host docker exec "$api" sh -ec '
    set -- /data/*/*.rackula.yaml
    test -s "$1"
    test "$(stat -c %u:%a "$1")" = 1000:600
  '
}

check_app install
umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"RACKULA_MAX_LAYOUTS","value":"250"}]' >/dev/null
for attempt in {1..60}; do
  if [[ $(host docker exec "$api" printenv RACKULA_MAX_LAYOUTS 2>/dev/null || true) == 250 ]]; then break; fi
  sleep 2
done
test "$(host docker exec "$api" printenv RACKULA_MAX_LAYOUTS)" = 250
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
check_app restart
test "$(host docker exec "$api" printenv RACKULA_MAX_LAYOUTS)" = 250
echo "Rackula passed on $arch. Layouts, snapshots, device images and settings survived a restart."
