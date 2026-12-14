#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Inkheart test failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-inkheart
web=${app}_web_1
host() { docker exec inkheart-host "$@"; }
umbrel() { timeout --kill-after=5s 480 docker exec inkheart-host umbreld client "$@"; }
fixture=$(mktemp -d)
repo=$fixture/repositories/umbrel-apps.git
mkdir -p "$repo"
if git grep -nE '(^|[^0-9])8995([^0-9]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-inkheart/*' | grep -v 'sha256:'; then
    echo 'Another package references port 8995' >&2
    exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Inkheart'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for i in {1..75}; do
    if [[ -s $fixture/url ]] && timeout 10 docker exec inkheart-host umbreld client user.exists.query >/dev/null 2>&1; then break; fi
    sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" | jq -e '.requiresHttps and .port == 8995' >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate >"$fixture/ca.crt"
origin="https://$domain:8995"
request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 10 -sS "$@"; }
client() { request -f -b "$fixture/cookies" -H "Origin: $origin" "$@"; }
api() { client "$origin/api/$1" "${@:2}"; }
ready() {
    for i in {1..75}; do
        if api health 2>/dev/null | jq -e '.status == "ok"' >/dev/null; then return; fi
        sleep 2
    done
    return 1
}
check_mounts() {
    host docker inspect "$web" | jq -e '.[0] |
        .Config.User=="1000:1000" and .HostConfig.ReadonlyRootfs and
        (.HostConfig.PortBindings | length)==0 and
        (.NetworkSettings.Networks | keys == ["denny-inkheart_library"]) and
        any(.Mounts[]; .Destination=="/media" and .RW==false) and
        ([.Mounts[] | select(.RW) | .Destination] | sort)==["/config","/covers","/thumbnails"]' >/dev/null
    host docker network inspect "${app}_library" | jq -e '.[0].Internal' >/dev/null
}
wait_for_text() {
    for i in {1..60}; do
        if api 'search/fulltext?q=albatross' 2>/dev/null |
            jq -e --arg title "$1" 'length==1 and .[0].title==$title and .[0].page_num==1' >/dev/null; then return; fi
        sleep 2
    done
    return 1
}
request -f -c "$fixture/cookies" -H "Origin: https://$domain" --json "{\"password\":\"$password\"}" "https://$domain/trpc/user.login" -o /dev/null
ready
check_mounts
api settings | jq -e '.telemetry_config_override and .telemetry_enabled==false' >/dev/null
client "$origin/" -o "$fixture/home"
grep -q '<title>Inkheart</title>' "$fixture/home"

echo 'Indexing a PDF from Umbrel Files'
python3 .github/tests/inkheart/sample.py "$fixture/Ocean.pdf"
copy_pdf() {
    docker exec -i --user 1000:1000 inkheart-host sh -c 'cat > "$1"' sh "/home/umbrel/umbrel/home/$1" <"$fixture/Ocean.pdf"
}
umbrel files.createDirectory.mutate --path /Home/Downloads/Inkheart/Guides >/dev/null
copy_pdf Downloads/Inkheart/Guides/Ocean.pdf
umbrel files.list.query --path /Home/Downloads/Inkheart/Guides | jq -e 'any(.. | objects; .name? == "Ocean.pdf")' >/dev/null
api indexer/start -X POST >/dev/null
wait_for_text Ocean
doc=$(api 'search?q=Ocean' | jq -ec '.[0] | select(.pages==1 and .filename=="Ocean.pdf")')
id=$(jq -er .id <<<"$doc")
cover=$(jq -er .cover_name <<<"$doc")
folder=$(api 'search?q=Guides' | jq -er '.[0] | select(.is_dir) | .id')
for path in / /api/mediaroot "/api/file/$id" "/cover/$cover" "/reader/$id"; do
    [[ $(request -w '%{http_code}' -o /dev/null "$origin$path") =~ ^(302|303|307|401|403)$ ]]
done
client "$origin/cover/$cover" -o "$fixture/cover.jpg"
file "$fixture/cover.jpg" | grep -q 'JPEG image'
client "$origin/reader/$id?page=1" -o "$fixture/reader"
grep -q "/thumbnail/$id" "$fixture/reader"
api "file/$id" -o "$fixture/download.pdf"
cmp "$fixture/Ocean.pdf" "$fixture/download.pdf"
api pins --json "{\"id\":\"$folder\"}" | jq -e .success >/dev/null
collection=$(api collections --json '{"name":"Reading list"}' | jq -er .id)
api "collections/$collection/items" --json "{\"item_id\":\"$id\"}" | jq -e .success >/dev/null

echo 'Checking saved pins, collections and search after a restart'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
wait_for_text Ocean
api pins | jq -e --arg id "$folder" '.pinned[0].current_item.id==$id' >/dev/null
api collections | jq -e --arg id "$id" '.collections[0].items[0].current_item.id==$id' >/dev/null

echo 'Checking a different read-only PDF folder'
umbrel files.createDirectory.mutate --path /Home/Fieldwork >/dev/null
copy_pdf Fieldwork/Seabirds.pdf
umbrel apps.setSettings.mutate --appId "$app" --folderAccess '[{"id":"library","sourcePath":"/Home/Fieldwork"}]' >/dev/null
ready
wait_for_text Seabirds
check_mounts
api 'search?q=Ocean' | jq -e 'length==0' >/dev/null
echo "Inkheart verified on $(uname -m)"
