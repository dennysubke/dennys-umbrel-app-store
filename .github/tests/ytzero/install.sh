#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "YT Zero check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-ytzero
container=${app}_web_1
fixture="$RUNNER_TEMP/ytzero"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec ytzero-host "$@"; }
umbrel() { timeout --kill-after=5s 840 docker exec ytzero-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])18283([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-ytzero/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install YT Zero'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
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
jq -e '.requiresHttps and .port == 18283' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n ytzero-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

check() {
  printf '%s' "$password" | python3 -u .github/tests/ytzero/browser.py "$domain" "$1"
}

ready
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings // {} | length == 0) and .HostConfig.CapDrop == ["ALL"] and
  (.NetworkSettings.Networks | keys == ["denny-ytzero_frontend"]) and
  any(.Mounts[]; .Destination == "/data" and .RW) and
  any(.Mounts[]; .Destination == "/data/downloads" and .RW and (.Source | endswith("/Downloads/YTZero"))) and
  all(.Mounts[]; .Destination != "/library")' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web test -s /data/db/ytzero.db
web test -x /data/bin/yt-dlp
web deno --version
web sh -ec 'echo original > /data/downloads/first.txt'
check install

# No contact with a YouTube account is needed to exercise actual playback.
umbrel files.createDirectory.mutate --path /Home/Films >/dev/null
umbrel files.createDirectory.mutate --path /Home/Transfers >/dev/null
web ffmpeg -loglevel error -f lavfi -i testsrc2=size=480x270:rate=15 -t 5 \
  -c:v libvpx -speed 4 -pix_fmt yuv420p /data/downloads/Harbour_trip.webm
home=/home/umbrel/umbrel/home
web test -s /data/downloads/Harbour_trip.webm
host mv "$home/Downloads/YTZero/Harbour_trip.webm" "$home/Films/Harbour_trip.webm"

echo "Apply both folder choices through Umbrel"
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"library","sourcePath":"/Home/Films"},{"id":"umbrel-downloads:YTZero","sourcePath":"/Home/Transfers"}]' >/dev/null
for attempt in {1..90}; do
  if web test -r /library/Harbour_trip.webm 2>/dev/null; then break; fi
  sleep 2
done
ready
host docker inspect "$container" | jq -e '.[0].Mounts |
  any(.[]; .Destination == "/library" and (.RW | not)) and
  any(.[]; .Destination == "/data/downloads" and .RW and (.Source | endswith("/Transfers")))' >/dev/null
web sh -ec 'echo alternate > /data/downloads/second.txt'
check scan
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check restart
[[ $(host cat "$home/Downloads/YTZero/first.txt") == original ]]
[[ $(host cat "$home/Transfers/second.txt") == alternate ]]
echo "Verified YT Zero on $(uname -m)"
