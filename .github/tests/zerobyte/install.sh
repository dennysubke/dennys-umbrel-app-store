#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Zerobyte check failed at lines %s and %s\n" "$LINENO" "${BASH_LINENO[*]}" >&2' ERR
umask 077
app=denny-zerobyte
container=${app}_web_1
fixture="$RUNNER_TEMP/zerobyte"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec zerobyte-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec zerobyte-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])4097([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-zerobyte/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Zerobyte'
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
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 4097' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n zerobyte-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..90}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then
      return 0
    fi
    sleep 2
  done
  return 1
}
web() { host docker exec "$container" "$@"; }

ready
home=/home/umbrel/umbrel/home
app_password=$(openssl rand -hex 18)
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.CapAdd | length == 0) and
  (.HostConfig.Devices | length == 0) and (.HostConfig.PortBindings | length == 0) and
  .HostConfig.CapDrop == ["ALL"] and (.NetworkSettings.Networks | keys == ["denny-zerobyte_zerobyte"]) and
  any(.Mounts[]; .Destination == "/source" and (.RW | not)) and
  any(.Mounts[]; .Destination == "/backups" and .RW) and
  any(.Mounts[]; .Destination == "/restore" and .RW) and
  any(.Mounts[]; .Destination == "/var/lib/zerobyte" and .RW) and
  all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
echo "Checking CPU architecture, time zone and HTTPS origin"
[[ $(web uname -m) == "$(uname -m)" ]]
web sh -ec 'test "${#APP_SECRET}" = 64'
[[ $(web printenv TZ) == Etc/UTC ]]
[[ $(web printenv BASE_URL) == "https://$domain:4097" ]]
web test -d /source
if web touch /source/forbidden 2>/dev/null; then echo 'Source is writable' >&2; exit 1; fi

# Exercise app settings with a real folder selection, then wait for the replacement container.
echo "Switching backup source and scheduler time zone"
umbrel files.createDirectory.mutate --path /Home/Fieldwork >/dev/null
host sh -ec 'printf "Before backup\n" > "$1"; chown 1000:1000 "$1"' sh "$home/Fieldwork/example.txt"
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"source","sourcePath":"/Home/Fieldwork"}]' \
  --environment '[{"name":"TZ","value":"Europe/Berlin"}]' >/dev/null
for attempt in {1..90}; do
  if web test -f /source/example.txt 2>/dev/null; then break; fi
  sleep 2
done
ready
[[ $(web printenv TZ) == Europe/Berlin ]]
web grep -qx 'Before backup' /source/example.txt
host docker inspect "$container" | jq -e '.[0].Mounts | any(.[]; .Destination == "/source" and (.RW | not))' >/dev/null
if web touch /source/forbidden 2>/dev/null; then echo 'Selected source is writable' >&2; exit 1; fi

for phase in install restart; do
  ready
  echo "Testing the HTTPS route after $phase"
  printf '%s\n%s\n' "$password" "$app_password" | python3 -u .github/tests/zerobyte/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    web sh -ec 'test -s /backups/*/config && test -s /backups/*/snapshots/*'
    umbrel apps.stop.mutate --appId "$app"
    host sh -ec 'printf "After backup\n" > "$1"' sh "$home/Fieldwork/example.txt"
    umbrel apps.start.mutate --appId "$app"
  fi
done
for attempt in {1..60}; do
  if web grep -qx 'Before backup' /restore/example.txt 2>/dev/null; then break; fi
  sleep 1
done
web grep -qx 'After backup' /source/example.txt
host grep -qx 'Before backup' "$home/Zerobyte/Restore/example.txt"
echo "Verified Zerobyte backup, restart and restore on $(uname -m)"
