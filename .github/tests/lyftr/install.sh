#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Lyftr check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-lyftr
fixture="$RUNNER_TEMP/lyftr"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec lyftr-host "$@"; }
umbrel() { timeout --kill-after=5s 1200 docker exec lyftr-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])13040([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-lyftr/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Lyftr'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..200}; do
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
  tail -60 "$fixture/install.log" >&2
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 13040' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n lyftr-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

invite=$(jq -er '.credentials.password | select(length >= 16)' "$fixture/details.json")
echo "::add-mask::$invite"
api="${app}_api_1"
web="${app}_web_1"

ready() {
  local container="$1"
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null |
      jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return 0
    fi
    sleep 2
  done
  echo "Timed out waiting for $container" >&2
  return 1
}

for phase in install restart; do
  for container in "$api" "$web"; do
    ready "$container"
    [[ $(host docker exec "$container" uname -m) == "$(uname -m)" ]]
    host docker inspect "$container" | jq -e '.[0] |
      .Config.User == "1000:1000" and .HostConfig.ReadonlyRootfs and
      (.HostConfig.Privileged | not) and (.HostConfig.CapDrop | index("ALL") != null) and
      (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | keys == ["denny-lyftr_lyftr"]) and
      all(.Mounts[]; .Destination != "/var/run/docker.sock")' >/dev/null
  done
  host docker exec "$api" sh -ec '
    test -s /app/data/lyftr.db && test -w /app/data
    test "$DEMO_MODE" = false && test "${#JWT_SECRET}" -ge 32
    test "$JWT_SECRET" != "$INVITE_CODE"
  '
  # The independent web health check can succeed before DNS has resolved the API.
  for attempt in {1..40}; do
    if curl --silent --fail --cacert "$NODE_EXTRA_CA_CERTS" "https://$domain:13040/api/v1/info" |
       jq -e '.data.name == "lyftr"' >/dev/null; then break; fi
    sleep 2
  done
  printf '%s' "$invite" | python3 -u .github/tests/lyftr/browser.py "$domain" "$phase" "$fixture"
  if [[ $phase == install ]]; then
    umbrel apps.setSettings.mutate --appId "$app" \
      --environment '[{"name":"REGISTRATION","value":"closed"}]' >/dev/null
    for attempt in {1..90}; do
      if [[ $(host docker exec "$api" printenv REGISTRATION 2>/dev/null || true) == closed ]]; then break; fi
      sleep 2
    done
    [[ $(host docker exec "$api" printenv REGISTRATION) == closed ]]
    ready "$api"
    ready "$web"
    umbrel apps.stop.mutate --appId "$app"
    umbrel apps.start.mutate --appId "$app"
  else
    [[ $(host docker exec "$api" printenv REGISTRATION) == closed ]]
  fi
done
echo "Verified Lyftr on $(uname -m)"
