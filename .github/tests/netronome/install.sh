#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Netronome check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-netronome
container=${app}_web_1
fixture="$RUNNER_TEMP/netronome"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec netronome-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Netronome'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-netronome-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 7576 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null
password=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/details.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n netronome-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e --arg limit "$1" '.[0] |
        .State.Health.Status == "healthy" and
        (.Config.Env | index("NETRONOME__SPEEDTEST_TIMEOUT=" + $limit) != null)' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
ready 60
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-netronome_netronome"]) and
  (.Config.Env | all(startswith("INITIAL_PASSWORD=") | not))' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web netronome version
web librespeed-cli --version
echo "Checking ICMP on loopback and private app storage"
web mtr -4 -j -c 2 --no-dns 127.0.0.1 | jq -e '.report.hubs | length > 0' >/dev/null
web sh -ec 'stat -c "%a %n" /data /data/config.toml /data/db/netronome.db; test "$(stat -c %a /data)" = 700 && test -s /data/config.toml && test -s /data/db/netronome.db'
config=$(web sha256sum /data/config.toml)
# Both ends of the throughput test stay in this temporary container.
host docker exec -d "$container" iperf3 -s -B 127.0.0.1
printf '%s' "$password" | python3 .github/tests/netronome/browser.py "$domain" install

updated=changed-in-netronome-7576
printf '%s\n' "$updated" | docker exec -i netronome-host docker exec -i "$container" netronome change-password admin --config /data/config.toml
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready 60
[[ $(web sha256sum /data/config.toml) == "$config" ]]
printf '%s' "$updated" | python3 .github/tests/netronome/browser.py "$domain" restart
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"NETRONOME__SPEEDTEST_TIMEOUT","value":"90"}]' >/dev/null
ready 90
[[ $(web sqlite3 -readonly /data/db/netronome.db 'SELECT count(*) FROM users') == 1 ]]
echo "Netronome verified on $(uname -m)"
