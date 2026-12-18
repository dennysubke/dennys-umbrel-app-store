#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Kapowarr check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-kapowarr
container=${app}_web_1
fixture="$RUNNER_TEMP/kapowarr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec kapowarr-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec kapowarr-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])13039([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-kapowarr/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Kapowarr'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..200}; do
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
  tail -60 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 13039' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n kapowarr-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"


ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if [[ $(host docker inspect "$container" -f '{{.RestartCount}}') -ge 3 ]]; then return 1; fi
    sleep 3
  done
  return 1
}

for phase in install restart; do
  ready
  [[ $(web uname -m) == "$(uname -m)" ]]
  host docker inspect "$container" | jq -e '.[0] |
    .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
    (.HostConfig.Privileged | not) and (.HostConfig.CapDrop | index("ALL") != null) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-kapowarr_kapowarr"]) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  web sh -ec '
    test -s /app/db/Kapowarr.db
    test -w /app/db && test -w /app/temp_downloads && test -w /comics
    test -w /app/logs && test ! -w /app/frontend/templates/base.html
    test "$(sha256sum /app/frontend/static/js/socket.io.min.js | cut -d" " -f1)" = 73eba16bc895fdfa454e27ecb80def31ede8d861f99e175ff93b110eabec044f
  '
  printf '%s' "$password" | python3 -u .github/tests/kapowarr/browser.py "$domain" "$phase" "$fixture"
  web sh -ec 'test -s /app/logs/Kapowarr.log && ! grep -Eq "Settings changed:|Setting api key regenerated:" /app/logs/Kapowarr.log'
  if [[ $phase == install ]]; then
    host docker inspect "$container" | jq -e 'any(.[0].Mounts[];
      .Destination == "/comics" and (.Source | endswith("/Downloads/Kapowarr/Comics")) and .RW)' >/dev/null
    # Build an original test archive and exercise the real converter without
    # ComicVine credentials or external downloads.
    docker exec -i kapowarr-host docker exec -i "$container" python3 - <<'PYTHON'
from zipfile import ZipFile
from backend.implementations.converters import zip_to_cbz
with ZipFile('/comics/demo.zip', 'w') as archive:
    archive.writestr('001.txt', b'Kapowarr')
result, = zip_to_cbz('/comics/demo.zip')
assert result == '/comics/demo.cbz'
with ZipFile(result) as archive:
    assert archive.read('001.txt') == b'Kapowarr'
PYTHON
    web sh -ec 'echo library > /comics/test.txt; echo partial > /app/temp_downloads/test.txt'
    umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
    # Umbrel applies settings asynchronously. Wait for the new container,
    # since a healthy response can still come from the old instance.
    for attempt in {1..90}; do
      if [[ $(web printenv TZ 2>/dev/null || true) == Europe/Berlin ]]; then break; fi
      sleep 2
    done
    [[ $(web printenv TZ) == Europe/Berlin ]]
    ready
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    web sh -ec '
      test -s /comics/demo.cbz
      test "$(cat /comics/test.txt)" = library
      test "$(cat /app/temp_downloads/test.txt)" = partial
      test "$TZ" = Europe/Berlin
    '
    umbrel files.createDirectory.mutate --path "/Home/ComicShelf" >/dev/null
    umbrel files.createDirectory.mutate --path "/Home/ComicShelf/selected" >/dev/null
    umbrel apps.setSettings.mutate --appId "$app" \
      --folderAccess '[{"id":"comics","sourcePath":"/Home/ComicShelf"}]' \
      --environment '[{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
    for attempt in {1..90}; do
      if web test -d /comics/selected 2>/dev/null; then break; fi
      sleep 2
    done
    web test -d /comics/selected
    ready
    host docker inspect "$container" | jq -e 'any(.[0].Mounts[];
      .Destination == "/comics" and (.Source | endswith("/ComicShelf")) and .RW)' >/dev/null
    web sh -ec 'test ! -e /comics/test.txt && echo custom > /comics/custom.txt'
    host test -s /home/umbrel/umbrel/home/Downloads/Kapowarr/Comics/test.txt
    umbrel files.list.query --path /Home/ComicShelf |
      jq -e 'any(.. | objects; .name? == "custom.txt")' >/dev/null
  fi
done
echo "Verified Kapowarr on $(uname -m)"
