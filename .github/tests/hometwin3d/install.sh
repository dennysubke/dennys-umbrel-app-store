#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "HomeTwin3D check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-hometwin3d
container=${app}_web_1
fixture="$RUNNER_TEMP/hometwin3d"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec hometwin3d-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec hometwin3d-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])13034([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-hometwin3d/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install HomeTwin3D'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
python3 -m venv "$fixture/venv"
"$fixture/venv/bin/pip" -q install websockets==15.0.1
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
jq -e '.requiresHttps and .port == 13034' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:13034"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
request() { curl --noproxy '*' -sS --max-time 15 "$@"; }
status() { request -o /dev/null -w '%{http_code}' "$@"; }
ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       [[ $(status "$origin/" 2>/dev/null || true) == 302 ]]; then
      return 0
    fi
    sleep 2
  done
  echo "HomeTwin3D did not become ready behind the Umbrel login" >&2
  return 1
}
ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-hometwin3d_hometwin3d"]) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] == ["/data"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
for path in / '/?daydemo' /simulation_model.glb /ha-ws /shared/state.json /shared/check-pin; do
  test "$(status "$origin$path")" = 302
done
cookies="$fixture/cookies"
request -f -c "$cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
api() { request -f -b "$cookies" -H "Origin: $origin" "$@"; }
api "$origin/?daydemo" -o "$fixture/index"
grep -q '<title>HomeTwin3D</title>' "$fixture/index"
script=$(grep -oE 'assets/index-[A-Za-z0-9_-]+\.js' "$fixture/index" | head -1)
api "$origin/$script" -o "$fixture/app.js"
test -s "$fixture/app.js"
api "$origin/simulation_model.glb" -o "$fixture/demo.glb"
test "$(head -c 4 "$fixture/demo.glb")" = glTF
echo "Verified native $arch image, HTTPS, login, JS and simulation model"

pin=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app) | .credentials.defaultPassword | select(length == 64)')
test "$(status -b "$cookies" "$origin/shared/state.json")" = 404
test "$(status -b "$cookies" -H "Origin: $origin" -X POST "$origin/shared/check-pin")" = 403
test "$(status -b "$cookies" -H "Origin: $origin" -X PUT -d '{}' "$origin/shared/state.json")" = 403
write() { api -H "X-HomeTwin-Pin: $pin" "$@"; }
write -X POST "$origin/shared/check-pin"
write -X PUT -d '{"format":1,"revision":7}' "$origin/shared/state.json"
write -T "$fixture/demo.glb" "$origin/shared/model.glb"
write -T "$fixture/demo.glb" "$origin/shared/objects/lamp.glb"
test "$(status -b "$cookies" -H "Origin: $origin" -X DELETE "$origin/shared/model.glb")" = 403
test "$(status -b "$cookies" "$origin/shared/other.txt")" = 404
test "$(status -b "$cookies" "$origin/ha-camera/unrelated.foo")" = 404
test "$(status -b "$cookies" "$origin/api/calendar")" = 404

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
api "$origin/shared/state.json" | jq -e '.format == 1 and .revision == 7' >/dev/null
for path in model.glb objects/lamp.glb; do
  api "$origin/shared/$path" -o "$fixture/saved.glb"
  cmp "$fixture/demo.glb" "$fixture/saved.glb"
  write -X DELETE "$origin/shared/$path"
  test "$(status -b "$cookies" "$origin/shared/$path")" = 404
done
write -X DELETE "$origin/shared/state.json"
echo "Verified PIN, model and object storage, restart and deletion on $arch"

# As in the official Umbrel package, HA uses the host network. Bind only
# to this disposable machine's Docker bridge and use a virtual switch.
gateway=$(web awk '$2 == "umbrel-host" {print $1;exit}' /etc/hosts)
[[ $gateway =~ ^[0-9.]+$ ]]
# Check both image routes with synthetic headers before starting HA.
python3 .github/tests/hometwin3d/media.py "$fixture" "$domain" "$gateway"
host mkdir -p /tmp/test-ha
docker exec -i hometwin3d-host sh -c 'cat > /tmp/test-ha/configuration.yaml' <<CONFIG
homeassistant:
  name: Umbrel test
  time_zone: UTC
  country: DE
  unit_system: metric
http:
  server_host: $gateway
api:
frontend:
websocket_api:
onboarding:
input_boolean:
  test_lamp:
    initial: false
CONFIG
host docker run -d --name test-ha --network host -v /tmp/test-ha:/config \
  homeassistant/home-assistant:2026.12.2@sha256:03c0f60f78b6957be16883a996aca11ba3b8bb9cdde4110e6f926a85cdcb2c6d
for attempt in {1..100}; do
  if [[ $(status "http://$gateway:8123/api/onboarding" 2>/dev/null || true) == 200 ]]; then break; fi
  sleep 2
done
"$fixture/venv/bin/python" .github/tests/hometwin3d/home_assistant.py "$fixture" "$domain" "$gateway"
echo "Authenticated with Home Assistant and turned on a virtual lamp over WSS on $arch"
