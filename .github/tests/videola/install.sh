#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Videola check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-videola
container=${app}_web_1
fixture="$RUNNER_TEMP/videola"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec videola-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec videola-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18499([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-videola/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Videola'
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
jq -e '.requiresHttps and .port == 18499' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:18499"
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
  echo 'Videola did not pass its authenticated health check' >&2
  return 1
}
ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-videola_videola"]) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] | sort == ["/data","/tmp"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
web test -w /tmp
web test -w /data
test "$(web printenv VIDEOLA_MAX_FETCH_BYTES)" = 536870912
token=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app) | .credentials.defaultPassword | select(length >= 16)')
test "$token" = "$(web printenv VIDEOLA_TOKEN)"
api() { request -f -H "Authorization: Bearer $token" "$@"; }
status() { request -w '%{http_code}' -o /dev/null "$@"; }
test "$(status "$origin/")" = 302
test "$(status "$origin/api/fetch/ready")" = 302
test "$(status "$origin/api/destinations")" = 302
test "$(status "$origin/api/projects")" = 401
test "$(status -H 'Authorization: Bearer wrong' "$origin/api/health")" = 401
api "$origin/api/health" | jq -e '.ok and .storageRoot == "/data"' >/dev/null
api "$origin/api/schema" | jq -e '.commands | any(.command == "clip.add")' >/dev/null
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
request -f -b "$fixture/cookies" "$origin/" -o "$fixture/index"
grep -q '<title>Videola</title>' "$fixture/index"
asset=$(grep -Eo '/assets/index-[a-zA-Z0-9_-]+\.js' "$fixture/index" | head -1)
request -f -b "$fixture/cookies" "$origin$asset" -o "$fixture/editor.js"
test "$(wc -c < "$fixture/editor.js")" -gt 100000
test "$(status -b "$fixture/cookies" "$origin/api/fetch/ready")" = 401
api -b "$fixture/cookies" "$origin/api/fetch/ready" | jq -e '.available' >/dev/null
api -b "$fixture/cookies" "$origin/api/destinations" | jq -e '.destinations == []' >/dev/null

# Import a small local WebM, save an archive and reopen it in a fresh process.
projects="$origin/api/projects"
sample=.github/tests/opencut/sample.webm
id=$(api -X POST "$projects" | jq -er '.id')
api --data-binary "@$sample" "$projects/$id/media?name=sample.webm&mime=video%2Fwebm" | jq -e '.mediaId' >/dev/null
api -X PUT -H 'Content-Type: application/json' -d '{"path":"cut.videola"}' "$projects/$id/file" | jq -e '.source == "cut.videola"' >/dev/null
web test -s /data/cut.videola
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"VIDEOLA_LOCALE","value":"de"}]' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
test "$(web printenv VIDEOLA_LOCALE)" = de
id=$(api -H 'Content-Type: application/json' -d '{"path":"cut.videola"}' "$projects" | jq -er '.id')
api "$projects/$id" | jq -e '.project.library | length == 1' >/dev/null
api "$projects/$id/file" -o "$fixture/cut.videola"
unzip -p "$fixture/cut.videola" 'media/*.webm' | cmp - "$sample"
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' |
  docker exec -i videola-host docker exec -i "$container" node /app/mcp.mjs |
  jq -e '.result.tools | any(.name == "project_open") and any(.name == "project_save")' >/dev/null
echo "Verified Videola on $arch, including login, server token, link tools, media, restart and MCP"
