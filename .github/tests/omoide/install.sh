#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "omoide check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-omoide
fixture="$RUNNER_TEMP/omoide"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec omoide-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec omoide-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28405([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-omoide/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Omoide'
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
       timeout 12 docker exec omoide-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28405' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n omoide-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

container="${app}_web_1"
web() { host docker exec "$container" "$@"; }
wait_for_web() {
  for attempt in {1..90}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null || true) == healthy ]]; then
      return 0
    fi
    sleep 2
  done
  echo 'Omoide did not become healthy' >&2
  return 1
}

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null
wait_for_web
host docker inspect "$container" | jq -e 'all(.[0].Mounts[]; .Destination != "/app/media")' >/dev/null
# Build the sample library from an icon inside the image and a short test pattern.
# Age the files so the scanner can keep its normal delay for ongoing uploads.
source_dir=/home/umbrel/umbrel/home/Omoide/Trip
umbrel files.createDirectory.mutate --path /Home/Omoide >/dev/null
umbrel files.createDirectory.mutate --path /Home/Omoide/Trip >/dev/null
host docker cp "$container:/app/static/brand/icon-512.png" "$source_dir/omoide.png"
web ffmpeg -loglevel error -nostdin -f lavfi -i testsrc2=s=320x240:r=8:d=3 -c:v mpeg4 -threads 1 /tmp/clip.mp4
# docker cp cannot see the running container's tmpfs. Read the file inside it.
host sh -ec 'docker exec "$1" cat /tmp/clip.mp4 > "$2/clip.mp4"' sh "$container" "$source_dir"
host test -s "$source_dir/clip.mp4"
host chown 1000:1000 "$source_dir/omoide.png" "$source_dir/clip.mp4"
host touch -d '5 minutes ago' "$source_dir/omoide.png" "$source_dir/clip.mp4"
originals=$(host sha256sum "$source_dir/omoide.png" "$source_dir/clip.mp4")

umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"TZ","value":"Europe/Berlin"}]' \
  --folderAccess '[{"id":"media-library","sourcePath":"/Home/Omoide"}]' >/dev/null

for phase in install restart; do
  for attempt in {1..60}; do
    if web test -s /app/media/Trip/clip.mp4 2>/dev/null; then break; fi
    sleep 2
  done
  wait_for_web
  host docker inspect "$container" | jq -e '.[0] |
    .State.Running and .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-omoide_omoide"]) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    any(.Mounts[]; .Destination == "/app/data" and .RW) and
    any(.Mounts[]; .Destination == "/app/media" and .RW == false)' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  test "$(web printenv DOMAIN)" = "https://$domain:28405"
  web sh -ec '
    test "$TZ" = Europe/Berlin
    test "$OMOIDE_BUILD_FLAVOR" = cpu
    test -s /app/data/database/omoide.db
    test -w /app/data/config.yaml
    test -r /app/media/Trip/omoide.png
    if touch /app/media/Trip/unwanted.png 2>/dev/null; then exit 1; fi
  '
  printf '%s\n' "$password" | python3 -u .github/tests/omoide/browser.py "$domain" "$phase"
  test "$originals" = "$(host sha256sum "$source_dir/omoide.png" "$source_dir/clip.mp4")"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Omoide on native $arch"
