#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "rewindarr check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-rewindarr
fixture="$RUNNER_TEMP/rewindarr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec rewindarr-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec rewindarr-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28383([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-rewindarr/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Rewindarr'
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
       timeout 12 docker exec rewindarr-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28383' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n rewindarr-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
media=${app}_media_1
check_web() {
  local image
  for attempt in {1..45}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$web" "$media" | jq -e 'all(.[];
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.HostConfig.CapDrop | index("ALL") != null or index("CAP_ALL") != null) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")) and
    .[0].State.Health.Status == "healthy" and
    (.[0].NetworkSettings.Networks | keys == ["denny-rewindarr_rewindarr"]) and
    .[1].State.Running and (.[1].Mounts | length == 0)' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  test "$(host docker exec "$web" id -u)" = 1000
  host docker exec "$web" sh -ec '
    for f in /app/config/settings.json /app/config/auth-secret; do
      test -s "$f"
      test "$(stat -c %u:%a "$f")" = 1000:600
    done'
}
check_networks() {
  host docker inspect "$media" | jq -er '.[0].NetworkSettings.Networks | keys | join(" ")' | grep -Fx "$1"
}
select_apps() {
  local previous
  previous=$(host docker inspect -f '{{.Id}}' "$web")
  echo "Selecting local apps: $1"
  umbrel apps.setSettings.mutate --appId "$app" --environment "[{\"name\":\"LOCAL_MEDIA\",\"value\":\"$1\"}]" >/dev/null
  # setSettings queues a restart and can return before the old web
  # container stops. Wait for the new container to inherit the setting.
  for attempt in {1..60}; do
    if host docker inspect "$web" "$media" 2>/dev/null | jq -e --arg old "$previous" --arg mode "LOCAL_MEDIA=$1" \
      'length == 2 and .[0].Id != $old and (.[1].Config.Env | index($mode) != null)' >/dev/null; then
      check_web
      return 0
    fi
    sleep 2
  done
  echo "Timed out waiting for $1 to be applied" >&2
  return 1
}
check_browser() {
  printf '%s\n' "$password" | python3 -u .github/tests/rewindarr/browser.py "$domain" "$1"
}

check_web
check_networks "denny-rewindarr_rewindarr"
check_browser initial
secret=$(host docker exec "$web" sha256sum /app/config/auth-secret)
# Fixture APIs run on the networks and service names of the local apps.
# Only this temporary host has them. No Plex or Jellyfin accounts are used.
image=$(host docker inspect -f '{{.Image}}' "$web")
host docker network create --label com.docker.compose.project=denny-tracearr denny-tracearr_tracearr >/dev/null
fixture_js=$(cat .github/tests/rewindarr/fixtures.cjs)
fixture_app() {
  host docker run -d --name "$1" --network "$2" --user 1000:1000 --read-only --cap-drop=ALL \
    --security-opt=no-new-privileges --no-healthcheck \
    --entrypoint node "$image" -e "$fixture_js" "$3" >/dev/null
}
fixture_app tautulli_web_1 umbrel_main_network 8181
fixture_app jellyfin_server_1 umbrel_main_network 8096
fixture_app denny-tracearr_web_1 denny-tracearr_tracearr 3000
for service in tautulli_web_1 jellyfin_server_1 denny-tracearr_web_1; do
  host docker inspect -f '{{.State.Running}}' "$service" | grep -Fx true
done
select_apps Tautulli
check_networks "denny-rewindarr_rewindarr umbrel_main_network"
check_browser tautulli
select_apps Tracearr+Jellyfin
for phase in save restart; do
  check_networks "denny-rewindarr_rewindarr denny-tracearr_tracearr umbrel_main_network"
  test "$(host docker exec "$web" sha256sum /app/config/auth-secret)" = "$secret"
  check_browser "$phase"
  host docker exec "$web" node -e '
    const c = require("./config/settings.json").connection
    if (!c.complete || c.statisticsSource !== "tracearr" || c.mediaServerType !== "jellyfin" ||
        c.tracearrServerId !== "ci-jellyfin" || c.jellyfinUrl !== "http://local-media:8096") process.exit(1)'
  if [[ $phase == save ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
    check_web
  fi
done
select_apps Off
check_networks "denny-rewindarr_rewindarr"
echo "Verified native $arch install, protected setup, local API selections, persistence and disconnection"
