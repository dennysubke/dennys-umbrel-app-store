#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenFlightWall check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-openflightwall
container=${app}_web_1
fixture="$RUNNER_TEMP/openflightwall"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec openflightwall-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec openflightwall-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])5057([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-openflightwall/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenFlightWall'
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
jq -e '.requiresHttps and .port == 5057' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:5057"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
request() { curl --noproxy '*' -sS --max-time 15 "$@"; }
status() { request -o /dev/null -w '%{http_code}' "$@"; }
ready() {
  for attempt in {1..80}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       [[ $(status "$origin/" 2>/dev/null || true) == 302 ]]; then
      return 0
    fi
    sleep 2
  done
  echo "OpenFlightWall did not become ready behind the Umbrel login" >&2
  return 1
}
ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-openflightwall_flightwall"]) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] == ["/data"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
for path in / '/?wall=1' /api/config /api/version /api/flights; do
  test "$(status "$origin$path")" = 302
done
cookies="$fixture/cookies"
request -f -c "$cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
api() { request -f -b "$cookies" -H "Origin: $origin" "$@"; }
api "$origin/?wall=1" -o "$fixture/index"
grep -q '<title>OpenFlightWall</title>' "$fixture/index"
grep -q 'id="wall-btn"' "$fixture/index"
api "$origin/api/version" | jq -e '.current == "1.3.0" and .latest == null and (.update_available | not)' >/dev/null
anonymous() {
  api "$origin/api/config" | jq -e '.writable and (.configured | not) and .source == "none" and .rate.last_mode == "anonymous"' >/dev/null
}
anonymous
test "$(status -b "$cookies" "$origin/api/flights?lat=91&lon=0")" = 400
test "$(status -b "$cookies" -H "Origin: $origin" -H 'Content-Type: application/json' -d '{}' "$origin/api/config")" = 400
echo "Verified native $arch image, HTTPS login, wall mode, keyless start and API validation"

# Exercise the real credential writer in a separate process. Stub only the
# token exchange so this test never sends a secret or consumes OpenSky credits.
web python -c '
import app, secrets
from unittest.mock import patch
fake = dict(client_id="fixture-client", client_secret=secrets.token_hex(16))
with patch.object(app, "_opensky_fetch_token", return_value=("fixture", 600)):
    response = app.app.test_client().post("/api/config", json=fake, base_url="https://umbrel.local:5057")
assert response.status_code == 200 and response.json["persisted"]
assert fake["client_secret"] not in response.text
assert app.CREDS_FILE.stat().st_mode & 0o777 == 0o600
'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
api "$origin/api/config" | jq -e '.configured and .source == "ui" and .writable and (has("client_secret") | not)' >/dev/null
api -X DELETE "$origin/api/config" | jq -e '.ok and (.configured | not)' >/dev/null
web test ! -e /data/opensky_creds.json
anonymous
echo "Verified private file mode, persistence after restart and removal via Settings on $arch"
