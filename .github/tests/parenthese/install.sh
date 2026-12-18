#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Parenthèse check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-parenthese
container=${app}_web_1
fixture="$RUNNER_TEMP/parenthese"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec parenthese-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec parenthese-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])4922([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-parenthese/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Parenthèse'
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
jq -e '.requiresHttps and .port == 4922' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:4922"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
api() { host docker exec "${app}_api_1" "$@"; }
request() { curl --noproxy '*' -sS --max-time 15 "$@"; }
ready() {
  for attempt in {1..120}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return 0
    fi
    sleep 2
  done
  host docker logs --tail 35 "$container" 2>&1 | grep -E "Cannot find module|Error: |Database connection attempt|Initializing|permission denied" | sed -E "s#[[:alnum:]]{28,}#[redacted]#g" >&2 || true
  echo 'Parenthèse did not pass its health check' >&2
  return 1
}
ready
api test -w /app/storage/media
for service in web api db; do
  name="${app}_${service}_1"
  image=$(host docker inspect -f '{{.Image}}' "$name")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  host docker inspect "$name" | jq -e '.[0] |
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
    any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$"))' >/dev/null
done
host docker inspect "${app}_api_1" | jq -e '.[0] |
  .Config.User == "1000:1000" and
  (.NetworkSettings.Networks | keys == ["denny-parenthese_backend", "denny-parenthese_database"]) and
  ([.Mounts[] | select(.RW and .Type=="bind") | .Destination] == ["/app/storage/media"]) and
  any(.HostConfig.CapDrop[]; ascii_upcase == "ALL" or ascii_upcase == "CAP_ALL")' >/dev/null
host docker inspect "${app}_db_1" | jq -e '.[0].NetworkSettings.Networks | keys == ["denny-parenthese_database"]' >/dev/null
test "$(host docker exec "${app}_db_1" psql -U postgres -d parenthese -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='parenthese'")" = f
for path in / /auth/options /api/health /trees /arbre/family-archive; do
  test "$(request -w '%{http_code}' -o /dev/null "$origin$path")" = 302
done
request -f -c "$fixture/cookies" -H "Origin: https://$domain" -H 'Content-Type: application/json' \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
status() { request -o /dev/null -w '%{http_code}' "$@"; }
app_request() { request -f -b "$fixture/cookies" "$@"; }
as_user() { app_request -H "Authorization: Bearer $token" "$@"; }
json=(-H 'Content-Type: application/json')
app_request "$origin/" -o "$fixture/index"
grep -q '<title>Parenthèse</title>' "$fixture/index"
asset=$(grep -Eo '/assets/index-[a-zA-Z0-9_-]+\.js' "$fixture/index" | head -1)
app_request "$origin$asset" -o "$fixture/client.js"
test "$(wc -c < "$fixture/client.js")" -gt 100000
app_request "$origin/api/health" | jq -e '.ok == true' >/dev/null
app_request "$origin/auth/options" | jq -e '.registration and .passwordLogin and (.provisional == false)' >/dev/null
account=$(jq -nc --arg pw "Test-$(openssl rand -hex 18)" '{firstName:"Alex", email:"alex@example.com", password:$pw}')
token=$(app_request "${json[@]}" -d "$account" "$origin/auth/register" | jq -er '.token | select(length > 0)')
app_request "$origin/auth/options" | jq -e '(.registration == false) and (.provisional == false)' >/dev/null
test "$(status -b "$fixture/cookies" "${json[@]}" -d "${account/alex@/second@}" "$origin/auth/register")" = 403
test "$(status -b "$fixture/cookies" "${json[@]}" -d '{}' "$origin/auth/provisional")" = 403
echo 'Verified first account and closed public registration'
payload=$(jq -nc --arg v "$(openssl rand -hex 12)" --arg c "$(openssl rand -hex 12)" \
  '{name:"Family archive",slug:"family-archive",visitorPassword:$v,contributorPassword:$c}')
tree_id=$(as_user "${json[@]}" -d "$payload" "$origin/trees" | jq -er '.tree.id')
base="$origin/trees/$tree_id"
person=$(as_user "${json[@]}" -d '{"firstName":"Nora","lastName":"Gardner","birthDate":"1920-04-04","sex":"female"}' "$base/persons" | jq -er '.person.id')
printf '%%PDF-1.4\n%% family document\n%%%%EOF\n' > "$fixture/record.pdf"
doc=$(jq -nc --arg file "$(base64 -w0 "$fixture/record.pdf")" --argjson bytes "$(wc -c < "$fixture/record.pdf")" \
  '{type:"document",fileName:"record.pdf",mimeType:"application/pdf",sizeBytes:$bytes,dataBase64:$file,caption:"Family record"}')
media_id=$(as_user "${json[@]}" -d "$doc" "$base/persons/$person/media" | jq -er '.media.id')
as_user "$base/export/gedcom" -o "$fixture/tree.ged"
grep -q 'Gardner' "$fixture/tree.ged"
echo 'Verified tree, profile, document upload and GEDCOM export'
verify_restart() {
  as_user "$base/graph" | jq -e --arg p "$person" 'any(.graph.persons[]; .id == $p)' >/dev/null
  as_user "$base/media/$media_id" -o "$fixture/restored.pdf"
  cmp "$fixture/record.pdf" "$fixture/restored.pdf"
  token=$(app_request "${json[@]}" -d "$account" "$origin/auth/login" | jq -er '.token | select(length > 0)')
  as_user "$base" | jq -e '.tree.name == "Family archive"' >/dev/null
  echo 'Verified persistent session, family tree, file contents and repeat login'
}
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"JWT_TREE_ACCESS_EXPIRES_IN","value":"7d"}]' >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
test "$(api printenv JWT_TREE_ACCESS_EXPIRES_IN)" = 7d
verify_restart
echo "Parenthèse passed on $arch"
