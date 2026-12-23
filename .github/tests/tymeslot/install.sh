#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "tymeslot check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-tymeslot
fixture="$RUNNER_TEMP/tymeslot"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec tymeslot-host "$@"; }
umbrel() { timeout --kill-after=5s 900 docker exec tymeslot-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28413([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-tymeslot/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Tymeslot'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
# Serve the fixture on Umbrel's own loopback. Only the URL file needs writes.
host_ip=$(docker inspect -f '{{.NetworkSettings.Networks.testlan.IPAddress}}' tymeslot-host)
[[ $host_ip =~ ^10\.211\.57\.[0-9]+$ ]]
touch "$fixture/url"
docker run -d --name tymeslot-repo --network container:tymeslot-host \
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
       timeout 12 docker exec tymeslot-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.requiresHttps and .port == 28413' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '%s %s\n' "$host_ip" "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n tymeslot-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac

web=${app}_web_1
account="Aa9!$(openssl rand -hex 13)"
echo "::add-mask::$account"
dav_pass=$(openssl rand -hex 18)
echo "::add-mask::$dav_pass"
mkdir -p "$fixture/demo"
export SCREEN_DIR="$fixture/demo"
umbrel apps.list.query | jq -e --arg app "$app" 'any(.[]; .id == $app and .appProxyAuth.enabled)' >/dev/null

# setSettings returns before the old container is replaced. Do not accept
# a healthy instance until it has the environment we are about to test.
wait_for_app() {
  for attempt in {1..100}; do
    if host docker inspect "$web" 2>/dev/null |
      jq -e --arg setting "ALLOW_PRIVATE_IPS_FOR_CALENDAR=$1" '.[0] |
        .State.Health.Status == "healthy" and any(.Config.Env[]; . == $setting)' >/dev/null; then
      return 0
    fi
    sleep 2
  done
  echo 'Tymeslot did not become healthy' >&2
  return 1
}

check_container() {
  wait_for_app "$1"
  host docker inspect "$web" | jq -e '.[0] |
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    any(.Mounts[]; .Destination == "/app/data" and .RW) and
    any(.Mounts[]; .Destination == "/var/lib/postgresql/data" and .RW) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock") and
    (.NetworkSettings.Networks | keys == ["denny-tymeslot_tymeslot"])' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker exec "$web" sh -ec '
    test "$PHX_HOST" = "$1"
    test "$URL_PORT" = 28413
    test "$URL_SCHEME" = https
    test "$EMAIL_ADAPTER" = test
    test "$ALLOW_PRIVATE_IPS_FOR_CALENDAR" = "$2"
    test "$ALLOW_PRIVATE_IPS_FOR_VIDEO" = false
    test -n "$GOOGLE_STATE_SECRET"
    test -n "$OUTLOOK_STATE_SECRET"
    test "$GOOGLE_STATE_SECRET" != "$OUTLOOK_STATE_SECRET"
    test -s /var/lib/postgresql/data/pgdata/PG_VERSION
    test -w /app/data/uploads
    pg_isready -q -h 127.0.0.1 -U tymeslot -d tymeslot
  ' sh "$domain" "$1"
}

check_container false
# Use a private, disposable WebDAV server only for the test. No public listener.
host docker network create --internal ci-caldav >/dev/null
host docker run -d --name calendar --network ci-caldav \
  --security-opt=no-new-privileges --read-only --tmpfs /tmp:mode=1777 \
  --entrypoint /bin/sh tomsquest/docker-radicale:3.5.4.0@sha256:99a1145aafab55f211389a303a553109d06ff2c00f634847a52b8561bd01f172 \
  -ec 'until test -s /tmp/users; do sleep 0.2; done
    exec docker-entrypoint.sh /venv/bin/radicale --config /config/config \
      --auth-type htpasswd --auth-htpasswd-filename /tmp/users --auth-htpasswd-encryption plain' >/dev/null
printf 'alex:%s\n' "$dav_pass" | docker exec -i tymeslot-host docker exec -i calendar sh -ec \
  'cat >/tmp/users.new && chmod 644 /tmp/users.new && mv /tmp/users.new /tmp/users'
host docker exec calendar curl -fsS --retry 10 --retry-connrefused --retry-delay 1 \
  -u "alex:$dav_pass" -X PROPFIND -H "Depth: 0" http://127.0.0.1:5232/alex/ >/dev/null
host docker exec calendar curl -fsS -u "alex:$dav_pass" -X MKCALENDAR \
  -H 'Content-Type: application/xml' \
  --data '<C:mkcalendar xmlns:C="urn:ietf:params:xml:ns:caldav" xmlns:D="DAV:"><D:set><D:prop><D:displayname>Studio</D:displayname></D:prop></D:set></C:mkcalendar>' \
  http://127.0.0.1:5232/alex/studio/ >/dev/null

# An explicit user setting enables discovery of the test LAN calendar.
umbrel apps.setSettings.mutate --appId "$app" --environment \
  '[{"name":"ALLOW_PRIVATE_IPS_FOR_CALENDAR","value":"true"},{"name":"EMAIL_FROM_NAME","value":"Oak Studio"}]' >/dev/null
for phase in install restart; do
  check_container true
  host docker network connect ci-caldav "$web"
  host docker exec "$web" sh -ec '
    test "$EMAIL_FROM_NAME" = "Oak Studio"
    cd /app/data
    for key in .secret_key_base .data_encryption_key .postgres_password; do
      test -s "$key" && test "$(stat -c %a "$key")" = 600 || exit 1
    done
    sha256sum .secret_key_base .data_encryption_key .postgres_password
  ' > "$fixture/keys-$phase"
  if [[ $phase == restart ]]; then cmp -s "$fixture/keys-install" "$fixture/keys-restart"; fi
  printf '%s\n%s\n%s\n' "$password" "$account" "$dav_pass" | \
    xvfb-run -a python3 -u .github/tests/tymeslot/browser.py "$domain" "$phase"
  # A browser confirmation alone does not prove that the calendar write succeeded.
  for attempt in {1..45}; do
    if host docker exec calendar grep -rqs 'BEGIN:VEVENT' /data/collections/collection-root/alex/studio; then break; fi
    sleep 2
  done
  host docker exec calendar grep -rqs 'BEGIN:VEVENT' /data/collections/collection-root/alex/studio
  echo "Confirmed the CalDAV event on $phase"
  host docker network disconnect ci-caldav "$web"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app" >/dev/null
    umbrel apps.start.mutate --appId "$app" >/dev/null
  fi
done
echo "Verified Tymeslot on native $arch"
