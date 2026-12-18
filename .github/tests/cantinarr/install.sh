#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Cantinarr check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-cantinarr
container=${app}_web_1
fixture="$RUNNER_TEMP/cantinarr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec cantinarr-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec cantinarr-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18500([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-cantinarr/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Cantinarr'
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
jq -e '.requiresHttps and .port == 18500' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:18500"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
request() { curl --noproxy '*' -sS --max-time 15 "$@"; }
ready() {
  for attempt in {1..90}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return 0
    fi
    sleep 2
  done
  echo 'Cantinarr did not pass its health check' >&2
  return 1
}
ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
host docker inspect "${app}_setup_1" | jq -e '.[0] |
  .HostConfig.NetworkMode == "none" and .State.Status == "exited" and .State.ExitCode == 0' >/dev/null
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (any(.Config.Env[]; startswith("INITIAL_PASSWORD=")) | not) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] == ["/config"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
web test -s /config/cantinarr.db
web test -s /config/encryption.key
web test -e /config/.umbrel-initialized
web wget -qO- http://denny-cantinarr:8585/api/health | jq -e '.status == "ok"' >/dev/null
key=$(web sha256sum /config/encryption.key)
initial=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app and .credentials.defaultUsername == "admin") | .credentials.defaultPassword | select(length >= 16)')
test "$password" != "$initial"
login() {
  jq -nc --arg pw "$1" '{username:"admin", password:$pw, device_name:"test"}' |
    request -f -H 'Content-Type: application/json' --data-binary @- "$origin/api/auth/login" |
    jq -er 'select(.user.role == "admin") | .access_token | select(length > 0)'
}
api() { request -f -H "Authorization: Bearer $token" "$@"; }
status() { request -w '%{http_code}' -o /dev/null "$@"; }
request -f "$origin/" -o "$fixture/index"
grep -q '<title>Cantinarr</title>' "$fixture/index"
request -f "$origin/flutter_bootstrap.js" -o "$fixture/bootstrap"
test -s "$fixture/bootstrap"
request -f "$origin/api/health" | jq -e '.status == "ok"' >/dev/null
request -f "$origin/api/auth/status" | jq -e '.needs_setup == false' >/dev/null
test "$(status "$origin/api/config")" = 401
test "$(status -H 'Content-Type: application/json' -d '{"username":"second","password":"another-password"}' "$origin/api/auth/setup")" = 409
token=$(login "$initial")
api "$origin/api/auth/me" | jq -e '.username == "admin" and .has_password' >/dev/null
api "$origin/api/config" | jq -er 'select(.server_name == "Cantinarr") | .version'
changed=$(openssl rand -hex 20)
api -H 'Content-Type: application/json' -d "{\"password\":\"$changed\"}" "$origin/api/auth/password" | jq -e '.status == "ok"' >/dev/null
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"CANTINARR_SERVER_NAME","value":"Household"}]' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
test "$key" = "$(web sha256sum /config/encryption.key)"
token=$(login "$changed")
api "$origin/api/config" | jq -e '.server_name == "Household"' >/dev/null
test "$(jq -nc --arg pw "$initial" '{username:"admin",password:$pw}' | status -H 'Content-Type: application/json' --data-binary @- "$origin/api/auth/login")" = 401
echo "Verified Cantinarr on $arch, including HTTPS, closed setup, account changes, callback DNS and restart"
