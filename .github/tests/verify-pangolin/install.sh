#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Pangolin check failed at %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=pangolin
fixture="$RUNNER_TEMP/pangolin"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec pangolin-host "$@"; }
umbrel() { host umbreld client "$@"; }
inside() { local container=${app}_${1}_1; shift; host docker exec "$container" "$@"; }

cp -r "candidate/$app" "$repo/"
printf 'id: pangolin\nname: Pangolin Test\n' > "$repo/umbrel-app-store.yml"
# Block public ACME traffic for the reserved .test hosts in the disposable fixture.
sed -i '/^  traefik:$/a\    extra_hosts: ["acme-v02.api.letsencrypt.org:127.0.0.1"]' "$repo/$app/docker-compose.yml"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Pangolin'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/verify-pangolin/store.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
TEST_PASSWORD=$(openssl rand -hex 18)
export TEST_PASSWORD
umbrel user.register.mutate --name Owner --password "$TEST_PASSWORD" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
for attempt in 1 2 3; do
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then break; fi
  tail -20 "$fixture/install.log" | sed -E 's/[a-zA-Z0-9+\/_=-]{32,}/[redacted]/g'
  if [[ $attempt == 3 ]] || ! grep -Eiq 'timeout|deadline exceeded|connection reset by peer' "$fixture/install.log"; then
    exit 1
  fi
  sleep 12
