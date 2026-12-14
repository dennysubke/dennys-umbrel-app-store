#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Antimatter test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-antimatter
web=${app}_web_1
host() { docker exec antimatter-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec antimatter-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])(9004|18446)([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-antimatter/*' | grep -v 'sha256:'; then
    echo 'Another package references an Antimatter port' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Antimatter'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec antimatter-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" >"$fixture/app.json"
jq -e '.requiresHttps and .port == 9004 and .credentials.username == "owner"' "$fixture/app.json" >/dev/null
initial=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/app.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
origin="https://$domain:9004"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
    certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n antimatter-test -i "$fixture/ca.crt"
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"

ready() {
    for attempt in {1..100}; do
        if host docker inspect "${app}_proxy_1" 2>/dev/null | jq -e '.[0].State.Health.Status=="healthy"' >/dev/null &&
           curl --noproxy '*' -fsS --cacert "$fixture/ca.crt" --max-time 10 "$origin/api/v4/system/ping" |
             jq -e '.status == "OK"' >/dev/null; then return; fi
        sleep 2
    done
    return 1
}

for phase in install restart; do
    echo "Checking $phase on $(uname -m)"
    ready
    host docker inspect "$web" | jq -e '.[0] |
        .Config.User=="2000:2000" and
        (.HostConfig.Privileged | not) and .HostConfig.CapDrop==["ALL"] and
        (.HostConfig.PortBindings | keys)==["18446/tcp","18446/udp"] and
        (.Config.Env | all(test("^(INITIAL_PASSWORD|POSTGRES_PASSWORD)=") | not)) and
        (.NetworkSettings.Networks | keys)==["denny-antimatter_chat","denny-antimatter_database"]' >/dev/null
    # Docker can report CHOWN as CAP_CHOWN. Keep an exact capability allowlist.
    host docker inspect "${app}_storage_1" | jq '.[0] | {
        exit: .State.ExitCode,
        net: .HostConfig.NetworkMode,
        readonly: .HostConfig.ReadonlyRootfs,
        drop: .HostConfig.CapDrop,
        add: .HostConfig.CapAdd
    }' >"$fixture/storage.json"
    cat "$fixture/storage.json"
    jq -e 'def caps: map(ascii_upcase | sub("^CAP_"; "")) | sort;
        .net=="none" and .readonly and .exit==0 and
        (.drop | caps)==["ALL"] and (.add | caps)==["CHOWN"]' "$fixture/storage.json" >/dev/null
    host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
    host docker inspect "${app}_db_1" | jq -e '.[0] |
        (.HostConfig.PortBindings | length)==0 and
        (.NetworkSettings.Networks | keys)==["denny-antimatter_database"]' >/dev/null
    host docker exec "${app}_db_1" psql -U postgres -Atc "SELECT rolsuper FROM pg_roles WHERE rolname='antimatter'" | grep -qx f
    host docker exec "$web" /antimatter/bin/antimatter version | grep -Fx 'Build Number: main-77'
    host docker exec "$web" /antimatter/bin/amctl system status --local
    printf '%s' "$initial" | python3 .github/tests/antimatter/check.py "$origin" "$phase" "$fixture"
    if [[ $phase == install ]]; then
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    fi
done
echo "Verified Antimatter on $(uname -m)"
