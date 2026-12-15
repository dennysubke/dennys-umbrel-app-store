#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "OpenAthlete check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-openathlete
container=${app}_web_1
fixture="$RUNNER_TEMP/openathlete"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec openathlete-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec openathlete-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])18286([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-openathlete/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install OpenAthlete'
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
umbrel apps.details.query --appId "$app" > "$fixture/details.json"
jq -e '.requiresHttps and .port == 18286' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n openathlete-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..100}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    sleep 2
  done
  return 1
}

ready
for service in postgres redis api web; do
  name="${app}_${service}_1"
  host docker inspect "$name" | jq -e '.[0] |
    (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
    .State.Health.Status == "healthy" and
    (.NetworkSettings.Networks | keys | all(startswith("denny-openathlete_")))' >/dev/null
  [[ $(host docker exec "$name" uname -m) == "$(uname -m)" ]]
done
host docker exec "${app}_postgres_1" psql -U postgres -d openathlete -Atc \
  "SELECT extname FROM pg_extension WHERE extname='vector'" | grep -qx vector
host docker exec "${app}_postgres_1" psql -U postgres -d openathlete -Atc \
  "SELECT rolsuper FROM pg_roles WHERE rolname='openathlete'" | grep -qx f
host docker exec "${app}_redis_1" redis-cli ping | grep -qx PONG
host docker exec -u 1001 "${app}_api_1" test -w /tmp/openathlete-migration
python3 .github/tests/openathlete/browser.py "$domain" install "$fixture"
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
python3 .github/tests/openathlete/browser.py "$domain" restart "$fixture"
echo "Verified OpenAthlete registration, calendar, GPX, sign-in and restart on $(uname -m)"
