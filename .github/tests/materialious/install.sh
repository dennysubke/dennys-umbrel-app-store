#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "materialious check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-materialious
fixture="$RUNNER_TEMP/materialious"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec materialious-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec materialious-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18951([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-materialious/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install materialious'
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
       timeout 12 docker exec materialious-host umbreld client user.exists.query >/dev/null 2>&1; then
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
jq -e '.port == 18951' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n materialious-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
ready() {
  local image
  for attempt in {1..60}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$web" 2>/dev/null || true) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$web" | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    .Config.User == "1000:1000" and
    .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
    .HostConfig.CapDrop == ["ALL"] and (.HostConfig.PortBindings // {} | length == 0) and
    any(.HostConfig.SecurityOpt[]; startswith("no-new-privileges")) and
    (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
    any(.Mounts[]; .Destination == "/materialious-data" and .RW) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$web")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
}
library=/home/umbrel/umbrel/app-data/denny-materialious/data/library
account_password=$(openssl rand -hex 18)
echo "::add-mask::$account_password"
browse() {
  echo "Testing $1 on $arch"
  printf '%s\n%s\n' "$password" "$account_password" | python3 -u .github/tests/materialious/browser.py "$domain" "$1"
}

ready
browse initial
host test -s "$library/materialious.db"
test "$(host stat -c '%u:%g' "$library/materialious.db")" = 1000:1000
# Wait for the new environment to take effect before doing a full stop/start.
umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"PUBLIC_REGISTRATION_ALLOWED","value":"false"},
                  {"name":"PUBLIC_DEFAULT_INVIDIOUS_INSTANCE","value":"http://127.0.0.1:19038"}]' >/dev/null
for attempt in {1..90}; do
  if host docker exec "$web" printenv PUBLIC_REGISTRATION_ALLOWED 2>/dev/null | grep -qx false; then break; fi
  sleep 2
done
test "$(host docker exec "$web" printenv PUBLIC_REGISTRATION_ALLOWED)" = false
ready
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
ready

# Serve generated DASH segments from the app container's temporary filesystem.
# No test endpoint or test data is included in the installed package.
clip="$fixture/clip"
mkdir -p "$clip"
cp .github/tests/materialious/source.cjs "$clip/"
src="testsrc2=size=320x180:rate=15:duration=14"
ffmpeg -v error -f lavfi -i "$src" -c:v libvpx-vp9 -b:v 160k -g 30 -speed 6 -threads 2 \
  -f dash -seg_duration 2 -use_timeline 0 -use_template 1 "$clip/test.mpd"
ffmpeg -v error -f lavfi -i "$src" -frames:v 1 -threads 1 "$clip/poster.jpg"
(cd "$clip" && tar -cf - source.cjs poster.jpg test.mpd *.webm) | \
  docker exec -i materialious-host docker exec -i "$web" sh -ec 'mkdir /tmp/clip && tar -C /tmp/clip -xf -'
host docker exec -d -w /tmp/clip "$web" node source.cjs
browse restart
echo "Verified Materialious on $arch"
