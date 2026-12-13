#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Suroi check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-suroi
fixture="$RUNNER_TEMP/suroi"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec suroi-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Suroi'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-suroi-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8975' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n suroi-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

origin="https://$domain:8975"
request() {
  curl --noproxy '*' -sS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 10 "$@"
}
check_install() {
  local attempt part spec container mode
  for attempt in {1..75}; do
    if request -f "$origin/solo/api/serverInfo" >/dev/null 2>&1; then break; fi
    sleep 2
  done
  request -f "$origin/" -o "$fixture/home"
  grep -q 'btn-play-solo' "$fixture/home"
  for spec in solo:1 duo:2 squad:4; do
    mode=${spec%:*}
    request -f "$origin/$mode/api/serverInfo" | jq -e --argjson size "${spec#*:}" \
      '.teamMode == $size and .mode == "normal" and .protocolVersion == 77 and .playerCount == 0' >/dev/null
  done
  [[ $(request -o /dev/null -w '%{http_code}' "$origin/squad/game/3/play") == 404 ]]
  [[ $(request -o /dev/null -w '%{http_code}' "$origin/duo/api/private") == 404 ]]
  for part in solo duo squad web; do
    container="${app}_${part}_1"
    host docker inspect "$container" | jq -e '.[0] | .State.Running and
      .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
      ((.HostConfig.PortBindings // {}) | length == 0) and .Config.User == "1000:1000"' >/dev/null
    [[ $(host docker exec "$container" uname -m) == "$(uname -m)" ]]
  done
  host docker network inspect "${app}_arena" "${app}_entrance" | jq -e 'all(.[].Internal; .)' >/dev/null
}
check_install
python3 .github/tests/suroi/browser.py "$origin"
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_install
echo "Verified Suroi on $(uname -m)"
