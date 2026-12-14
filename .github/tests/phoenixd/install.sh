#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Phoenix test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-phoenixd
web=${app}_web_1
host() { docker exec phoenixd-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec phoenixd-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])9741([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-phoenixd/*' | grep -v 'sha256:'; then
    echo 'Another package references port 9741' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Phoenix'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec phoenixd-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" >"$fixture/app.json"
jq -e '.requiresHttps and .port == 9741' "$fixture/app.json" >/dev/null
initial=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/app.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
    certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n phoenixd-test -i "$fixture/ca.crt"
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"

printf '%s' "$password" >"$fixture/owner"
printf '%s' "$initial" >"$fixture/initial"
openssl rand -hex 21 | tr -d '\n' >"$fixture/changed"
for phase in install restart; do
    echo "Checking $phase on $(uname -m)"
    for _ in {1..70}; do
        if host docker inspect "$web" 2>/dev/null | jq -e '.[0].State.Health.Status=="healthy"' >/dev/null; then break; fi
        sleep 2
    done
    host docker inspect "$web" | jq -e '.[0].State.Health.Status=="healthy"' >/dev/null
    for component in frontend backend web phoenixd db; do
        host docker inspect "${app}_${component}_1" | jq -e '.[0] |
           (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length)==0 and
           all(.Mounts[]; .Destination!="/var/run/docker.sock") and
           (.NetworkSettings.Networks | keys | all(startswith("denny-phoenixd_")))' >/dev/null
    done
    host docker inspect "${app}_backend_1" | jq -e '.[0] |
       (.NetworkSettings.Networks | keys)==["denny-phoenixd_dashboard","denny-phoenixd_database","denny-phoenixd_rpc"] and
       any(.Mounts[]; .Destination=="/keys" and (.RW|not)) and .Config.User=="1000:1000"' >/dev/null
    host docker exec "${app}_phoenixd_1" sh -ec '
       test "$(stat -c %a /keys/seed.dat)" = 600
       test "$(stat -c %a /keys/api)" = 600
       test "$(wc -w < /keys/seed.dat)" -eq 12
       test "$(wc -c < /keys/api)" -eq 64
       test -s /phoenix/.phoenix/phoenix.conf'
    host docker exec "${app}_db_1" psql -U postgres -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='dashboard'" | grep -qx f
    python3 .github/tests/phoenixd/browser.py "$domain" "$phase" "$fixture"
    if [[ $phase == install ]]; then
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    fi
done
echo "Verified Phoenix Server and Dashboard on $(uname -m)"
