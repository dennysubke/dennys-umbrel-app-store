#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "silo-server check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || exit 2
umask 077
app=denny-silo-server
fixture="$RUNNER_TEMP/silo-server"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec silo-server-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec silo-server-host umbreld client "$@"; }


version=$(awk -F'"' '/^version:/ {print $2}' "$app/umbrel-app.yml")
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install silo-server'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' silo-server-host)
[[ $host_ip =~ ^10\.211\.76\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name silo-server-repo --network container:silo-server-host \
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
       timeout 12 docker exec silo-server-host umbreld client user.exists.query >/dev/null 2>&1; then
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
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    host docker ps -a --format '{{.Names}} {{.Status}}' || true
    # Report the failing stage without disclosing any generated credentials.
    host docker logs "${app}_web_1" --tail 100 2>&1 |
      grep -Ei 'error|exception|denied|cannot|failed|not found|refused|invalid|traceback|no idea|no such|migrations|static files|cleaning old' |
      grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
      sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -22 | cut -c1-220 || true
    grep -Ei 'error|cannot|failed|unsupported|invalid|unhealthy' "$fixture/install.log" | grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -10 | cut -c1-220 || true
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 8498' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n silo-server-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

wait_for_service() {
  local name=$1
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$name" 2>/dev/null || true) == healthy ]]; then return 0; fi
    if [[ $(host docker inspect -f '{{.RestartCount}}' "$name" 2>/dev/null || echo 0) -gt 3 ]]; then break; fi
    sleep 2
  done
  echo "$name did not become healthy" >&2
  host docker logs "$name" --tail 60 2>&1 | grep -Ei 'error|exception|denied|cannot|failed|unrecognized|not found|refused|invalid|traceback' |
    grep -Eiv 'password|secret|token|key|auth|cookie|credential|seed|://|bearer' |
    sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' | tail -12 | cut -c1-220 || true
  return 1
}

web="${app}_web_1"
silo_password="$(openssl rand -hex 18)A8!"
echo "::add-mask::$silo_password"
for phase in install select restart; do
  echo "Testing $phase on $arch"
  umbrel apps.list.query | jq -e --arg id "$app" --arg v "$version" \
    'any(.[]; .id == $id and .version == $v and .appProxyAuth.enabled)' >/dev/null
  wait_for_service "$web"
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$web" | jq -e '.[0] | .State.Running and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
    (.HostConfig.CapAdd // [] | index("NET_ADMIN") == null) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | keys == ["denny-silo-server_frontend"]) and
    any(.Mounts[]; .Destination == "/config" and .RW) and
    any(.Mounts[]; .Destination == "/tmp/silo-transcode" and .RW) and
    any(.Mounts[]; .Destination == "/tmp/silo-download-artifacts" and .RW) and
    any(.Mounts[]; .Destination == "/mnt/media" and (.RW | not))' >/dev/null
  host docker exec "$web" sh -ec '
    test "$(id -u silo)" = 1000
    test -d /config/postgres
    test -d /config/redis
    if touch /mnt/media/forbidden 2>/dev/null; then exit 1; fi
  '
  # Check the on-disk defaults before setup and after each restart.
  direct_flags=$(host docker exec -u silo "$web" psql -X -Atq -h /run/postgresql -U silo -d silo -c \
    "SELECT count(*) FROM server_settings WHERE key IN ('direct_connections.enabled','direct_connections.port_mapping') AND value='false'")
  test "$direct_flags" = 2
  if [[ $phase == install ]]; then
    host test -d "/home/umbrel/umbrel/home/Downloads/Silo"
  else
    test "$(host docker exec "$web" printenv TZ)" = Europe/Berlin
    host docker exec -u 1000:1000 "$web" test -s "/mnt/media/Harbour (2026).mp4"
  fi
  printf '%s\n%s\n' "$password" "$silo_password" | python3 -u .github/tests/silo-server/browser.py "$domain" "$phase" "$fixture"
  case $phase in
    install)
      # No outside media or credentials enter this disposable test.
      umbrel files.createDirectory.mutate --path /Home/FilmArchive >/dev/null
      sample="/home/umbrel/umbrel/home/FilmArchive/Harbour (2026).mp4"
      host docker exec -u 1000:1000 "$web" ffmpeg -nostdin -loglevel error -f lavfi \
        -i color=c=teal:s=320x180:r=12 -t 18 -c:v libx264 -pix_fmt yuv420p -movflags +faststart /tmp/sample.mp4
      host docker cp "$web:/tmp/sample.mp4" "$sample"
      host chown 1000:1000 "$sample"
      # Some Chromium builds do not ship an H.264 decoder. Include an open
      # format for those clients and check that Silo indexes both formats.
      second="/home/umbrel/umbrel/home/FilmArchive/Lighthouse (2026).webm"
      host docker exec -u 1000:1000 "$web" ffmpeg -nostdin -loglevel error -i /tmp/sample.mp4 \
        -c:v libvpx-vp9 -deadline realtime -cpu-used 6 -pix_fmt yuv420p /tmp/sample.webm
      host docker cp "$web:/tmp/sample.webm" "$second"
      host chown 1000:1000 "$second"
      original=$(host sha256sum "$sample" "$second")
      # The mutation schedules a restart. The previous instance can still be healthy.
      previous=$(host docker inspect -f '{{.Id}}' "$web")
      umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"TZ","value":"Europe/Berlin"}]' \
        --folderAccess '[{"id":"library","sourcePath":"/Home/FilmArchive"}]' >/dev/null
      for attempt in {1..100}; do
        if host docker inspect "$web" 2>/dev/null | jq -e --arg old "$previous" '
            .[0] | .Id != $old and .State.Running and
            any(.Mounts[]; .Source == "/home/umbrel/umbrel/home/FilmArchive" and
                .Destination == "/mnt/media" and (.RW | not))' >/dev/null; then
          break
        fi
        sleep 2
      done
      test "$(host docker inspect -f '{{.Id}}' "$web")" != "$previous"
      ;;
    select)
      umbrel apps.stop.mutate --appId "$app" >/dev/null
      umbrel apps.start.mutate --appId "$app" >/dev/null
      ;;
    restart)
      test "$original" = "$(host sha256sum "$sample" "$second")"
      ;;
  esac
done
echo "Verified Silo Server $version on $arch"
