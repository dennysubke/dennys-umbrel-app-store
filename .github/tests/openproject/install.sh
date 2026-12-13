#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenProject check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-openproject
container=${app}_web_1
fixture="$RUNNER_TEMP/openproject"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec openproject-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenProject'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-openproject-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8965' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n openproject-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

password=$(jq -er '.credentials | select(.username == "admin") | .password | select(length >= 32)' "$fixture/details.json")
ready() {
  for attempt in {1..120}; do
    if host docker inspect "$container" 2>/dev/null | jq -e --arg origin "OPENPROJECT_HOST__NAME=$domain:8965" '.[0] |
        .State.Health.Status == "healthy" and
        (.Config.Env | index($origin) != null)' >/dev/null &&
        web curl -fsS --max-time 8 http://localhost:8080/health_checks/worker >/dev/null 2>&1; then return; fi
    sleep 3
  done
  return 1
}

ready
for part in web worker seeder db cache proxy hocuspocus; do
  host docker inspect "${app}_${part}_1" | jq -e '.[0] |
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
    (.Mounts | all(.Source | endswith("docker.sock") | not))' >/dev/null
done
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and
  (.Config.Env | all(startswith("OPENPROJECT_SEED__ADMIN__USER__PASSWORD=") | not))' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web sh -ec 'test -w /var/openproject/assets && echo retained > /var/openproject/assets/ci-test'
web sh -ec 'psql "${DATABASE_URL%%\?*}" -Atc "SHOW is_superuser" | grep -qx off'
web sh -ec 'psql "${DATABASE_URL%%\?*}" -Atc "SELECT extname FROM pg_extension" | grep -qx vector'
printf '%s' "$password" | python3 .github/tests/openproject/browser.py "$domain" install

umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
web grep -qx retained /var/openproject/assets/ci-test
printf '%s' "$password" | python3 .github/tests/openproject/browser.py "$domain" restart
echo "Verified OpenProject on $(uname -m)"
