#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "pinchflat-ngx check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-pinchflat-ngx
fixture="$RUNNER_TEMP/pinchflat-ngx"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec pinchflat-ngx-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec pinchflat-ngx-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]-])8930([^[:alnum:]-]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-pinchflat-ngx/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Pinchflat-NGX'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' pinchflat-ngx-host)
[[ $host_ip =~ ^10\.211\.61\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name pinchflat-ngx-repo --network container:pinchflat-ngx-host \
  --user "$(id -u):$(id -g)" --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$fixture/repositories:/fixture/repositories:ro" -v "$fixture/node_modules:/fixture/node_modules:ro" \
  -v "$fixture/url:/fixture/url" -v "$PWD/.github/tests/putzonaut/umbrel-git-server.cjs:/server.cjs:ro" \
  node:26.13.1-bookworm@sha256:893ea48106e988a5f91e69629d6472600daa9d0494adf7db87eb0b886ce82255 \
  node /server.cjs /fixture
# Only inspect the empty, disposable test host. Never dump a configured host's logs.
boot_errors() {
  host journalctl -u umbrel --no-pager -o cat -n 180 |
    grep -Ei 'error|exception|denied|cannot|failed to|unsupported|not found|refused|already in use|^ *at ' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -32 | cut -c1-220 || true
}
wait_for_umbrel() {
  local deadline=$((SECONDS + $1))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null "http://$host_ip/" 2>/dev/null &&
       timeout 12 docker exec pinchflat-ngx-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel 85; then
  echo 'The empty test host is still unavailable. Checking services before a restart.'
  host systemctl is-active docker umbrel avahi-daemon || true
  host systemctl show umbrel -p NRestarts -p ExecMainStatus || true
  boot_errors
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel 45; then
    host systemctl --failed --no-pager || true
    boot_errors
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
jq -e '.requiresHttps and .port == 8930' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n pinchflat-ngx-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

wait_for_service() {
  local name=$1
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    if [[ $(host docker inspect -f '{{.RestartCount}}' "$name" 2>/dev/null || echo 0) -gt 3 ]]; then break; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  return 1
}

web=${app}_web_1
home=/home/umbrel/umbrel/home
for phase in install restart; do
  for service in "$web" "${app}_gateway_1"; do
    wait_for_service "$service"
    host docker inspect "$service" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and .HostConfig.ReadonlyRootfs and
      .HostConfig.CapDrop == ["ALL"] and (.HostConfig.PortBindings | length == 0) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      (.NetworkSettings.Networks | keys == ["denny-pinchflat-ngx_pinchflat"])' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$service")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  archive=Downloads/Pinchflat-NGX
  if [[ $phase == restart ]]; then archive=PinchflatTests; fi
  host docker inspect "$web" | jq -e --arg dir "/$archive" '.[0] |
    .Config.User == "1000:1000" and
    any(.Mounts[]; .Destination == "/config" and .RW and (.Source | endswith("/data/config"))) and
    any(.Mounts[]; .Destination == "/downloads" and .RW and (.Source | endswith($dir)))' >/dev/null
  host docker exec "$web" sh -ec '
    test -s /config/db/pinchflat.db
    test "$(stat -c %a /config/.secret_key_base)" = 600
    test -w /work
    test -x /run/pinchflat/bin/yt-dlp
    test -d /app/releases/2026.12.1
    if [ "$1" = install ]; then
      mkdir /downloads/Demo
      ffmpeg -loglevel error -f lavfi -i testsrc2=size=320x240:rate=12 -t 2 -c:v mpeg4 /downloads/Demo/Harbour.mp4
      echo "$2" > /downloads/Demo/Harbour.info.json
    else
      test "$TZ" = Europe/Berlin
      test "$RETENTION_TIMEZONE" = Europe/Berlin
    fi
    ffprobe -loglevel error -show_entries stream=codec_name /downloads/Demo/Harbour.mp4 | grep -q mpeg4
  ' sh "$phase" '{"id":"harbour1234","title":"Harbour lights","upload_date":"20260102","channel_id":"UC1234567890123456789012"}'
  printf '%s\n' "$password" | python3 -u .github/tests/pinchflat-ngx/browser.py "$domain" "$phase"
  # Startup can replace the yt-dlp zipapp while Python is reading its modules.
  # Wait for the update, then require a successful check of one stable inode.
  host docker exec "$web" sh -ec '
    exe=/run/pinchflat/bin/yt-dlp
    for attempt in $(seq 1 45); do
      set -- "$exe".update-*
      if [ -e "$1" ]; then sleep 1; continue; fi
      before=$(stat -c %i "$exe")
      status=0
      "$exe" --version || status=$?
      if [ "$before" = "$(stat -c %i "$exe")" ]; then exit "$status"; fi
      sleep 1
    done
    echo "yt-dlp did not finish updating" >&2
    exit 1
  '
  if [[ $phase == install ]]; then
    # Umbrel changes the mount. It does not relocate an existing archive.
    umbrel files.createDirectory.mutate --path /Home/PinchflatTests >/dev/null
    host cp -a "$home/$archive/Demo" "$home/PinchflatTests/"
    umbrel apps.setSettings.mutate --appId "$app" \
      --environment '[{"name":"TZ","value":"Europe/Berlin"},{"name":"RETENTION_TIMEZONE","value":"Europe/Berlin"}]' \
      --folderAccess '[{"id":"umbrel-downloads:Pinchflat-NGX","sourcePath":"/Home/PinchflatTests"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
host cmp "$home/Downloads/Pinchflat-NGX/Demo/Harbour.mp4" "$home/PinchflatTests/Demo/Harbour.mp4"
echo "Verified Pinchflat-NGX on native $arch"
