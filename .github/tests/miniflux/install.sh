#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Miniflux check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-miniflux
container=${app}_web_1
fixture="$RUNNER_TEMP/miniflux"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec miniflux-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Miniflux'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-miniflux-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8970 and .credentials.username == "admin"' "$fixture/details.json" >/dev/null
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
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n miniflux-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e --arg mode "$1" '.[0] |
         .State.Health.Status == "healthy" and
         (.Config.Env | index("MEDIA_PROXY_MODE=" + $mode) != null)' >/dev/null &&
       curl --noproxy '*' -fsS --max-time 5 --cacert "$NODE_EXTRA_CA_CERTS" "https://$domain:8970/healthcheck" | grep -qx OK; then
      return
    fi
    sleep 2
  done
  return 1
}
ready all
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "65534:65534" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-miniflux_database", "denny-miniflux_reader"]) and
  (.Config.Env | all(test("^(ADMIN_PASSWORD|CREATE_ADMIN|POSTGRES_PASSWORD)=") | not))' >/dev/null
host docker inspect "${app}_db_1" | jq -e '.[0] |
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-miniflux_database"])' >/dev/null
host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
host docker exec "${app}_db_1" sh -ec 'test ! -e /setup/pending
  psql -U postgres -d miniflux -Atc "SELECT rolsuper FROM pg_roles WHERE rolname = current_database()" | grep -qx f'
[[ $(web uname -m) == "$(uname -m)" ]]
[[ $(web miniflux -version) == "$(awk -F '"' '/^version:/ {print $2}' "$app/umbrel-app.yml")" ]]
printf '%s' "$password" | python3 .github/tests/miniflux/browser.py "$domain" install

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready all
printf '%s' "$password" | python3 .github/tests/miniflux/browser.py "$domain" restart
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"MEDIA_PROXY_MODE","value":"http-only"}]' >/dev/null
ready http-only
echo "Verified Miniflux on $(uname -m)"
