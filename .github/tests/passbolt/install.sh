#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Passbolt check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-passbolt
container=${app}_web_1
fixture="$RUNNER_TEMP/passbolt"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec passbolt-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec passbolt-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18479([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-passbolt/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Passbolt'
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
jq -e '.requiresHttps and .port == 18479' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n passbolt-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

code=$(jq -er '.credentials.password | select(length == 64)' "$fixture/details.json")
web() { host docker exec "$container" "$@"; }
query() {
  host docker exec "${app}_db_1" sh -ec \
    'MYSQL_PWD="$MARIADB_PASSWORD" mariadb -NBu "$MARIADB_USER" "$MARIADB_DATABASE" -e "$1"' sh "$1"
}
ready() {
  for attempt in {1..100}; do
    if [[ $(host docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null) == healthy ]]; then break; fi
    sleep 2
  done
  for service in db web; do
    host docker inspect "${app}_${service}_1" | jq -e '.[0] |
      .State.Health.Status == "healthy" and (.HostConfig.Privileged | not) and
      (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | has("umbrel_main_network") | not) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  done
  host docker network inspect "${app}_database" | jq -e '.[0].Internal' >/dev/null
  [[ $(web uname -m) == "$(uname -m)" && $(web id -u) == 33 ]]
  [[ $(web printenv APP_FULL_BASE_URL) == "https://$domain:18479" ]]
  web sh -ec 'test -s /etc/passbolt/gpg/serverkey_private.asc && test -s /etc/passbolt/jwt/jwt.key'
  web php -l /opt/umbrel/setup.php
  [[ $(web php -r 'echo (require "/etc/passbolt/version.php")["passbolt"]["version"];') == 5.19.0 ]]
  [[ $(web curl -sS -o /dev/null -w '%{http_code}' -H "Host: $domain:18479" http://127.0.0.1:8080/) == 403 ]]
}
keys() { web sh -ec 'sha256sum /etc/passbolt/gpg/*.asc /etc/passbolt/jwt/jwt.*'; }

# A disposable client key. Only the public half is sent to Passbolt.
export GNUPGHOME="$fixture/client"
mkdir -m 700 "$GNUPGHOME"
gpg --batch --generate-key <<'GPG'
Key-Type: RSA
Key-Length: 3072
Key-Usage: sign,cert
Subkey-Type: RSA
Subkey-Length: 3072
Subkey-Usage: encrypt
Name-Real: Robin Example
Name-Email: robin@example.org
Expire-Date: 0
%no-protection
%commit
GPG
gpg --batch --armor --export robin@example.org >"$fixture/public.asc"
ready
original=$(keys)
[[ "$(query 'SELECT COUNT(*) FROM users')" == 0 ]]
for phase in install restart; do
  printf '%s\n%s\n' "$password" "$code" | python3 -u .github/tests/passbolt/browser.py "$domain" "$phase" "$fixture"
  [[ "$(query 'SELECT COUNT(*) FROM users')" == 1 ]]
  [[ "$(query "SELECT COUNT(*) FROM users u JOIN roles r ON u.role_id = r.id WHERE u.active = 1 AND r.name = 'admin'")" == 1 ]]
  if [[ "$phase" == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
    ready
    [[ "$(keys)" == "$original" ]]
  fi
done
echo "Verified Passbolt activation, closed setup and key persistence on $(uname -m)"
