#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Ablago check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-ablago
container=${app}_web_1
fixture="$RUNNER_TEMP/ablago"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ablago-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec ablago-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18478([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-ablago/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Ablago'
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
jq -e '.requiresHttps and .port == 18478' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n ablago-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
ready() {
  local image
  for attempt in {1..120}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then break; fi
    sleep 2
  done
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and
    (.Config.Env | index("ABLAGO_EINGANG=/scanner/Ablago-Inbox") != null) and
    all(.Config.Env[]; test("^(PUID|PGID|DMS_EINGANG)=") | not) and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
    (.HostConfig.CapAdd // [] | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-ablago_ablago"]) and
    ([.Mounts[] | select(.RW and (.Destination | startswith("/data/"))) | .Destination] | sort ==
      ["/data/files", "/data/geheim", "/data/postgres", "/data/sicherung"]) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  image=$(host docker inspect -f '{{.Image}}' "$container")
  test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  web grep -qx '18' /data/postgres/daten/PG_VERSION
}

ready
web test ! -d /scanner
app_password=$(openssl rand -hex 18)
# Use the same log view available to the owner. Never print the one-time code.
code=$(umbrel apps.logs.query --appId "$app" | grep -oE '[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}' | tail -1)
test -n "$code"
test "$code" = "$(web cat /data/geheim/EINRICHTUNGSCODE)"
test_web() {
  printf '%s\n%s\n%s\n' "$password" "$app_password" "$code" |
    python3 -u .github/tests/ablago/browser.py "$domain" "$1" "$fixture"
}
test_web setup
web test ! -e /data/geheim/EINRICHTUNGSCODE
echo "Adding a scanner share to an existing installation"
umbrel files.createDirectory.mutate --path /Home/Scans >/dev/null
home=/home/umbrel/umbrel/home/Scans
host sh -ec 'echo untouched > "$1/outside.txt"' sh "$home"
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"scanner","sourcePath":"/Home/Scans"}]' >/dev/null
for attempt in {1..90}; do
  if web test -d /scanner/Ablago-Inbox/erledigt 2>/dev/null; then break; fi
  sleep 2
done
ready
web test -d /scanner/Ablago-Inbox/erledigt
# Write from the disposable host's mount namespace. Docker cp on the outer
# runner cannot see the data volume mounted by umbrelOS inside that host.
web grep -qx untouched /scanner/outside.txt
docker exec -i ablago-host sh -ec '
  cat > "$1/.scan.tmp"
  chown 1000:1000 "$1/.scan.tmp"
  mv "$1/.scan.tmp" "$1/Ablago-Inbox/scan.pdf"
' sh "$home" < "$fixture/scan.pdf"
test_web import
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
test_web restart
host grep -qx untouched "$home/outside.txt"
host test ! -e "$home/Ablago-Inbox/scan.pdf"
host cat "$home/Ablago-Inbox/erledigt/scan.pdf" | cmp - "$fixture/scan.pdf"
web test ! -e /data/geheim/EINRICHTUNGSCODE
echo "Verified Ablago, PostgreSQL, optional scanner and retained original on $arch"
