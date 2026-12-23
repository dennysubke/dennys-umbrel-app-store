#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "gaseous-server check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-gaseous-server
fixture="$RUNNER_TEMP/gaseous-server"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec gaseous-server-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec gaseous-server-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]-])5198([^[:alnum:]-]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-gaseous-server/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Gaseous Server'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' gaseous-server-host)
[[ $host_ip =~ ^10\.211\.62\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name gaseous-server-repo --network container:gaseous-server-host \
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
       timeout 12 docker exec gaseous-server-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 5198' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n gaseous-server-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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

web=${app}_web_1
db=${app}_db_1
home=/home/umbrel/umbrel/home
admin="Gs9!$(openssl rand -hex 18)"
echo "::add-mask::$admin"

# An original iNES fixture with a single 16 KiB PRG bank, CHR RAM and
# a reset vector pointing to an infinite loop. No third-party game data.
python3 - <<'PY' > "$fixture/Harbour.nes"
import sys
header = b"NES\x1a\x01" + bytes(11)
prg = b"\x4c\x00\x80" + bytes(16384 - 9) + 3 * b"\x00\x80"
sys.stdout.buffer.write(header + prg)
PY
expected=$(sha256sum "$fixture/Harbour.nes" | cut -d' ' -f1)
rom_count() {
  host docker exec "$db" sh -ec '
    MYSQL_PWD="$MARIADB_PASSWORD" mariadb -h127.0.0.1 -ugaseous -N -Dgaseous -e "$1"
  ' sh "SELECT COUNT(*) FROM Games_Roms r JOIN GameLibraries l ON l.Id = r.LibraryId WHERE l.Name = 'Harbour' AND r.Size = 16400"
}

for phase in install restart; do
  for service in "$db" "$web"; do
    wait_for_service "$service"
    host docker inspect "$service" | jq -e '.[0] |
      (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges"))' >/dev/null
    image=$(host docker inspect -f '{{.Image}}' "$service")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  host docker inspect "$db" | jq -e '.[0] |
    (.NetworkSettings.Networks | keys == ["denny-gaseous-server_database"]) and
    any(.Mounts[]; .RW and .Destination == "/var/lib/mysql" and (.Source | endswith("/data/mariadb")))' >/dev/null
  host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
  folder=Downloads/Gaseous
  if [[ $phase == install ]]; then
    docker exec -i -u 1000:1000 gaseous-server-host sh -ec 'cat > "$1/Harbour.nes"' sh "$home/$folder" < "$fixture/Harbour.nes"
  else
    folder=GaseousTests
  fi
  host docker inspect "$web" | jq -e --arg dir "/$folder" '.[0] |
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and .HostConfig.CapDrop == ["ALL"] and
    any(.Mounts[]; .Destination == "/home/gaseous/.gaseous-server" and .RW and (.Source | endswith("/data/gaseous"))) and
    any(.Mounts[]; .Destination == "/roms" and (.RW | not) and (.Source | endswith($dir)))' >/dev/null
  host docker exec "$web" sh -ec '
    test -s "$GASEOUS_CONFIG_PATH/config.json"
    test -d "$GASEOUS_CONFIG_PATH/Data/Metadata"
    test -d "$GASEOUS_CONFIG_PATH/data-protection-keys"
    test "$(stat -c %a "$GASEOUS_CONFIG_PATH/config.json")" = 600
    test -x /App/gaseous-processhost
    command -v mariadb-dump
    command -v ffmpeg
    test -r /roms/Harbour.nes
    ! touch /roms/must-fail 2>/dev/null || exit 1
    if [ "$1" = restart ]; then test "$TZ" = Europe/Berlin; fi
  ' sh "$phase"
  printf '%s\n%s\n' "$password" "$admin" | python3 -u .github/tests/gaseous-server/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    for attempt in {1..120}; do
      if [[ $(rom_count) == 1 ]]; then break; fi
      sleep 3
    done
  fi
  [[ $(rom_count) == 1 ]]
  test "$(host sha256sum "$home/$folder/Harbour.nes" | cut -d' ' -f1)" = "$expected"
  echo "$phase verified ROM indexing and source integrity on $arch"
  if [[ $phase == install ]]; then
    umbrel files.createDirectory.mutate --path /Home/GaseousTests >/dev/null
    host cp -a "$home/$folder/Harbour.nes" "$home/GaseousTests/"
    umbrel apps.setSettings.mutate --appId "$app" \
      --environment '[{"name":"TZ","value":"Europe/Berlin"}]' \
      --folderAccess '[{"id":"umbrel-downloads:Gaseous","sourcePath":"/Home/GaseousTests"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Gaseous Server on native $arch"