done
umbrel apps.details.query --appId "$app" | jq -e '.id == "pangolin" and .version == "1.28.3" and .requiresHttps and .port == 18972' >/dev/null
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
origin="https://$domain:18972"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$fixture/ca.crt"
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n pangolin-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"
request() {
  curl --noproxy '*' --cacert "$fixture/ca.crt" --max-time 15 -sS \
    --resolve "$domain:443:127.0.0.1" --resolve "$domain:18972:127.0.0.1" "$@"
}
client() {
  request -f -b "$fixture/cookies" -c "$fixture/cookies" -H "Origin: $origin" \
    -H "X-CSRF-Token: x-csrf-protection" "$@"
}
healthy() {
  local part
  for part in pangolin traefik gerbil; do
    for attempt in {1..80}; do
      if [[ $(host docker inspect -f '{{.State.Health.Status}}' "${app}_${part}_1") == healthy ]]; then break; fi
      sleep 2
    done
    host docker inspect "${app}_${part}_1" | jq -e '.[0] | .State.Health.Status == "healthy" and
      (.HostConfig.Privileged | not) and (.Mounts | all(.Destination != "/var/run/docker.sock"))' >/dev/null
  done
  inside gerbil wg show all listen-port | grep -qw 51981
  inside gerbil test -s /var/config/key
}
change_settings() {
  # Saving the settings schedules a restart in the background. The old
  # containers can still report healthy while the stack is shutting down.
  local before current
  before=$(host docker inspect -f '{{.State.StartedAt}}' "${app}_gerbil_1")
  umbrel apps.setSettings.mutate --appId "$app" --environment "$1" | jq -e '. == true' >/dev/null
  for attempt in {1..100}; do
    current=$(host docker inspect -f '{{if .State.Running}}{{.State.StartedAt}}{{end}}' "${app}_gerbil_1" 2>/dev/null || true)
    if [[ -n $current && $current != "$before" ]]; then
      healthy
      return
    fi
    sleep 2
  done
  return 1
}
ready() {
  for attempt in {1..50}; do
    if client "$origin/api/v1/auth/initial-setup-complete" 2>/dev/null | jq -e ".data.complete == $1" >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
echo 'Verifying the local gateway and WireGuard'
healthy
request -f -c "$fixture/cookies" -H "Origin: https://$domain" --json "$(jq -nc --arg password "$TEST_PASSWORD" '{password:$password}')" "https://$domain/trpc/user.login" -o /dev/null
ready false
[[ $(request -o /dev/null -w '%{http_code}' "$origin/") == 302 ]]
client "$origin/auth/initial-setup" -o "$fixture/setup.html"
grep -q '<title>Initial Setup - Pangolin' "$fixture/setup.html"
grep -q 'setupToken' "$fixture/setup.html"
host docker inspect "${app}_pangolin_1" | jq -e '.[0] | .Config.User == "1000:1000" and
  (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["pangolin_gateway"])' >/dev/null
inside pangolin node -e 'fetch("http://127.0.0.1:3001/api/v1/traefik-config").then(r=>process.exit(r.status===401?0:1))'
inside traefik sh -ec 'if grep -q websecure /etc/traefik/traefik.yml; then exit 1; fi'
[[ $(inside pangolin uname -m) == "$(uname -m)" ]]
key=$(inside gerbil sha256sum /var/config/key)

echo 'Creating a disposable administrator and checking one-time setup'
token=$(umbrel apps.details.query --appId "$app" | jq -er '.credentials.password | select(length == 64) | .[:32]')
[[ $token =~ ^[a-z0-9]{32}$ ]]
creds=$(jq -nc --arg password "Fixture-Only!391-$(openssl rand -hex 12)" '{email:"owner@example.org",password:$password}')
jq -c --arg token "$token" '.+{setupToken:$token}' <<< "$creds" | python3 .github/tests/verify-pangolin/browser.py "$domain"
client --json "{\"token\":\"$token\"}" "$origin/api/v1/auth/validate-setup-token" | jq -e '.data.valid == false' >/dev/null
login() {
  client --json "$creds" "$origin/api/v1/auth/login" | jq -e '.success' >/dev/null
  client "$origin/api/v1/user" | jq -e '.data.serverAdmin == true' >/dev/null
  grep -q $'\tTRUE\t[0-9]*\tpangolin_session\t' "$fixture/cookies"
}
login
echo 'Restarting without changing the owner or tunnel key'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
healthy
ready true
login
[[ $(inside gerbil sha256sum /var/config/key) == "$key" ]]

echo 'Enabling the test domain. No real DNS, certificates or router changes.'
change_settings '[{"name":"PANGOLIN_DOMAIN","value":"demo.test"},{"name":"PANGOLIN_ACME_EMAIL","value":"owner@example.org"}]'
[[ $(client -o /dev/null -w '%{redirect_url}' "$origin/") == https://pangolin.demo.test/ ]]
[[ $(curl --noproxy '*' -sS -o /dev/null -w '%{redirect_url}' -H 'Host: pangolin.demo.test' http://127.0.0.1:19081/) == https://pangolin.demo.test/ ]]
public() {
  # Only the test fixture uses the default self-signed Traefik certificate.
  curl --noproxy '*' --max-time 20 -ksS --connect-to pangolin.demo.test:443:127.0.0.1:19444 \
    -b "$fixture/public" -c "$fixture/public" -H 'Origin: https://pangolin.demo.test' \
    -H 'X-CSRF-Token: x-csrf-protection' "https://pangolin.demo.test/api/v1/$1" "${@:2}"
}
public auth/login -f --json "$creds" | jq -e '.success' >/dev/null
public user -f | jq -e '.data.serverAdmin == true' >/dev/null
public org -f -X PUT --json '{"orgId":"lab","name":"Lab","subnet":"100.90.128.0/24","utilitySubnet":"100.96.128.0/24"}' | jq -e '.data.orgId=="lab"' >/dev/null
site=$(public org/lab/site -f -X PUT --json '{"name":"Local","type":"local"}' | jq -er '.data.siteId')
resource=$(public org/lab/resource -f -X PUT --json '{"name":"Notes","mode":"http","subdomain":"notes","domainId":"domain1"}' | jq -er '.data.resourceId')
# Attach a disposable HTTP target only to the project network.
image=$(host docker inspect -f '{{.Image}}' "${app}_pangolin_1")
host docker run --rm -d --name sample-notes --network pangolin_gateway --user 1000:1000 \
  --read-only --cap-drop ALL --entrypoint node "$image" -e \
  'require("http").createServer((req,res)=>res.end("Pangolin test note")).listen(8080)' >/dev/null
ip=$(host docker inspect -f '{{.NetworkSettings.Networks.pangolin_gateway.IPAddress}}' sample-notes)
[[ -n $ip ]]
public "resource/$resource/target" -f -X PUT --json "{\"siteId\":$site,\"ip\":\"$ip\",\"method\":\"http\",\"port\":8080}" | jq -e '.success' >/dev/null
for attempt in {1..30}; do
  code=$(curl --noproxy '*' -ksS --max-time 10 --connect-to notes.demo.test:443:127.0.0.1:19444 -o "$fixture/notes" -w '%{http_code}' https://notes.demo.test/)
  if [[ $code == 401 || $code == 302 ]]; then break; fi
  sleep 2
done
[[ $code == 401 || $code == 302 ]]
echo 'Checking a three-day grant and revocation against the sample service'
access=$(public "resource/$resource/access-token" -f --json '{"title":"Test share","validForSeconds":259200}' | jq -e '.data')
token_id=$(jq -er .accessTokenId <<<"$access")
grant=$(jq -er .accessToken <<<"$access")
guest() {
  curl --noproxy '*' -ksS --max-time 10 --connect-to notes.demo.test:443:127.0.0.1:19444 \
    -H "P-Access-Token-Id: $token_id" -H "P-Access-Token: $grant" \
    -o "$fixture/notes" -w '%{http_code}' https://notes.demo.test/
}
[[ $(guest) == 200 ]]
grep -qx 'Pangolin test note' "$fixture/notes"
public "access-token/$token_id" -f -X DELETE | jq -e '.success' >/dev/null
code=$(guest)
[[ $code == 401 || $code == 302 || $code == 403 ]]
host docker rm -f sample-notes >/dev/null
echo 'Verified the protected resource, restoring LAN mode'
change_settings '[]'
ready true
[[ $(inside gerbil sha256sum /var/config/key) == "$key" ]]
login
client "https://$domain:18972/api/v1/org/lab" | jq -e '.data.org.orgId == "lab"' >/dev/null
inside traefik sh -ec 'if grep -q websecure /etc/traefik/traefik.yml; then exit 1; fi'
echo "Pangolin verified on $(uname -m)"
