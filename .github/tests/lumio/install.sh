#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Lumio check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-lumio
container=${app}_api_1
fixture="$RUNNER_TEMP/lumio"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec lumio-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Lumio'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-lumio-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 7429 and .credentials.username == "admin@lumio.local"' "$fixture/details.json" >/dev/null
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
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n lumio-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..120}; do
    if curl --noproxy '*' -fsS --cacert "$NODE_EXTRA_CA_CERTS" "https://$domain:7429/health" 2>/dev/null |
        jq -e '.version == "0.101.1" and .mode == "single"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
ready
for part in web frontend api worker postgres redis rustfs; do
  host docker inspect "${app}_${part}_1" | jq -e '.[0] | .State.Running and
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
    (.Config.Env | all(startswith("INITIAL_PASSWORD=") | not))' >/dev/null
  [[ $(host docker exec "${app}_${part}_1" uname -m) == "$(uname -m)" ]]
done
host docker exec "$container" node -v
host docker exec "${app}_worker_1" ffmpeg -version | sed -n 1p
printf '%s' "$password" | python3 .github/tests/lumio/browser.py "$domain" install
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
printf '%s' "$password" | python3 .github/tests/lumio/browser.py "$domain" restart
[[ $(host docker exec "${app}_postgres_1" psql -U lumio -d lumio -tAc "SELECT count(*) FROM users") == 1 ]]
echo "Lumio verified on $(uname -m)"
