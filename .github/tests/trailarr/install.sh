#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "trailarr check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-trailarr
fixture="$RUNNER_TEMP/trailarr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec trailarr-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec trailarr-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]-])7889([^[:alnum:]-]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-trailarr/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Trailarr'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' trailarr-host)
[[ $host_ip =~ ^10\.211\.69\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name trailarr-repo --network container:trailarr-host \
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
       timeout 12 docker exec trailarr-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 7889' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n trailarr-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

wait_for_service() {
  local name=$1
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    if [[ $(host docker inspect -f '{{.RestartCount}}' "$name" 2>/dev/null || echo 0) -gt 3 ]]; then break; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  return 1
}

admin=$(jq -er 'select(.credentials.username == "admin") | .credentials.password | select(length >= 16)' <<<"$details")
unset details
changed=$(openssl rand -hex 21)
echo "::add-mask::$admin"
echo "::add-mask::$changed"
service="${app}_web_1"
for phase in install restart; do
  wait_for_service "$service"
  image=$(host docker inspect -f '{{.Image}}' "$service")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$service" | jq -e '.[0] |
    .State.Running and (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | keys == ["denny-trailarr_frontend"]) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock" and .Destination != "/downloads") and
    any(.Mounts[]; .Destination == "/config" and .RW and (.Source | endswith("/data/config"))) and
    any(.Mounts[]; .Destination == "/downloads/movies" and .RW and (.Source | endswith("/Downloads/movies"))) and
    any(.Mounts[]; .Destination == "/downloads/shows" and .RW and (.Source | endswith("/Downloads/shows")))' >/dev/null
  host docker exec -u 1000:1000 "$service" sh -ec '
    test "$(awk "/^Uid:/{print \$2}" /proc/1/status)" = 1000
    test -s /config/trailarr.db
    test -w /config/.env
    test -x /usr/local/bin/yt-dlp
    command -v deno >/dev/null
    for root in /downloads/movies /downloads/shows; do
      test -w "$root"
      if [ "$1" = install ]; then
        mkdir "$root/Example"
        ffmpeg -loglevel error -f lavfi -i testsrc2=size=160x90:rate=5 -t 1 -an -c:v mpeg4 "$root/Example/Example-trailer.mp4"
      fi
      test "$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$root/Example/Example-trailer.mp4")" = 160
    done
  ' sh "$phase"
  printf '%s\n' "$password" "$admin" "$changed" | python3 -u .github/tests/trailarr/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done

# Redirect one library. The other library and the original files must stay put.
umbrel files.createDirectory.mutate --path /Home/SecondLibrary >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"movies","sourcePath":"/Home/SecondLibrary"}]' >/dev/null
selected() {
  host docker inspect "$service" 2>/dev/null | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    any(.Mounts[]; .Destination == "/downloads/movies" and .RW and (.Source | endswith("/SecondLibrary"))) and
    any(.Mounts[]; .Destination == "/downloads/shows" and .RW and (.Source | endswith("/Downloads/shows")))' >/dev/null
}
for attempt in {1..75}; do
  if selected; then break; fi
  sleep 2
done
selected
host docker exec -u 1000:1000 "$service" sh -ec '
  test ! -e /downloads/movies/Example
  touch /downloads/movies/alternate
  test -s /downloads/shows/Example/Example-trailer.mp4
'
host test -f /home/umbrel/umbrel/home/SecondLibrary/alternate
host test -s /home/umbrel/umbrel/home/Downloads/movies/Example/Example-trailer.mp4
echo "Verified Trailarr and independent movie and series folders on native $arch"
