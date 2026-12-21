#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "photoview check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-photoview
fixture="$RUNNER_TEMP/photoview"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec photoview-host "$@"; }
umbrel() { timeout --kill-after=5s 1300 docker exec photoview-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18960([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-photoview/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Photoview'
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
       timeout 12 docker exec photoview-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18960' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n photoview-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
admin=$(openssl rand -hex 18)
echo "::add-mask::$admin"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

web="${app}_web_1"
wait_for_web() {
  local state
  for attempt in {1..100}; do
    state=$(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true)
    [[ $state == healthy ]] && return 0
    sleep 3
  done
  echo "Web service did not become healthy ($state)" >&2
  return 1
}
wait_for_web
host docker inspect "$web" | jq -e 'all(.[0].Mounts[]; .Destination != "/photos")' >/dev/null
test "$(host docker exec "$web" printenv PHOTOVIEW_DISABLE_FACE_RECOGNITION)" = true

# Put a public PNG from the installed image in a real Umbrel Files subfolder.
source_dir=/home/umbrel/umbrel/home/Photoview
umbrel files.createDirectory.mutate --path /Home/Photoview >/dev/null
umbrel files.createDirectory.mutate --path /Home/Photoview/Trip >/dev/null
host docker cp "$web:/app/ui/logo512.png" "$source_dir/Trip/sample.png"
host chown 1000:1000 "$source_dir/Trip/sample.png"
original=$(host sha256sum "$source_dir/Trip/sample.png")
umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"PHOTOVIEW_DISABLE_VIDEO_ENCODING","value":"true"}]' \
  --folderAccess '[{"id":"photo-library","sourcePath":"/Home/Photoview"}]' >/dev/null

for phase in setup restart; do
  for attempt in {1..90}; do
    if host docker exec "$web" test -s /photos/Trip/sample.png 2>/dev/null; then break; fi
    sleep 2
  done
  wait_for_web
  host docker inspect "$web" | jq -e '.[0] | .State.Running and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    any(.Mounts[]; .Destination == "/photos" and .RW == false)' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker network inspect "${app}_gallery" | jq -e '.[0].Internal' >/dev/null
  host docker exec "$web" sh -ec '
    test "$(id -u)" = 1000
    test "$PHOTOVIEW_DISABLE_VIDEO_ENCODING" = true
    test -s "$PHOTOVIEW_SQLITE_PATH"
    test -r /photos/Trip/sample.png
    if touch /photos/new.png 2>/dev/null; then exit 1; fi
  '
  printf '%s\n' "$password" "$admin" | python3 -u .github/tests/photoview/browser.py "$domain" "$phase"
  test "$original" = "$(host sha256sum "$source_dir/Trip/sample.png")"
  host docker exec "$web" sh -ec 'test -n "$(find "$PHOTOVIEW_MEDIA_CACHE" -type f -size +0c -print -quit)"'
  if [[ $phase == setup ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Photoview on native $arch"
