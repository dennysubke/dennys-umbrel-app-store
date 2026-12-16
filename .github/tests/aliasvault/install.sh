#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "AliasVault check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-aliasvault
container=${app}_web_1
fixture="$RUNNER_TEMP/aliasvault"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec aliasvault-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec aliasvault-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])(18481|25251|25587)([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-aliasvault/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install AliasVault'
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
jq -e '.requiresHttps and .port == 18481' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n aliasvault-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

origin="https://$domain:18481"
admin=$(jq -er '.credentials.password | select(length == 64)' "$fixture/details.json")
vault_password=$(openssl rand -hex 25)
web() { host docker exec "$container" "$@"; }
for phase in install restart mail; do
  for attempt in {1..100}; do
    if [[ $(curl -fsS --noproxy '*' --cacert "$fixture/ca.crt" --max-time 4 "$origin/api" 2>/dev/null) == OK ]] &&
       web curl -fsS http://127.0.0.1/admin/user/login -o /dev/null 2>/dev/null; then break; fi
    sleep 2
  done
  [[ $(curl -fsS --noproxy '*' --cacert "$fixture/ca.crt" "$origin/api") == OK ]]
  host docker inspect "$container" | jq -e '.[0] |
    .State.Running and (.HostConfig.Privileged | not) and
    (.NetworkSettings.Networks | keys == ["denny-aliasvault_vault"]) and
    (.HostConfig.PortBindings | keys == ["25/tcp","587/tcp"]) and
    ([.Mounts[] | select(.RW) | .Destination] | sort == ["/certificates","/database","/logs","/secrets"]) and
    all(.Config.Env[]; (startswith("INITIAL_PASSWORD=") | not))' >/dev/null
  if [[ $phase == mail ]]; then
    for attempt in {1..60}; do
      if web sh -ec 'nc -z 127.0.0.1 25 && nc -z 127.0.0.1 587'; then break; fi
      sleep 2
    done
    web sh -ec 'nc -z 127.0.0.1 25 && nc -z 127.0.0.1 587'
  else
    web sh -ec '! nc -z 127.0.0.1 25 && ! nc -z 127.0.0.1 587'
  fi
  fingerprint=$(web sha256sum /secrets/{admin_password_hash,jwt_key,data_protection_cert_pass,postgres_password})
  if [[ $phase == install ]]; then initial=$fingerprint; else [[ $fingerprint == "$initial" ]]; fi
  printf '%s\n%s\n%s\n' "$password" "$admin" "$vault_password" |
    python3 -u .github/tests/aliasvault/browser.py "$domain" "$phase"
  if [[ $phase == install ]]; then
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  elif [[ $phase == restart ]]; then
    # Reserved test names only. The message stays inside the disposable host.
    umbrel apps.setSettings.mutate --appId "$app" --environment \
      '[{"name":"PRIVATE_EMAIL_DOMAINS","value":"alias.example.org"},{"name":"SMTP_ADVERTISED_HOSTNAME","value":"mail.example.org"}]'
  fi
done
echo "Verified AliasVault on $(uname -m)"
