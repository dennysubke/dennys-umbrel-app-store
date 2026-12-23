#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "piwigo check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-piwigo
fixture="$RUNNER_TEMP/piwigo"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec piwigo-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec piwigo-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]-])18961([^[:alnum:]-]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-piwigo/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Piwigo'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' piwigo-host)
[[ $host_ip =~ ^10\.211\.67\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name piwigo-repo --network container:piwigo-host \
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
       timeout 12 docker exec piwigo-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 18961' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n piwigo-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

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
initial=$(jq -er '.credentials | select(.username == "admin") | .password | select(length >= 32)' <<< "$details")
changed="U7$(openssl rand -hex 21)"
echo "::add-mask::$initial"
echo "::add-mask::$changed"
unset details
source_dir=/home/umbrel/umbrel/home/Piwigo

for phase in install restart; do
  for service in "$db" "$web"; do
    wait_for_service "$service"
    image=$(host docker inspect -f '{{.Image}}' "$service")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
    host docker inspect "$service" | jq -e '.[0] |
      .State.Running and (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
      .Config.User == "1000:1000" and .HostConfig.CapDrop == ["ALL"] and
      any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges"))' >/dev/null
  done
  host docker network inspect denny-piwigo_backend | jq -e '.[0].Internal' >/dev/null
  host docker inspect "$db" | jq -e '.[0].NetworkSettings.Networks | keys == ["denny-piwigo_backend"]' >/dev/null
  host docker inspect "$web" | jq -e '.[0].HostConfig.ReadonlyRootfs' >/dev/null
  if [[ $phase == install ]]; then
    host docker inspect "$web" | jq -e 'all(.[0].Mounts[]; .Destination != "/photos")' >/dev/null
    host docker exec "$web" cat /var/www/source/piwigo/themes/modus/screenshot.png > "$fixture/upload.png"
  else
    host docker inspect "$web" | jq -e 'any(.[0].Mounts[]; .Destination == "/photos" and .RW == false)' >/dev/null
    host docker exec "$web" sh -ec '
      test "$TZ" = Europe/Berlin
      test -s /var/www/html/piwigo/galleries/Library/Trip/sample.jpg
      if touch /photos/new.png 2>/dev/null; then exit 1; fi
    '
  fi
  printf '%s\n%s\n%s\n' "$password" "$initial" "$changed" | python3 -u .github/tests/piwigo/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel files.createDirectory.mutate --path /Home/Piwigo >/dev/null
    umbrel files.createDirectory.mutate --path /Home/Piwigo/Trip >/dev/null
    host docker cp "$web:/var/www/source/piwigo/themes/modus/skins/glacier-screenshot.jpg" "$source_dir/Trip/sample.jpg"
    host chown 1000:1000 "$source_dir/Trip/sample.jpg"
    original=$(host sha256sum "$source_dir/Trip/sample.jpg")
    umbrel apps.setSettings.mutate --appId "$app" \
      --environment '[{"name":"TZ","value":"Europe/Berlin"}]' \
      --folderAccess '[{"id":"photo-library","sourcePath":"/Home/Piwigo"}]' >/dev/null
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  else
    test "$original" = "$(host sha256sum "$source_dir/Trip/sample.jpg")"
  fi
done
echo "Verified Piwigo on native $arch"
