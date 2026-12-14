#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Layerling test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-layerling
web=${app}_web_1
host() { docker exec layerling-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec layerling-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])8997([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-layerling/*' | grep -v 'sha256:'; then
    echo 'Another package references port 8997' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Layerling'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec layerling-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8997' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
origin="https://$domain:8997"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
    certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n layerling-test -i "$fixture/ca.crt"
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"

request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 30 -fsS "$@"; }
api() { request -b "$fixture/cookies" -H "Origin: $origin" "$origin/api/$1" "${@:2}"; }
request -c "$fixture/cookies" -H "Origin: https://$domain" --json "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null

ready() {
    local theme=$1
    for _ in {1..75}; do
        if host docker inspect "$web" 2>/dev/null | jq -e '.[0].State.Health.Status=="healthy"' >/dev/null &&
           api server-defaults -X POST 2>/dev/null | jq -e --arg theme "$theme" '.theme==$theme' >/dev/null; then
            return
        fi
        sleep 2
    done
    return 1
}

for phase in install restart; do
    echo "Testing the $phase on $(uname -m)"
    ready system
    host docker inspect "$web" | jq -e '.[0] |
        .Config.User=="1000:1000" and .HostConfig.ReadonlyRootfs and
        (.HostConfig.Privileged | not) and .HostConfig.CapDrop==["ALL"] and
        (.HostConfig.PortBindings | length)==0 and
        (.NetworkSettings.Networks | keys == ["denny-layerling_editor"]) and
        ([.Mounts[] | select(.RW) | .Destination] | sort)==["/app/.codex/project-thumbnails","/projects"]' >/dev/null
    host docker network inspect "${app}_editor" | jq -e '.[0].Internal' >/dev/null
    test "$(host docker exec "$web" uname -m)" = "$(uname -m)"
    api shared-projects | jq -e '.enabled and (.error | not)' >/dev/null
    printf '%s' "$password" | python3 .github/tests/layerling/browser.py "$origin" "$phase"
    if [[ $phase == install ]]; then
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    fi
done

echo 'Checking an optional design folder in Umbrel Files'
umbrel files.createDirectory.mutate --path /Home/Layerling >/dev/null
umbrel apps.setSettings.mutate --appId "$app" \
    --folderAccess '[{"id":"projects","sourcePath":"/Home/Layerling"}]' \
    --environment '[{"name":"LAYERLING_DEFAULT_THEME","value":"graphite"}]' >/dev/null
ready graphite
api shared-projects | jq -e '.enabled and .total==0' >/dev/null
api 'shared-projects?folder=Workshop' -X POST >/dev/null
umbrel files.list.query --path /Home/Layerling | jq -e 'any(.. | objects; .name? == "Workshop")' >/dev/null
host sh -ec 'test -s /home/umbrel/umbrel/app-data/denny-layerling/data/projects/*.lyl'
echo "Layerling verified on $(uname -m)"
