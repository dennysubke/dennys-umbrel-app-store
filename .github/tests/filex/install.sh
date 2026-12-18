#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "filex check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-filex
container=${app}_web_1
fixture="$RUNNER_TEMP/filex"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec filex-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec filex-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18493([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-filex/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install filex'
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
jq -e '.requiresHttps and .port == 18493 and .path == "/drive/" and
  .credentials.username == "admin@local" and (.credentials.password | length == 64)' "$fixture/details.json" >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:18493"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
request() {
  curl -sS --max-time 25 --noproxy '*' --cacert "$fixture/ca.crt" \
    --resolve "$domain:18493:127.0.0.1" "$@"
}
api() { request -f -b "$fixture/session" -H "Origin: $origin" "$@"; }
ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       request -f "$origin/healthz" 2>/dev/null | jq -e '.status == "ok"' >/dev/null; then return; fi
    sleep 2
  done
  echo 'filex did not become ready through the HTTPS proxy' >&2
  return 1
}
login() {
  jq -c '.credentials | {email:.username,password}' "$fixture/details.json" |
    request -f -H "Origin: $origin" -c "$fixture/session" --json @- "$origin/api/auth/login" |
    jq -e '.user.email == "admin@local" and .user.role == "admin"' >/dev/null
  api "$origin/api/auth/me" | jq -e '.user.role == "admin"' >/dev/null
}
ready
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
test "$(web printenv FILEX_PUBLIC_URL)" = "$origin"
test "$(web id -u)" = 1000
host docker inspect "$container" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-filex_filex"]) and
  ([.Mounts[] | select(.RW) | .Destination] | sort == ["/data","/srv/files"]) and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$"))' >/dev/null
request -f "$origin/drive/" >"$fixture/drive.html"
grep -q '/admin/assets/' "$fixture/drive.html"
test "$(request -o /dev/null -w '%{http_code}' "$origin/api/files/manager?action=index")" = 401
login
# The container is stamped with the v-prefixed tag, the release archive without it.
release=$(api "$origin/api/files/capabilities" | jq -er .release)
echo "Upstream filex reports $release"
test "${release#v}" = "$(jq -er .version "$fixture/details.json")"
printf 'Uploaded through filex on %s\n' "$arch" >"$fixture/sample.txt"
api -F 'path=Files://' -F "file=@$fixture/sample.txt" "$origin/api/files/manager?action=upload" |
  jq -e 'any(.files[]; .path == "Files://sample.txt")' >/dev/null
web cat /srv/files/sample.txt | cmp - "$fixture/sample.txt"
api --json '{"path":"Files://sample.txt","password":true,"max_downloads":5}' \
  "$origin/api/files/share" >"$fixture/share.json"
url=$(jq -er '.url' "$fixture/share.json")
[[ $url == "$origin"/s/* ]]
id=$(jq -er '.id' "$fixture/share.json")
pin=$(jq -er '.share.password_pin | select(length > 3)' "$fixture/share.json")
request -f "$url" >"$fixture/gate.html"
grep -q 'name="pin"' "$fixture/gate.html"
request -f -H "X-Filex-Pin: $pin" "$url" | cmp - "$fixture/sample.txt"
echo 'Verified credentials, private storage, upload and guest download with a PIN'

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
login
api "$origin/api/files/manager?action=download&path=Files://sample.txt" | cmp - "$fixture/sample.txt"
api "$origin/api/shares/$id/pin" | jq -e --arg pin "$pin" '.pin == $pin' >/dev/null
api -X DELETE "$origin/api/files/share/$id" | jq -e '.ok' >/dev/null
test "$(request -o /dev/null -w '%{http_code}' -H "X-Filex-Pin: $pin" "$url")" = 404
echo 'Verified restart, persistent credentials and data, PIN recovery and revocation'

umbrel files.createDirectory.mutate --path /Home/filex-test >/dev/null
umbrel files.createDirectory.mutate --path /Home/filex-test/from-umbrel >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"files","sourcePath":"/Home/filex-test"}]' \
  --environment '[{"name":"FILEX_PUBLIC_URL","value":"https://files.example.org"}]' >/dev/null
for attempt in {1..90}; do
  if web test -d /srv/umbrel/from-umbrel 2>/dev/null; then break; fi
  sleep 2
done
web test -d /srv/umbrel/from-umbrel
ready
test "$(web printenv FILEX_PUBLIC_URL)" = https://files.example.org
login
api --json '{"name":"Umbrel","driver":"local","mount_path":"/","config":{"root":"/srv/umbrel"}}' \
  "$origin/api/admin/storages" | jq -e '.name=="Umbrel" and .rbac_enabled' >/dev/null
api "$origin/api/files/manager?action=index&path=Umbrel://" | jq -e 'any(.files[]; .basename=="from-umbrel")' >/dev/null
api -F 'path=Umbrel://' -F "file=@$fixture/sample.txt" "$origin/api/files/manager?action=upload" >/dev/null
umbrel files.list.query --path /Home/filex-test | jq -e 'any(.. | objects; .name? == "sample.txt")' >/dev/null
api "$origin/api/files/manager?action=download&path=Files://sample.txt" | cmp - "$fixture/sample.txt"
echo "Verified optional Umbrel folder alongside private files and custom HTTPS address on $arch"
