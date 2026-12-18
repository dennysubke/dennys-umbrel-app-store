#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "It’s a Plan check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-itsaplan
container=${app}_gateway_1
fixture="$RUNNER_TEMP/itsaplan"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec itsaplan-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec itsaplan-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])3476([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-itsaplan/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install It’s a Plan'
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
jq -e '.requiresHttps and .port == 3476' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export CURL_CA_BUNDLE="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$CURL_CA_BUNDLE"
origin="https://$domain:3476"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
request() { curl --noproxy '*' -sS --max-time 30 "$@"; }
status() { request -o /dev/null -w '%{http_code}' "$@"; }
ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       [[ $(status "$origin/login" 2>/dev/null || true) == 302 ]]; then
      return 0
    fi
    sleep 2
  done
  echo 'Planner did not become ready behind the Umbrel login' >&2
  return 1
}
ready
for service in gateway web api worker bot postgres rustfs migrate bucket; do
  cid=${app}_${service}_1
  info=$(host docker inspect "$cid")
  image=$(jq -r '.[0].Image' <<<"$info")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  jq -e '.[0] | (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0)' <<<"$info" >/dev/null
  if [[ $service == bucket || $service == migrate ]]; then
    jq -e '.[0].State | .Status == "exited" and .ExitCode == 0' <<<"$info" >/dev/null
  else
    jq -e '.[0] | .State.Running and .RestartCount == 0' <<<"$info" >/dev/null
  fi
done
host docker exec "${app}_worker_1" sh -ec 'test "$TELEMETRY_DISABLED" = 1'
host docker exec "${app}_postgres_1" psql -U postgres -d itsaplan -Atc "select rolsuper from pg_roles where rolname='itsaplan'" | grep -qx f
for path in / /login /api/ /api/projects /api/api/auth/get-session /api/mcp /.well-known/oauth-authorization-server; do
  test "$(status "$origin$path")" = 302
done
echo "Verified native $arch services, isolated ports, database role and Umbrel access control"

cookies="$fixture/umbrel.cookies"
json=(-H 'Content-Type: application/json')
request -f -c "$cookies" -H "Origin: https://$domain" "${json[@]}" \
  --data "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
browser() { request -f -b "$cookies" -H "Origin: $origin" "$@"; }
landing=$(browser -w '%{redirect_url}' -o /dev/null "$origin/")
[[ $landing == "$origin/login" || $landing == "$origin/login?"* ]]
browser "$origin/register" -o "$fixture/register"
grep -Fq "$origin/api" "$fixture/register"
browser -D "$fixture/headers" "$origin/login" -o "$fixture/login"
grep -Fq "$origin/api" "$fixture/login"
if grep -iq '^strict-transport-security:' "$fixture/headers"; then
  echo 'Unexpected host-wide HSTS' >&2
  exit 1
fi
browser "$origin/api/" | jq -e '.status == "ok"' >/dev/null
browser "$origin/.well-known/oauth-protected-resource" | jq -e --arg api "$origin/api" '.resource | startswith($api)' >/dev/null
test "$(status -b "$cookies" "$origin/api/projects")" = 401
account=$(jq -nc --arg pw "$(openssl rand -hex 21)" \
  '{name:"Alex Morgan",email:"atlas@example.com",password:$pw}')
session="$fixture/session.cookies"
browser -c "$session" "${json[@]}" -d "$account" "$origin/api/api/auth/sign-up/email" | jq -e '.user.email == "atlas@example.com"' >/dev/null
grep -q '__Host-better-auth.session_token' "$session"
signed_in() { request -f -b "$session" -H "Origin: $origin" "$@"; }
api() { local path=$1; shift; signed_in "$origin/api$path" "$@"; }
api /api/auth/get-session | jq -e '.user.role == "god"' >/dev/null
team=$(api /teams | jq -er 'map(select(.role=="owner"))[0].id')
project=$(api "/teams/$team/projects" "${json[@]}" -d '{"key":"MAP","name":"Atlas Mobile"}' | jq -er .ref)
column=$(api "/projects/$project" | jq -er '.columns[] | select(.name=="In Progress") | .id')
new_issue=$(jq -cn --argjson col "$column" '{title:"Save maps for offline trips",columnId:$col,priority:"high"}')
issue=$(api "/projects/$project/issues" "${json[@]}" -d "$new_issue" | jq -er .id)
printf 'Trail guide — North loop' >"$fixture/guide.txt"
attachment=$(api "/issues/$issue/attachments" -F "file=@$fixture/guide.txt;type=text/plain" | jq -er '.url')
check_data() {
  api "/projects/$project/issues/board" | jq -e --argjson id "$issue" 'any(.issues[]; .id == $id and .title == "Save maps for offline trips")' >/dev/null
  api "$attachment" -o "$fixture/download.txt"
  cmp "$fixture/guide.txt" "$fixture/download.txt"
  signed_in "$origin/media$attachment" -o "$fixture/media.txt"
  cmp "$fixture/guide.txt" "$fixture/media.txt"
}
check_data
echo 'Verified HTTPS login, admin role, project, issue, attachment and streaming via Next.js'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check_data
login=$(jq -c '{email,password}' <<<"$account")
browser "${json[@]}" -d "$login" "$origin/api/api/auth/sign-in/email" | jq -e '.user.email == "atlas@example.com"' >/dev/null
echo "Verified persistence, session and second sign-in after restart on $arch"
printf '%s\n' "$origin" "$project" >"$fixture/targets"
