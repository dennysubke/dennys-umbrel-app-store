#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Contrack check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-contrack
container=${app}_web_1
fixture="$RUNNER_TEMP/contrack"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec contrack-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec contrack-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])3210([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-contrack/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Contrack'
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
jq -e '.requiresHttps and .port == 3210' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:3210"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
request() { curl --noproxy '*' -sS --max-time 25 "$@"; }
status() { request -o /dev/null -w '%{http_code}' "$@"; }
ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       [[ $(status "$origin/" 2>/dev/null || true) == 302 ]]; then
      return 0
    fi
    sleep 2
  done
  host docker logs --tail 40 "$container" 2>&1 | grep -Ei 'migration|permission denied|EACCES|ERROR|listening' >&2 || true
  echo 'Contrack did not become healthy behind Umbrel login' >&2
  return 1
}
ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-contrack_contrack"]) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] == ["/app/data"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$")) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
web test -w /app/data
web node scripts/model-smoke.ts

for path in / /api/auth/status /api/contacts /api/backups /api/mcp; do
  test "$(status "$origin$path")" = 302
done
cookies="$fixture/umbrel.cookies"
request -f -c "$cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
browser() { request -f -b "$cookies" -H "Origin: $origin" "$@"; }
json=(-H 'Content-Type: application/json')
browser "$origin/" -o "$fixture/index"
grep -q '<title>Contrack</title>' "$fixture/index"
asset=$(grep -Eo '/assets/index-[a-zA-Z0-9_-]+\.js' "$fixture/index" | head -1)
browser "$origin$asset" -o "$fixture/client.js"
test "$(wc -c < "$fixture/client.js")" -gt 100000
browser "$origin/healthz" | jq -e '.status == "ok" and .schema.migration == .schema.expects' >/dev/null
browser "$origin/api/auth/status" | jq -e --arg url "$origin" \
  '.authRequired and .setupRequired and (.authenticated | not) and .publicUrl == $url' >/dev/null
test "$(status -b "$cookies" "$origin/api/contacts")" = 401
account=$(jq -nc --arg pw "$(openssl rand -hex 21)" \
  '{username:"alix",email:"alix@example.com",displayName:"Alix",password:$pw}')
session="$fixture/session.cookies"
browser -c "$session" "${json[@]}" -d "$account" "$origin/api/auth/setup" |
  jq -e '.user.role == "admin"' >/dev/null
grep -q 'contrack_session' "$session"
test "$(status -b "$cookies" -H "Origin: $origin" "${json[@]}" -d "$account" "$origin/api/auth/setup")" = 409
signed_in() { request -f -b "$session" -H "Origin: $origin" "$@"; }
signed_in "$origin/api/auth/status" |
  jq -e '.authenticated and (.setupRequired | not) and (.registrationOpen | not)' >/dev/null
signed_in "$origin/api/geo/lookups" | jq -e '.off and .lockedByEnv' >/dev/null
echo 'Verified Umbrel and Contrack sign-in, closed setup and disabled address lookups'
person='{"name":"Sam Gardner","role":"Architect","tags":["book club"],"isTracked":true,"cadenceDays":30,"emails":[{"email":"sam@example.com","label":"work"}]}'
id=$(signed_in "${json[@]}" -d "$person" "$origin/api/contacts" | jq -er .id)
base="$origin/api/contacts/$id"
note='{"type":"call","title":"Book club","content":"Sam picked a new book","actionItem":{"title":"Share the reading list","dueAt":"2027-01-15"}}'
signed_in "${json[@]}" -d "$note" "$base/interactions" | jq -e '.type == "call"' >/dev/null
check_data() {
  signed_in "$base" | jq -e '.name == "Sam Gardner" and .isTracked and .emails[0].email == "sam@example.com"' >/dev/null
  signed_in "$base/timeline" | jq -e 'any(.[]; .title == "Book club" and .actionItems[0].title == "Share the reading list")' >/dev/null
  signed_in "$origin/api/action-items" | jq -e --arg id "$id" 'any(.[]; .contactId == $id and .dueAt == "2027-01-15")' >/dev/null
}
check_data
signed_in "$origin/api/export/vcard" -o "$fixture/export.vcf"
grep -q 'FN:Sam Gardner' "$fixture/export.vcf"
snapshot=$(signed_in "${json[@]}" -d '{}' "$origin/api/backups" |
  jq -er 'select(.verification.ok and .verification.rows.contacts == 1 and .verification.rows.action_items == 1) | .filename')
echo 'Verified contact, note, follow-up, vCard and database snapshot'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check_data
signed_in "$origin/api/backups" | jq -e --arg file "$snapshot" 'any(.backups[]; .filename == $file and .verification.ok)' >/dev/null
login=$(jq -c '{identifier:.username,password}' <<<"$account")
browser "${json[@]}" -d "$login" "$origin/api/auth/login" | jq -e '.user.username == "alix"' >/dev/null
echo "Contrack passed on $arch, including persistent data, session and repeat login"
