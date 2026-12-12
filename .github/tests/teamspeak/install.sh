#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "TeamSpeak check failed at %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077

app=denny-teamspeak
web=${app}_web_1
fixture="$RUNNER_TEMP/teamspeak"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec teamspeak-host "$@"; }
umbrel() { host umbreld client "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name TeamSpeak --password disposable-teamspeak-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install TeamSpeak'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8949' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:8949"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" \
    --resolve "$domain:443:127.0.0.1" --resolve "$domain:8949:127.0.0.1" \
    --max-time 20 -sS "$@"
}
client() { request -f -b "$fixture/cookies" -H "Origin: $origin" "$@"; }
server=${app}_server_1
check() {
  local state
  for attempt in {1..75}; do
    state=$(client "$origin/api/status" 2>/dev/null | jq -r .stage || true)
    [[ $state == license ]] && break
    sleep 2
  done
  [[ $state == license ]]
  for route in / /api/status /app.js /api/key; do
    [[ $(request -o /dev/null -w '%{http_code}' "$origin$route") == 302 ]]
  done
  client "$origin/" | grep -q 'Set up TeamSpeak'
  client "$origin/app.js" > "$fixture/app.js"
  node --check "$fixture/app.js"
  client "$origin/style.css" -o /dev/null
  client "$origin/mark.svg" -o /dev/null
  [[ $(request -b "$fixture/cookies" -H "Origin: $origin" --json '{}' -o /dev/null -w '%{http_code}' "$origin/api/accept") == 403 ]]
  for service in "$web" "$server"; do
    host docker inspect "$service" | jq -e '.[0] | .State.Running and .HostConfig.ReadonlyRootfs and
      .Config.User == "1000:1000" and (.HostConfig.Privileged == false)' >/dev/null
  done
  host docker inspect "$web" | jq -e '.[0] |
    (.NetworkSettings.Networks | keys == ["denny-teamspeak_teamspeak"]) and
    (.HostConfig.PortBindings | keys == ["30034/tcp","9990/udp"])' >/dev/null
  echo "Checking isolation and mount permissions"
  host docker inspect "$server" | jq -e '.[0] |
    (.HostConfig.NetworkMode | startswith("container:")) and
    (.Mounts | any(.Destination == "/setup" and .RW == false)) and
    (.Mounts | any(.Destination == "/var/ts3server" and .RW == true)) and
    (.HostConfig.PortBindings // {} | length == 0)' >/dev/null
  host docker exec "$web" sh -ec 'touch /setup/write-test && rm /setup/write-test'
  host docker exec "$server" sh -exc '
    test ! -f /setup/accepted-3.13.9
    test ! -f ts3server.sqlitedb
    test -z "$TS3SERVER_LICENSE"
    touch /var/ts3server/write-test && rm /var/ts3server/write-test
    if touch /setup/blocked 2>/dev/null; then exit 1; fi
    test ! -e /tmp/server.ini
  '
}

echo 'Verifying Umbrel login and the license gate'
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data '{"password":"disposable-teamspeak-host"}' "https://$domain/trpc/user.login" -o /dev/null
check

# Match the executables from TeamSpeak's 3.13.9 Alpine and Linux archives.
# Exercise the loader up to the license prompt, with no acceptance or listener.
case "$(uname -m)" in
  x86_64)
    expected=0b80985c7e1eddcd6997602eb0b56d328b5718a7adae98520015947cf148d81d
    exe=/opt/ts3server/ts3server ;;
  aarch64|arm64)
    expected=9e37899d3cf2b81e449ba1b23cb78cec98e6ae3116f7bc05422e5160b6d60c5f
    exe=/teamspeak/ts3server ;;
  *) exit 1 ;;
esac
echo "Checking $exe and the TeamSpeak license prompt"
host docker exec "$server" sha256sum "$exe" | grep -q "^$expected "
host docker exec "$server" sh -ec '
  unset TS3SERVER_LICENSE
  if test -x /usr/bin/box64; then
    export BOX64_LD_LIBRARY_PATH=/teamspeak BOX64_DYNACACHE=0
    set -- /usr/bin/box64 /teamspeak/ts3server
  else
    set -- /opt/ts3server/ts3server
  fi
  output=$("$@" 2>&1) || true
  printf "%s\n" "$output"
  printf "%s\n" "$output" | grep -qi license
'
host docker exec "$server" sh -ec 'echo data > /var/ts3server/check'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check
host docker exec "$server" grep -qx data /var/ts3server/check
echo 'Verified the correct binary, isolated services, HTTPS, license prompt and persistent storage.'
