#!/usr/bin/env bash
# Run only on a disposable GitHub runner with the umbrelOS fixture.
set -Eeuo pipefail
trap 'printf "TelltaleDNS test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-telltaledns
container=${app}_server_1
host() { docker exec telltaledns-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec telltaledns-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])(8996|5453)([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-telltaledns/*' | grep -v 'sha256:'; then
    echo 'Another package references the dashboard or fallback port' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test TelltaleDNS'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec telltaledns-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
umbrel user.register.mutate --name Owner --password "$(openssl rand -hex 18)" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
ip=$(ip -j -4 route get 192.0.2.1 | jq -er '.[0].prefsrc')
port=53
if [[ $(uname -m) == aarch64 ]]; then
    # Hold UDP only during installation. Persistence must keep the fallback on restart.
    port=5453
    sudo python3 - "$ip" "$fixture" <<'PY' &
import os, socket, sys, time
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind((sys.argv[1], 53))
open(sys.argv[2] + '/bound', 'w').close()
for _ in range(600):
    if os.path.exists(sys.argv[2] + '/release'):
        break
    time.sleep(1)
PY
    holder=$!
    for i in {1..20}; do [[ -e $fixture/bound ]] && break; sleep 1; done
    test -e "$fixture/bound"
fi
echo "Installing on $(uname -m) with expected DNS port $port"
umbrel apps.install.mutate --appId "$app"
if [[ $port == 5453 ]]; then touch "$fixture/release"; wait "$holder"; fi
umbrel apps.details.query --appId "$app" >"$fixture/details"
jq -e '.requiresHttps and .port == 8996 and .credentials.username == "admin" and (.credentials.password|length >= 12)' "$fixture/details" >/dev/null
jq -c '.credentials | {username,password}' "$fixture/details" >"$fixture/login"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
origin=https://$domain:8996
request() { curl --noproxy '*' --max-time 10 -sS --resolve "$domain:8996:127.0.0.1" --cacert "$fixture/ca.crt" -H "Origin: $origin" "$@"; }
api() { request -f -b "$fixture/cookies" -H "@$fixture/csrf" "$origin/api/v1/$1" "${@:2}"; }
days=7
for phase in install restart settings; do
    echo "Checking HTTPS and container settings after $phase"
    # Saving settings schedules a restart. The previous container can still answer
    # HTTPS briefly, so first wait for the instance carrying the new retention.
    ready=false
    for i in {1..75}; do
        if host docker inspect "$container" 2>/dev/null | jq -e --arg days "$days" '
            .[0] | .State.Running and any(.Config.Env[]; . == ("TELLTALE_TELEMETRY_QLOG_RETENTION_DAYS=" + $days))' >/dev/null &&
            request -f "$origin/api/v1/auth/status" 2>/dev/null | jq -e '.setupRequired == false' >/dev/null; then
            ready=true
            break
        fi
        sleep 2
    done
    [[ $ready == true ]]
    host docker exec "$container" /usr/local/bin/telltale health --url http://127.0.0.1:8053/readyz
    host docker exec "$container" /usr/local/bin/telltale config check /etc/telltale/telltale.toml --print | grep -Fx "retention_days = $days"
    host docker inspect "$container" | jq -e --arg ip "$ip" --arg port "$port" '.[0] |
        .Config.User=="65532:65532" and .HostConfig.ReadonlyRootfs and
        (.HostConfig.Privileged|not) and (.HostConfig.CapDrop|index("ALL")!=null) and
        .HostConfig.NetworkMode!="host" and
        (.HostConfig.PortBindings|keys==["1053/tcp","1053/udp"]) and
        all(.HostConfig.PortBindings[][]; .HostIp==$ip and .HostPort==$port) and
        ([.Mounts[] | select(.RW) | .Destination]==["/var/lib/telltale"])' >/dev/null
    request -f "$origin/" -o "$fixture/home"
    grep -qi TelltaleDNS "$fixture/home"
    [[ $(request -o /dev/null -w '%{http_code}' "$origin/api/v1/users") == 401 ]]
    request -f -c "$fixture/cookies" --json "@$fixture/login" "$origin/api/v1/auth/login" >"$fixture/session"
    jq -er 'select(.user.role=="admin") | "X-CSRF-Token: " + .csrfToken' "$fixture/session" >"$fixture/csrf"
    awk '$6=="telltale_session" && $4=="TRUE" {secure=1} END {exit !secure}' "$fixture/cookies"
    api auth/me | jq -e '.username=="admin"' >/dev/null
    if [[ $phase == install ]]; then
        api records/nas.home.arpa -X PUT --json '{"records":[{"type":"A","value":"192.168.10.32"}]}' | jq -e .applied >/dev/null
        api rules/deny-test -X PUT --json '{"action":"block","domain":"tracker.example.net"}' | jq -e .applied >/dev/null
        openssl rand -hex 20 >"$fixture/new"
        jq -c --rawfile pw "$fixture/new" '{currentPassword:.password,newPassword:($pw|rtrimstr("\n"))}' "$fixture/login" | api auth/password --json @- >/dev/null
        jq -cn --rawfile pw "$fixture/new" '{username:"admin",password:($pw|rtrimstr("\n"))}' >"$fixture/login"
    fi
    echo 'Checking actual DNS replies over UDP and TCP'
    python3 .github/tests/telltaledns/dns.py "$ip" "$port"
    if [[ $phase == install ]]; then
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    elif [[ $phase == restart ]]; then
        days=3
        umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"TELLTALE_TELEMETRY_QLOG_RETENTION_DAYS","value":"3"}]' >/dev/null
    fi
done
echo 'Verified the DNS record, filter and changed password across an Umbrel restart'
