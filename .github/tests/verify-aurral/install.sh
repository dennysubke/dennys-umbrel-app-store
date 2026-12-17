#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Aurral check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=aurral
container=${app}_web_1
fixture="$RUNNER_TEMP/aurral"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec aurral-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec aurral-host umbreld client "$@"; }

cp -r "candidate/$app" "$repo/"
printf 'id: aurral\nname: Aurral Test\n' > "$repo/umbrel-app-store.yml"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Aurral'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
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
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.id == "aurral" and .version == "3.4.0" and .requiresHttps and .port == 18986' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n aurral-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
account_password=$(openssl rand -hex 20)
for phase in install restart; do
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then
      break
    fi
    sleep 2
  done
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings | length == 0) and .HostConfig.CapDrop == ["ALL"] and
    (.NetworkSettings.Networks | keys == ["aurral_frontend"]) and
    any(.Mounts[]; .Destination == "/config" and .RW) and
    any(.Mounts[]; .Destination == "/data" and .RW and (.Source | endswith("/Downloads/AurralLibrary"))) and
    any(.Mounts[]; .Destination == "/music" and (.RW | not) and (.Source | endswith("/Music")))' >/dev/null
  web test -s /config/aurral.db
  test "$(web printenv TZ)" = Etc/UTC
  if [[ $phase == install ]]; then
    # A local tone exercises indexing and streaming without a download service.
    web ffmpeg -loglevel error -f lavfi -i 'sine=frequency=440:duration=32' \
      -metadata title="Harbor Signal" -metadata artist="Test Artist" -metadata album="Test Album" \
      -c:a flac /tmp/test.flac
    web cat /tmp/test.flac | docker exec -i --user 1000:1000 aurral-host sh -c \
      'cat > "/home/umbrel/umbrel/home/Music/Harbor Signal.flac"'
    web sh -ec 'echo proof > /data/saved.txt'
    if web touch /music/should-not-write 2>/dev/null; then exit 1; fi
  fi
  test "$(web cat /data/saved.txt)" = proof
  web test -s "/music/Harbor Signal.flac"
  printf '%s\n' "$password" "$account_password" | python3 -u .github/tests/verify-aurral/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  fi
done

umbrel files.createDirectory.mutate --path /Home/AurralSource >/dev/null
umbrel files.createDirectory.mutate --path /Home/AurralDestination >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"TZ","value":"Europe/Berlin"}]' \
  --folderAccess '[{"id":"music","sourcePath":"/Home/AurralSource"},{"id":"umbrel-downloads:AurralLibrary","sourcePath":"/Home/AurralDestination"}]' >/dev/null
# The settings call returns before Umbrel finishes replacing the container.
selected() {
  host docker inspect "$container" 2>/dev/null | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    any(.Mounts[]; .Destination == "/data" and .RW and (.Source | endswith("/AurralDestination"))) and
    any(.Mounts[]; .Destination == "/music" and (.RW | not) and (.Source | endswith("/AurralSource")))' >/dev/null
}
for attempt in {1..75}; do
  if selected; then break; fi
  sleep 2
done
host docker inspect "$container" | jq '.[0].Mounts | map({Source,Destination,RW})'
selected
home=/home/umbrel/umbrel/home
host setpriv --reuid=1000 --regid=1000 --clear-groups touch "$home/AurralSource/selected"
web test -f /music/selected
test "$(web printenv TZ)" = Europe/Berlin
if web touch /music/should-not-write 2>/dev/null; then exit 1; fi
web sh -ec 'echo new > /data/second.txt'
test "$(host cat "$home/AurralDestination/second.txt")" = new
test "$(host cat "$home/Downloads/AurralLibrary/saved.txt")" = proof
host test -s "$home/Music/Harbor Signal.flac"
if host docker logs "$container" 2>&1 | grep -Ei 'EACCES|EADDRINUSE|EROFS|uncaught exception|SQLITE_CANTOPEN|SQLITE_READONLY' >/dev/null; then
  echo "Found a storage or startup error in the Aurral logs" >&2
  exit 1
fi
echo "Verified Aurral, time zone and configurable folder access on $arch"
