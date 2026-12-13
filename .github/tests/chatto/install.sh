#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Chatto check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-chatto
container=${app}_web_1
fixture="$RUNNER_TEMP/chatto"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec chatto-host "$@"; }
umbrel() { host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Chatto'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Owner --password disposable-chatto-host >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 8969 and .credentials.username == "founder"' "$fixture/details.json" >/dev/null
password=$(jq -er '.credentials.password | select(length >= 32)' "$fixture/details.json")

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n chatto-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
       curl --noproxy '*' -fsS --max-time 5 --cacert "$NODE_EXTRA_CA_CERTS" "https://$domain:8969/readyz" |
         jq -e '.status == "ready"' >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
ready
host docker inspect "$container" | jq -e '.[0] |
  .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and (.HostConfig.Privileged | not) and
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-chatto_chatto"]) and
  (.Config.Env | all(startswith("INITIAL_PASSWORD=") | not)) and
  (.Config.Env | index("CHATTO_AUTH_DIRECT_REGISTRATION=false") != null)' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
web /chatto --version
web /chatto config check -c /data/server/chatto.toml
web sh -ec 'test "$(stat -c %a /data/server/chatto.toml)" = 600 && test "$(stat -c %a /tmp/chatto/operator.sock)" = 600'
config=$(web sha256sum /data/server/chatto.toml)
printf '%s\n' disposable-chatto-member |
  docker exec -i chatto-host docker exec -i "$container" /chatto operator user create --login river --password-stdin >/dev/null
printf '%s' "$password" | python3 .github/tests/chatto/browser.py "$domain" install

updated=changed-chatto-owner-password
owner=$(web /chatto operator user get --login founder --json | jq -er '.member.user.id')
printf '%s\n' "$updated" |
  docker exec -i chatto-host docker exec -i "$container" /chatto operator user set-password "$owner" --password-stdin >/dev/null
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
[[ $(web sha256sum /data/server/chatto.toml) == "$config" ]]
printf '%s' "$updated" | python3 .github/tests/chatto/browser.py "$domain" restart
echo "Verified Chatto on $(uname -m)"
