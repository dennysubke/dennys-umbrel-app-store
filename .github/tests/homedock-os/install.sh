#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "HomeDock test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-homedock-os
web=${app}_web_1
engine=${app}_engine_1
host() { docker exec hd-host "$@"; }
umbrel() { timeout --kill-after=5s 420 docker exec hd-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"

if git grep -nE '(^|[^0-9])(8987|1897[0-9])([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-homedock-os/*' | grep -v 'sha256:'; then
    echo 'Another package references a HomeDock port' >&2
    exit 1
fi
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test HomeDock OS'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec hd-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
export HD_OWNER=$(openssl rand -hex 18)
export HD_ACCOUNT=$(openssl rand -hex 12)
umbrel user.register.mutate --name Owner --password "$HD_OWNER" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
echo 'Installing through the community store'
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8987' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS=$fixture/ca.crt
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
    certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n homedock-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

for phase in install restart; do
    echo "Checking the two engines, TLS and the desktop after $phase"
    for i in {1..80}; do
        if host docker inspect "$web" "$engine" 2>/dev/null | jq -e 'length == 2 and all(.[]; .State.Health.Status=="healthy")' >/dev/null; then break; fi
        sleep 2
    done
    host docker inspect "$web" "$engine" | jq -e '
      all(.[]; .State.Health.Status=="healthy" and
          .HostConfig.NetworkMode!="host" and all(.Mounts[]; .Source!="/var/run/docker.sock" and .Source!="/run/docker.sock")) and
      .[0].Config.User=="1000:1000" and .[1].HostConfig.Privileged and
      (.[0].HostConfig | (.Privileged|not) and .ReadonlyRootfs and (.PortBindings|length)==0) and
      (.[1].HostConfig.PortBindings | length==10 and all(keys[];test("^1897[0-9]/tcp$")))' >/dev/null
    ip=$(host docker inspect "$engine" | jq -er '.[0].HostConfig.PortBindings["18970/tcp"][0].HostIp')
    test "$(host docker exec "$web" uname -m)" = "$(uname -m)"
    host docker exec "$web" docker info --format '{{.DockerRootDir}}' | grep -qx /var/lib/docker
    host docker exec "$web" docker info --format 'HomeDock Docker driver {{.Driver}}'
    if [[ $phase == install ]]; then
        host docker exec "$engine" stat -f -c 'Backing filesystem %T' /var/lib/docker
        test -z "$(host docker exec "$web" docker ps -aq)"
    fi
    python3 .github/tests/homedock-os/desktop.py "$domain" "$phase"
    # This HTTP response must come through both port mappings.
    curl --noproxy '*' -fsS --max-time 10 "http://$ip:18970/" | grep -qx 'home-dock-test'
    host docker exec "$web" grep -qx home-dock-test /DATA/HomeDock/AppData/it-tools/index.html
    if host docker inspect it-tools >/dev/null 2>&1; then exit 1; fi
    if [[ $phase == install ]]; then
        child_id=$(host docker exec "$web" docker inspect -f '{{.Id}}' it-tools)
        host docker exec "$web" sh -ec 'echo persistent >_user_packages/_storage/testowner/Documents/restart.txt'
        host docker exec "$web" docker exec it-tools sh -ec 'echo persistent >/www/restart.txt'
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    else
        test "$(host docker exec "$web" docker inspect -f '{{.Id}}' it-tools)" = "$child_id"
        host docker exec "$web" grep -qx persistent _user_packages/_storage/testowner/Documents/restart.txt
        curl --noproxy '*' -fsS --max-time 10 "http://$ip:18970/restart.txt" | grep -qx persistent
    fi
done
echo "HomeDock OS, private Docker, HTTPS and restart verified on $(uname -m)"
