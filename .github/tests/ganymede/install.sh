#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "ganymede check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-ganymede
fixture="$RUNNER_TEMP/ganymede"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ganymede-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec ganymede-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28412([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-ganymede/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Ganymede'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' ganymede-host)
[[ $host_ip =~ ^10\.211\.56\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name ganymede-repo --network container:ganymede-host \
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
       timeout 12 docker exec ganymede-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28412' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n ganymede-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

web=${app}_web_1
admin=$(jq -er 'select(.credentials.username == "admin") | .credentials.password | select(length >= 16)' <<<"$details")
echo "::add-mask::$admin"
changed=$(openssl rand -hex 21)
echo "::add-mask::$changed"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null
for phase in install restart; do
  for attempt in {1..90}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 2
  done
  for container in "$web" "${app}_db_1"; do
    host docker inspect "$container" | jq -e '.[0] |
      .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$container")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "$web" | jq -e '.[0] |
    (.NetworkSettings.Networks | keys == ["denny-ganymede_database","denny-ganymede_ganymede"]) and
    any(.Mounts[]; .Destination == "/data/videos" and .RW and (.Source | endswith("/Downloads/Ganymede"))) and
    all(.Config.Env[]; startswith("INITIAL_PASSWORD=") | not)' >/dev/null
  host docker network inspect denny-ganymede_database | jq -e '.[0].Internal' >/dev/null
  host docker inspect "${app}_db_1" | jq -e '.[0].NetworkSettings.Networks | keys == ["denny-ganymede_database"]' >/dev/null
  host docker exec -u 1000:1000 "$web" sh -ec '
    for dir in config temp videos logs; do test -w "/data/$dir"; done
    test -f /data/config/.umbrel-initialized
    grep -q "\"registration_enabled\": false" /data/config/config.json
    test "$(stat -c %a /data/config/config.json)" = 600
    if [ "$1" = install ]; then
      ffmpeg -loglevel error -f lavfi -i testsrc2=size=320x240:rate=12 -t 2 -c:v mpeg4 /data/temp/sample.mp4
      mv /data/temp/sample.mp4 /data/videos/sample.mp4
    else
      test "$TWITCH_CLIENT_ID" = example
      test -z "$TWITCH_CLIENT_SECRET"
      test "$TZ" = Europe/Berlin
    fi
    ffprobe -loglevel error -show_entries stream=codec_name /data/videos/sample.mp4 | grep -q mpeg4
  ' sh "$phase"
  printf '%s\n%s\n%s\n' "$password" "$admin" "$changed" | python3 -u .github/tests/ganymede/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    # Check that overrides reach the container without sending a request to Twitch.
    umbrel apps.setSettings.mutate --appId "$app" --environment \
      '[{"name":"TWITCH_CLIENT_ID","value":"example"},{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Ganymede on native $arch"
