#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "ZITADEL check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-zitadel
container=${app}_api_1
fixture="$RUNNER_TEMP/zitadel"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec zitadel-host "$@"; }
umbrel() { host umbreld client "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install ZITADEL'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-zitadel-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8966' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n zitadel-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

password=$(jq -er '.credentials | select(.username == "admin@zitadel.invalid") | .password | select(length == 64)' "$fixture/details.json")
origin="https://$domain:8966"
ready() {
  for attempt in {1..100}; do
    if curl --silent --fail --max-time 8 --cacert "$NODE_EXTRA_CA_CERTS" "$origin/.well-known/openid-configuration" |
       jq -e --arg origin "$origin" '.issuer == $origin and .token_endpoint == ($origin + "/oauth/v2/token")' >/dev/null &&
       curl --silent --fail --max-time 8 --cacert "$NODE_EXTRA_CA_CERTS" "$origin/ui/v2/login/healthy" >/dev/null; then return; fi
    sleep 3
  done
  return 1
}

ready
for part in db init setup api login proxy; do
  host docker inspect "${app}_${part}_1" | jq -e '.[0] |
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
    (.Mounts | all(.Source | endswith("docker.sock") | not))' >/dev/null
done
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and
  (.Config.Env | all(startswith("ZITADEL_FIRSTINSTANCE_ORG_HUMAN_PASSWORD=") | not))' >/dev/null
host docker exec "${app}_db_1" psql -U zitadel -d zitadel -Atc 'SHOW is_superuser' | grep -qx off
[[ $(host docker exec "${app}_login_1" uname -m) == "$(uname -m)" ]]
printf '%s' "$password" | python3 .github/tests/zitadel/browser.py "$domain" install

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
python3 .github/tests/zitadel/browser.py "$domain" restart
echo "Verified ZITADEL on $(uname -m)"
