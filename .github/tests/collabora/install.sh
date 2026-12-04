#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
app=denny-collabora
fixture="$RUNNER_TEMP/collabora"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec collabora-host "$@"; }
umbrel() { host umbreld client "$@"; }
occ() { host docker exec -u www-data nextcloud_web_1 php occ "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Office --password disposable-collabora-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Collabora Office'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
printf '%s\n' "$domain" > "$fixture/domain"
origin="https://$domain:9980"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 20 -sS "$@"; }
ready() {
  for attempt in {1..100}; do
    if request -f "$origin/hosting/discovery" -o "$fixture/discovery.xml" 2>/dev/null; then return; fi
    sleep 2
  done
  return 1
}
ready
python3 - "$fixture/discovery.xml" "$origin" <<'PY'
import sys
import xml.etree.ElementTree as ET
actions = ET.parse(sys.argv[1]).findall(".//action")
for extension in ("odt", "ods", "odp", "docx", "xlsx", "pptx"):
    assert any(a.get("name") == "edit" and a.get("ext") == extension and
               a.get("urlsrc", "").startswith(sys.argv[2] + "/browser/") for a in actions), extension
PY
request -f "$origin/hosting/capabilities" | jq -e '.productVersion == "26.04.6.2"' >/dev/null
admin='/browser/dist/admin/admin.html'
umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app and .port == 9980 and .requiresHttps and .credentials.defaultUsername == "admin") | .credentials.defaultPassword' > "$fixture/admin-password"
[[ -s $fixture/admin-password && $(cat "$fixture/admin-password") != umbrel ]]
[[ $(request -o /dev/null -w '%{http_code}' "$origin$admin") == 401 ]]
[[ $(request --user admin:umbrel -o /dev/null -w '%{http_code}' "$origin$admin") == 401 ]]
request -f --user "admin:$(cat "$fixture/admin-password")" "$origin$admin" -o "$fixture/console.html"
grep -qi '<html' "$fixture/console.html"
host docker inspect "${app}_server_1" | jq -e '.[0] | .Config.User == "1001" and ((.HostConfig.PortBindings // {}) | length == 0)' >/dev/null

umbrel apps.install.mutate --appId nextcloud
for attempt in {1..120}; do
  if occ status --output=json 2>/dev/null | jq -e '.installed' >/dev/null; then break; fi
  sleep 3
done
occ status --output=json | jq -e '.installed' >/dev/null
# Skip the first-login tour on the disposable Nextcloud account used by the browser test.
occ app:disable firstrunwizard
occ app:install richdocuments || occ app:enable richdocuments
# The browser normally supplies this host when the admin saves Office settings.
occ richdocuments:setup --wopi-url http://denny-collabora-code:9980 --callback-url "https://$domain:8081"
[[ $(occ config:app:get richdocuments public_wopi_url) == "$origin" ]]
# The internal callback also works for users who open Nextcloud using a different LAN address.
occ richdocuments:setup --wopi-url http://denny-collabora-code:9980 --callback-url http://nextcloud_web_1
# Match the normal Office settings UI: derive the callback from the browser request.
occ config:app:delete richdocuments wopi_callback_url
request -f -H 'Content-Type: application/json' --data '{"callbackUrl":"http://unauthorized.invalid/office"}' \
  "$origin/hosting/wopiAccessCheck" | jq -e '.status == "WopiHostNotAllowed"' >/dev/null
umbrel apps.list.query | jq -er '.[] | select(.id == "nextcloud") | .credentials.defaultPassword' > "$fixture/nextcloud-password"
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
request -f --user "admin:$(cat "$fixture/admin-password")" "$origin$admin" -o /dev/null
