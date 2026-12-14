#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "NZBGet check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-nzbget
container=${app}_web_1
fixture="$RUNNER_TEMP/nzbget"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec nzbget-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec nzbget-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])18272([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-nzbget/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install NZBGet'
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
jq -e '.requiresHttps and .port == 18272 and .credentials.username == "nzbget"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
download=/home/umbrel/umbrel/home/Downloads/NZBGet

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].RestartCount > 3' >/dev/null; then
      echo "Web service stopped repeatedly" >&2
      return 1
    fi
    sleep 2
  done
  return 1
}

check() {
  jq -er '.credentials.password | select(length >= 12)' "$fixture/details.json" |
    python3 .github/tests/nzbget/check.py "https://$domain:18272" "$1" "$fixture"
}
restart() {
  umbrel apps.stop.mutate --appId "$app"
  umbrel apps.start.mutate --appId "$app"
  ready
}

ready
host docker inspect "$container" | jq -e --arg dir "$download" '.[0] |
  .Config.User=="1000:1000" and .HostConfig.ReadonlyRootfs and
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-nzbget_frontend"]) and
  any(.Mounts[]; .Destination=="/config" and .RW) and
  any(.Mounts[]; .Destination=="/downloads/NZBGet" and .Source==$dir and .RW)' >/dev/null
test "$(web uname -m)" = "$(uname -m)"
test "$(web stat -c %a /config/nzbget.conf)" = 600
web test -x /usr/bin/unrar
web test -x /usr/bin/7z
web sh -ec 'for dir in /config/tmp /config/queue /downloads/NZBGet/nzb /downloads/NZBGet/intermediate /downloads/NZBGet/completed; do test -w "$dir"; done'
check install
restart

# Serve a known article over container loopback using NZBGet's bundled NServ.
web mkdir -p /tmp/news/Harbour
web sh -c 'echo "NZBGet on Umbrel" > /tmp/news/Harbour/check.txt'
web /app/nzbget/nzbget --nserv -d /tmp/news -z 128000 -q
web cat /tmp/news/Harbour.nzb > "$fixture/Harbour.nzb"
host docker exec -d "$container" /app/nzbget/nzbget --nserv -b 127.0.0.1 -d /tmp/news
check transfer
test "$(host cat "$download/completed/Harbour/check.txt")" = 'NZBGet on Umbrel'
host test ! -f "$download/nzbget.conf"
restart
check restart
test "$(host cat "$download/completed/Harbour/check.txt")" = 'NZBGet on Umbrel'
# Choose a different folder in Umbrel and verify both the new location and the original.
umbrel files.createDirectory.mutate --path /Home/Transfers >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
  --folderAccess '[{"id":"umbrel-downloads:NZBGet","sourcePath":"/Home/Transfers"}]' >/dev/null
for attempt in {1..75}; do
  if host test -d /home/umbrel/umbrel/home/Transfers/completed; then break; fi
  sleep 2
done
ready
host test -d /home/umbrel/umbrel/home/Transfers/nzb
web sh -ec 'echo new > /downloads/NZBGet/completed/new.txt'
test "$(host cat /home/umbrel/umbrel/home/Transfers/completed/new.txt)" = new
test "$(host cat "$download/completed/Harbour/check.txt")" = 'NZBGet on Umbrel'
echo "Verified NZBGet on $(uname -m)"
