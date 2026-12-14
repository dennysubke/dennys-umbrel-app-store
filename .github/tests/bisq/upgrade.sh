#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Bisq check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-bisq
container=${app}_web_1
fixture="$RUNNER_TEMP/bisq"
repo="$fixture/repositories/umbrel-apps.git"
host() { docker exec bisq-host "$@"; }
umbrel() { timeout --kill-after=5s 1100 docker exec bisq-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }
version=$(yq -r '.version' "$app/umbrel-app.yml")
key=/config/Bisq/btc_mainnet/keys/sig.key

if [[ $1 == prepare ]]; then
  commit_store() {
    git -C "$repo" add .
    git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm "$1"
  }

  # Use a fresh profile in the actual preceding package. Never accept terms.
  mkdir -p "$repo/$app/data"
  cp umbrel-app-store.yml "$repo/"
  legacy=2f9140eb8b73d88fa81f681662025b71bdbdbc9d
  for file in docker-compose.yml umbrel-app.yml data/.gitkeep; do
    curl -fsSL --retry 3 "https://raw.githubusercontent.com/dennysubke/dennys-umbrel-app-store/$legacy/$app/$file" -o "$repo/$app/$file"
  done
  git -C "$repo" init -q --initial-branch=main
  commit_store 'Install Bisq 1.10.4'
  npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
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
  umbrel apps.install.mutate --appId "$app"
  for attempt in {1..90}; do
    if web grep -q 'Using JavaFX' /config/Bisq/bisq.log 2>/dev/null; then break; fi
    sleep 2
  done
  test "$(web cat /config/Bisq/version)" = 1.10.4
  web test -s "$key"
  web sha256sum "$key" > "$fixture/identity"
  printf %s "$password" > "$fixture/login"

  cp -r "$app/." "$repo/$app/"
  commit_store "Offer Bisq $version"
  # Refresh the local test repository immediately instead of waiting for the
  # next scheduled repository sync. The app and its profile stay installed.
  url=$(cat "$fixture/url")
  umbrel appStore.removeRepository.mutate --url "$url" >/dev/null
  umbrel appStore.addRepository.mutate --url "$url" >/dev/null
  umbrel appStore.registry.query |
    jq -e --arg id "$app" --arg v "$version" 'any(.[].apps[]; .id == $id and .version == $v)' >/dev/null
  exit 0
fi

if [[ $1 == update ]]; then
  echo "Upgrading from Bisq 1.10.4 to $version"
  umbrel apps.update.mutate --appId "$app"
  umbrel apps.details.query --appId "$app" |
    jq -e --arg v "$version" '.requiresHttps and .port == 8399 and .version == $v'
  exit 0
fi

[[ $1 == verify ]]
identity=$(cat "$fixture/identity")
password=$(cat "$fixture/login")
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n bisq-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

check_desktop() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null &&
        [[ "$(web cat /config/Bisq/version)" == "$version" ]]; then break; fi
    sleep 2
  done
  web pgrep -u 1000 -x Bisq >/dev/null
  host docker inspect "$container" | jq -e '.[0] |
    .State.Health.Status == "healthy" and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-bisq_desktop"]) and
    (.Mounts | any(.Destination == "/config" and .RW))'
  [[ "$(web cat /config/Bisq/version)" == "$version" ]]
  [[ "$(web sha256sum "$key")" == "$identity" ]]
  host docker exec --user 1000:1000 "$container" sh -ec 'grep -q classes.jsa /proc/$(pgrep -u 1000 -x Bisq | head -1)/maps'
  [[ "$(curl --noproxy '*' --cacert "$NODE_EXTRA_CA_CERTS" --max-time 10 -sS -o /dev/null -w '%{http_code}' "https://$domain:8399/")" == 302 ]]
  printf '%s' "$password" | python3 .github/tests/bisq/browser.py "$domain"
}
check_desktop
image=$(host docker inspect "$container" -f '{{.Image}}')
umbrel apps.stop.mutate --appId "$app"
start=$SECONDS
umbrel apps.start.mutate --appId "$app"
check_desktop
[[ "$(host docker inspect "$container" -f '{{.Image}}')" == "$image" ]]
echo "Restart, login and desktop check took $((SECONDS-start)) seconds. Signing identity and built image retained."
