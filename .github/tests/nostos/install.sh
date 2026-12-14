#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Nostos test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-nostos
web=${app}_web_1
host() { docker exec nostos-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec nostos-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])5099([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-nostos/*' | grep -v 'sha256:'; then
    echo 'Another package references port 5099' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Nostos'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec nostos-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 5099' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
origin="https://$domain:5099"
request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 30 -sS "$@"; }
client() { request -f -b "$fixture/cookies" -H "Origin: $origin" "$@"; }
api() { client "$origin/api/$1" "${@:2}"; }
ready() {
    local previous=${1:-}
    for _ in {1..75}; do
        if host docker inspect "$web" 2>/dev/null |
            jq -e --arg old "$previous" '.[0] | .Id!=$old and .State.Health.Status=="healthy"' >/dev/null &&
           client "$origin/health/ready" 2>/dev/null | jq -e '.status=="ok"' >/dev/null; then return; fi
        sleep 2
    done
    return 1
}
check_private() {
    for path in / /api/books /opds/ "/api/books/$book/file" "/api/writings/$draft" "/api/backup/download/$backup"; do
        [[ $(request -w '%{http_code}' -o /dev/null "$origin$path") =~ ^(302|303|307|401|403)$ ]]
    done
}
check_library() {
    api "books/$book/file" -o "$fixture/download.pdf"
    cmp "$fixture/Ocean.pdf" "$fixture/download.pdf"
    api "writings/$draft" | jq -e '.content=="## Ocean currents"' >/dev/null
    api backup/history | jq -e --arg id "$backup" 'any(.[]; .id==$id and .sizeBytes>0)' >/dev/null
    client "$origin/opds/" -o "$fixture/catalog"
    grep -q 'The Albatross' "$fixture/catalog"
    check_private
}

request -f -c "$fixture/cookies" -H "Origin: https://$domain" --json "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
ready
host docker inspect "$web" | jq -e '.[0] |
    .Config.User=="1000:1000" and .HostConfig.ReadonlyRootfs and
    (.HostConfig.Privileged | not) and .HostConfig.CapDrop==["ALL"] and
    (.HostConfig.PortBindings | length)==0 and
    (.NetworkSettings.Networks | keys == ["denny-nostos_library"]) and
    any(.Mounts[]; .Destination=="/data" and .RW) and
    all(.Mounts[]; (.Destination | startswith("/external/") | not))' >/dev/null
test "$(host docker exec "$web" uname -m)" = "$(uname -m)"
client "$origin/library" -o "$fixture/home"
grep -q '<title>Nostos</title>' "$fixture/home"

echo 'Saving a PDF, a draft and a local backup through the authenticated proxy'
python3 .github/tests/inkheart/sample.py "$fixture/Ocean.pdf"
book=$(api books --json '{"type":"ebook","title":"The Albatross","author":"Ocean Society","fileUploadExpected":true}' | jq -er .id)
api "books/$book/file" -F "file=@$fixture/Ocean.pdf" | jq -e .uploaded >/dev/null
draft=$(api writings --json '{"name":"Field notes","type":"Document"}' | jq -er .id)
api "writings/$draft" -X PUT --json '{"name":"Field notes","content":"## Ocean currents"}' >/dev/null
backup=$(api backup/trigger -X POST | jq -er 'select(.status=="Completed") | .id')
check_library

echo 'Checking the library, key ring and backup after a restart'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check_library
host docker exec "$web" sh -ec 'test -s /data/nostos.db && test -s /data/keys/key-*.xml'

echo 'Linking two optional, read-only folders in Umbrel Files'
umbrel files.createDirectory.mutate --path /Home/Reading >/dev/null
umbrel files.createDirectory.mutate --path /Home/Calibre >/dev/null
docker exec -i --user 1000:1000 nostos-host sh -c 'cat > /home/umbrel/umbrel/home/Reading/Seabirds.pdf' <"$fixture/Ocean.pdf"
# Saving folder settings returns before Umbrel replaces the running container.
previous=$(host docker inspect -f '{{.Id}}' "$web")
umbrel apps.setSettings.mutate --appId "$app" \
    --folderAccess '[{"id":"books","sourcePath":"/Home/Reading"},{"id":"calibre","sourcePath":"/Home/Calibre"}]' >/dev/null
ready "$previous"
host docker inspect "$web" | jq -e '.[0] |
    any(.Mounts[]; .Destination=="/external/media" and .RW==false) and
    any(.Mounts[]; .Destination=="/external/calibre" and .RW==false)' >/dev/null
api calibre | jq -e '.folderSupported and (.available | not)' >/dev/null
api external-media | jq -e '.mounted' >/dev/null
api external-media/scan -X POST >/dev/null
for _ in {1..30}; do
    api external-media/scan -o "$fixture/scan"
    if jq -e '.scan.status=="done"' "$fixture/scan" >/dev/null; then break; fi
    sleep 1
done
jq -e 'any(.items[]; .location=="Seabirds.pdf" and .status=="ready")' "$fixture/scan" >/dev/null
check_library
echo "Nostos verified on $(uname -m)"
