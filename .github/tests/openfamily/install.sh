#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenFamily check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-openfamily
container=${app}_web_1
fixture="$RUNNER_TEMP/openfamily"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec openfamily-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec openfamily-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18492([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-openfamily/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenFamily'
npm install --fetch-retries=2 --fetch-timeout=30000 --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..100}; do
  if [[ -s $fixture/url ]] && umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
password=$(openssl rand -hex 18)
umbrel user.register.mutate --name Owner --password "$password" >/dev/null
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
# Umbrel rolls back a failed image pull. Retry only transient registry
# failures, never a migration, startup failure or timed-out CLI operation.
for attempt in 1 2 3; do
  echo "Installing $app on $(uname -m), attempt $attempt"
  if umbrel apps.install.mutate --appId "$app" >"$fixture/install.log" 2>&1; then
    break
  else
    status=$?
  fi
  tail -80 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18492' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
export OPENFAMILY_ORIGIN="https://$domain:18492"
export TEST_PASSWORD
TEST_PASSWORD=$(openssl rand -hex 21)

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web() { host docker exec "$container" "$@"; }
wait_ready() {
  for attempt in {1..120}; do
    if [[ $(web printenv REGISTRATION_ENABLED 2>/dev/null || true) == "$1" ]] &&
       curl -fsS --cacert "$NODE_EXTRA_CA_CERTS" --max-time 4 "$OPENFAMILY_ORIGIN/health" 2>/dev/null |
       jq -e '.status == "ok"' >/dev/null; then return; fi
    sleep 2
  done
  echo 'OpenFamily did not become ready through the HTTPS proxy' >&2
  return 1
}
wait_ready true
image=$(host docker inspect -f '{{.Image}}' "$container")
test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
test "$(web printenv INTEGRATIONS_BLOCK_PRIVATE_IPS)" = true
test "$(web printenv APP_PUBLIC_URL)" = "$OPENFAMILY_ORIGIN"
host docker inspect "$container" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-openfamily_openfamily"]) and
  any(.Mounts[]; .Destination=="/data" and .RW and .Type=="bind") and
  any(.HostConfig.SecurityOpt[]; test("^no-new-privileges([:=]true)?$"))' >/dev/null
test "$(web stat -c %a /data/openfamily.env)" = 600
secrets=$(web sha256sum /data/openfamily.env)
node .github/tests/openfamily/client.mjs setup

umbrel apps.setSettings.mutate --appId "$app" \
  --environment '[{"name":"REGISTRATION_ENABLED","value":"false"}]' >/dev/null
wait_ready false
node .github/tests/openfamily/client.mjs invite
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready false
test "$(web sha256sum /data/openfamily.env)" = "$secrets"
node .github/tests/openfamily/client.mjs restart
echo "Verified OpenFamily on $arch, including persistent accounts, settings, shopping list and keys"
