#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "WanderGrid check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-wandergrid
container=${app}_web_1
fixture="$RUNNER_TEMP/wandergrid"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec wandergrid-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec wandergrid-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])4921([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-wandergrid/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install WanderGrid'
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
jq -e '.requiresHttps and .port == 4921' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:4921"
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
  host docker logs --tail 35 "$container" 2>&1 | grep -E "Cannot find module|Error: |Database connection attempt|Initializing|permission denied" | sed -E "s#[[:alnum:]]{28,}#[redacted]#g" >&2 || true
  echo 'WanderGrid did not pass its health check' >&2
  return 1
}
ready
web test -f /app/attachments/attachments.js
web test -w /data/attachments
for service in web db; do
  image=$(host docker inspect -f '{{.Image}}' "${app}_${service}_1")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
done
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-wandergrid_database", "denny-wandergrid_frontend"]) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] == ["/data/attachments"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
host docker inspect "${app}_db_1" | jq -e '.[0] |
  (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-wandergrid_database"])' >/dev/null
test "$(host docker exec "${app}_db_1" psql -U postgres -d wandergrid -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='wandergrid'")" = f
test "$(request -w '%{http_code}' -o /dev/null "$origin/")" = 302
test "$(request -w '%{http_code}' -o /dev/null "$origin/api/auth/setup-status")" = 302
test "$(request -w '%{http_code}' -o /dev/null "$origin/api/calendar/token")" = 302
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
status() { request -o /dev/null -w '%{http_code}' "$@"; }
app_request() { request -f -b "$fixture/cookies" "$@"; }
as_user() { app_request -H "Authorization: Bearer $token" "$@"; }
json=(-H 'Content-Type: application/json')
app_request "$origin/" -o "$fixture/index"
grep -q '<title>WanderGrid</title>' "$fixture/index"
asset=$(grep -Eo '/assets/index-[a-zA-Z0-9_-]+\.js' "$fixture/index" | head -1)
app_request "$origin$asset" -o "$fixture/client.js"
test "$(wc -c < "$fixture/client.js")" -gt 100000
app_request "$origin/api/health" | jq -e '.status == "ok"' >/dev/null
app_request "$origin/api/auth/setup-status" | jq -e '.needsSetup and (.allowSelfRegistration == false)' >/dev/null
test "$(status -b "$fixture/cookies" "$origin/api/trips")" = 401
account=$(jq -nc --arg pw "Test-$(openssl rand -hex 18)" '{name:"Alex", email:"alex@example.invalid", password:$pw}')
token=$(app_request "${json[@]}" -d "$account" "$origin/api/auth/register" | jq -er 'select(.user.role == "Admin") | .token | select(length > 0)')
app_request "$origin/api/auth/setup-status" | jq -e '(.needsSetup == false) and (.allowSelfRegistration == false)' >/dev/null
test "$(status -b "$fixture/cookies" "${json[@]}" -d "${account/alex@/other@}" "$origin/api/auth/register")" = 403
as_user "${json[@]}" -d '{"id":"coast","name":"North Sea","startDate":"2027-05-07","endDate":"2027-05-09","status":"Upcoming","participants":["alex@example.invalid"]}' "$origin/api/trips" >/dev/null
as_user "$origin/api/attachments/status" | jq -e '.enabled and .writable' >/dev/null
printf '%%PDF-1.4\n%% test booking\n%%%%EOF\n' > "$fixture/ticket.pdf"
file_id=$(as_user -H 'Content-Type: application/pdf' --data-binary "@$fixture/ticket.pdf" "$origin/api/attachments?kind=trip&entity=coast&name=ticket.pdf" | jq -er '.id | select(startswith("att-"))')
feed=$(as_user "$origin/api/calendar/token" | jq -er .token)
feed_url="$origin/api/calendar/$feed/feed.ics"
request -f "$feed_url" -o "$fixture/trip.ics"
grep -q 'BEGIN:VCALENDAR' "$fixture/trip.ics"
grep -q "UID:coast@wandergrid.app" "$fixture/trip.ics"
echo 'Verified setup, sign-up policy, trip, file storage and calendar feed'
verify_restart() {
  as_user "$origin/api/trips" | jq -e 'any(.[]; .id == "coast" and .name == "North Sea")' >/dev/null
  as_user "$origin/api/attachments/$file_id/file" -o "$fixture/restored.pdf"
  cmp "$fixture/ticket.pdf" "$fixture/restored.pdf"
  token=$(app_request "${json[@]}" -d "$account" "$origin/api/auth/login" | jq -er '.token | select(length > 0)')
  as_user -X POST "$origin/api/calendar/token/rotate" | jq -e --arg old "$feed" '.token != $old' >/dev/null
  test "$(status "$feed_url")" = 404
  echo 'Verified persistent session, trip, ticket, login and calendar revocation'
}
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"SESSION_TTL","value":"12h"}]' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
test "$(web printenv SESSION_TTL)" = 12h
verify_restart
echo "WanderGrid checks passed on $arch"
