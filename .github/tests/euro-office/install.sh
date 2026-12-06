#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Installation check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-euro-office
fixture="$RUNNER_TEMP/euro-office"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec euro-office-host "$@"; }
umbrel() { host umbreld client "$@"; }
occ() { host docker exec --user www-data nextcloud_web_1 php occ "$@"; }

for attempt in {1..100}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Office --password disposable-euro-office-test >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Test Euro-Office installation'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do [[ -s "$fixture/url" ]] && break; sleep 1; done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId nextcloud
umbrel apps.install.mutate --appId "$app"

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
printf '%s\n' "$domain" > "$fixture/domain"
origin="https://$domain:9981"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
umbrel apps.list.query | jq -er '.[] | select(.id == "nextcloud") | .credentials.defaultPassword' > "$fixture/nextcloud-password"
request() { curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 12 -fsS "$@"; }
ready() {
  for attempt in {1..150}; do
    if [[ $(request "$origin/healthcheck" 2>/dev/null) == true ]]; then return 0; fi
    if (( $(host docker inspect -f '{{.RestartCount}}' "${app}_server_1") >= 3 )); then
      echo "The Document Server restarted three times before becoming ready." >&2
      return 1
    fi
    sleep 3
  done
  return 1
}
ready
for service in server database; do
  id=$(host docker inspect -f '{{.Image}}' "${app}_${service}_1")
  arch=$(host docker image inspect -f '{{.Architecture}}' "$id")
  [[ "$arch" == "$(dpkg --print-architecture)" ]]
done
request "$origin/welcome/umbrel.html" > "$fixture/launch.html"
grep -Fq "https://$domain:8081/apps/files/" "$fixture/launch.html"
request "$origin/web-apps/apps/api/documents/api.js" -o /dev/null
[[ $(occ config:app:get eurooffice DocumentServerUrl) == "$origin/" ]]
[[ $(occ config:app:get eurooffice DocumentServerInternalUrl) == http://denny-euro-office-docs/ ]]
[[ $(occ config:app:get eurooffice StorageUrl) == http://nextcloud_web_1/ ]]
[[ $(occ config:app:get eurooffice jwt_header) == AuthorizationJwt ]]
occ eurooffice:documentserver --check

# A second installation must preserve an administrator's selected editor.
occ config:app:set eurooffice DocumentServerUrl --value='https://configured.example.invalid/'
host /home/umbrel/umbrel/app-data/denny-euro-office/hooks/post-install
[[ $(occ config:app:get eurooffice DocumentServerUrl) == https://configured.example.invalid/ ]]
occ config:app:set eurooffice DocumentServerUrl --value="$origin/"

occ app:disable firstrunwizard
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
occ eurooffice:documentserver --check
