#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Huginn test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-huginn
host() { docker exec huginn-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec huginn-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"

if git grep -nE '(^|[^0-9])8988([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-huginn/*' | grep -v 'sha256:'; then
    echo 'Another package references port 8988' >&2
    exit 1
fi
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Huginn'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec huginn-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
umbrel user.register.mutate --name Owner --password "$(openssl rand -hex 18)" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
echo 'Installing through the community store'
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" >"$fixture/app.json"
jq -e '.requiresHttps and .port == 8988 and .credentials.username == "admin"' "$fixture/app.json" >/dev/null
password=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/app.json")
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS=$fixture/ca.crt
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
    certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n huginn-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

for phase in install restart; do
    echo "Checking Huginn after $phase"
    for i in {1..80}; do
        if host docker inspect "${app}_web_1" "${app}_db_1" 2>/dev/null |
          jq -e 'length == 2 and all(.[]; .State.Health.Status=="healthy")' >/dev/null &&
          curl --noproxy '*' -fsS --max-time 8 --cacert "$NODE_EXTRA_CA_CERTS" "https://$domain:8988/users/sign_in" | grep -q 'user_login'; then break; fi
        sleep 2
    done
    host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
    host docker inspect "${app}_db_1" | jq -e '.[0] | .State.Health.Status=="healthy" and
      (.NetworkSettings.Networks | keys == ["denny-huginn_database"]) and (.HostConfig.PortBindings | length == 0)' >/dev/null
    host docker inspect "${app}_web_1" "${app}_worker_1" | jq -e '
      .[0].State.Health.Status=="healthy" and
      all(.[]; .State.Running and .Config.User=="1001:0" and (.HostConfig.Privileged|not)
        and (.HostConfig.PortBindings|length)==0
        and (.Config.Env | all(test("^(SEED_PASSWORD=|MYSQL_ROOT_PASSWORD=|INVITATION_CODE=try-huginn$)")|not))
        and (.Config.Env | index("ENABLE_SMOKESCREEN=true")!=null))' >/dev/null
    for part in web worker; do
        test "$(host docker exec "${app}_${part}_1" uname -m)" = "$(uname -m)"
        host docker exec "${app}_${part}_1" bash -c 'true >/dev/tcp/127.0.0.1/4750'
    done
    printf '%s' "$password" | python3 .github/tests/huginn/browser.py "$domain" "$phase"
    if [[ $phase == install ]]; then
        umbrel apps.stop.mutate --appId "$app"
        umbrel apps.start.mutate --appId "$app"
    fi
done
echo "Huginn verified on $(uname -m)"
