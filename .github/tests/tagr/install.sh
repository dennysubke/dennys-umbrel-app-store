#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Tagr test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-tagr
web=${app}_web_1
host() { docker exec tagr-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec tagr-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])5100([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-tagr/*' | grep -v 'sha256:'; then
    echo 'Another package references port 5100' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Tagr'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec tagr-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" >"$fixture/details.json"
jq -e '.requiresHttps and .port == 5100' "$fixture/details.json" >/dev/null
app_password=$(jq -er '.credentials | select(.username=="admin") | .password | select(length>=32)' "$fixture/details.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
    certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n tagr-ci -i "$NODE_EXTRA_CA_CERTS"

check=.github/tests/tagr/check.py
library=/home/umbrel/umbrel/home/Downloads/Tagr
python3 "$check" sample >"$fixture/sample.wav"

verify() {
    local stage=$1 source=$2
    for _ in {1..100}; do
        if host docker inspect "$web" 2>/dev/null | jq -e --arg dir "$source" '.[0] |
            .State.Health.Status=="healthy" and .Config.User=="1000:1000" and
            .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
            .HostConfig.CapDrop==["ALL"] and (.HostConfig.PortBindings | length)==0 and
            (.NetworkSettings.Networks | keys == ["denny-tagr_music"]) and
            any(.Mounts[]; .Destination=="/data" and .RW) and
            any(.Mounts[]; .Destination=="/music/Library" and .Source==$dir and .RW)' >/dev/null; then
            test "$(host docker exec "$web" uname -m)" = "$(uname -m)"
            printf '%s' "$app_password" | python3 "$check" "https://$domain:5100" "$stage"
            return
        fi
        sleep 2
    done
    echo "Tagr did not become ready for $stage" >&2
    exit 1
}

put_song() {
    docker exec -i --user 1000:1000 tagr-host sh -ec 'cat > "$1"' sh "$1" <"$fixture/sample.wav"
}

put_song "$library/First.wav"
verify install "$library"
host grep -aFq 'North Sea' "$library/First.wav"
host test -s "$library/Second.wav"
host docker exec "$web" test -s /data/tagr.db
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
verify restart "$library"

umbrel files.createDirectory.mutate --path /Home/Albums >/dev/null
albums=/home/umbrel/umbrel/home/Albums
put_song "$albums/Harbour.wav"
umbrel apps.setSettings.mutate --appId "$app" \
    --folderAccess '[{"id":"umbrel-downloads:Tagr","sourcePath":"/Home/Albums"}]' >/dev/null
verify switch "$albums"
host grep -aFq 'Harbour Lights' "$albums/Harbour.wav"
host grep -aFq 'North Sea' "$library/First.wav"
echo "Verified Tagr on $(uname -m)"
