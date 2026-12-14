#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "Castopod check failed at line %s\n" "$LINENO" >&2' ERR
umask 077
app=denny-castopod
container=${app}_web_1
fixture="$RUNNER_TEMP/castopod"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec castopod-host "$@"; }
umbrel() { timeout --kill-after=5s 750 docker exec castopod-host umbreld client "$@"; }
web() { host docker exec "$container" "$@"; }

if git grep -nE '(^|[^[:alnum:]])8041([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-castopod/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Castopod'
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
jq -e '.requiresHttps and .port == 8041 and .credentials.username == "admin@castopod.invalid"' "$fixture/details.json" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n castopod-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

ready() {
  for attempt in {1..75}; do
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].State.Health.Status == "healthy"' >/dev/null; then
      return
    fi
    if host docker inspect "$container" 2>/dev/null | jq -e '.[0].RestartCount > 3' >/dev/null; then
      echo "Web service stopped repeatedly" >&2
      return 1
    fi
    sleep 2
  done
  return 1
}

ready
host docker inspect "$container" | jq -e '.[0] |
  (.HostConfig.Privileged | not) and (.HostConfig.PortBindings // {} | length == 0) and
  (.NetworkSettings.Networks | keys == ["denny-castopod_backend", "denny-castopod_frontend"])' >/dev/null
for part in db cache; do
  host docker inspect "${app}_${part}_1" | jq -e '.[0] |
    (.HostConfig.PortBindings // {} | length == 0) and
    (.NetworkSettings.Networks | keys == ["denny-castopod_backend"])' >/dev/null
done
host docker network inspect "${app}_backend" | jq -e '.[0].Internal' >/dev/null
[[ $(web uname -m) == "$(uname -m)" ]]
[[ $(web id -u) != 0 ]]
web test -w /app/public/media
# Inspect the service namespace, not the process table of the outer test host.
web sh -ec '
  for p in /proc/[0-9]*/exe; do
    case "$(readlink "$p" || true)" in */supercronic*) exit 0 ;; esac
  done
  echo "supercronic is missing" >&2
  exit 1'
web ffmpeg -loglevel error -f lavfi -i sine=frequency=440:duration=4 -codec:a libmp3lame -b:a 128k -f mp3 pipe:1 > "$fixture/episode.mp3"
check_ui() {
  jq -er '.credentials.password | select(length >= 10)' "$fixture/details.json" |
    python3 .github/tests/castopod/browser.py "$domain" "$1"
}
check_ui create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
ready
check_ui restart
umbrel apps.setSettings.mutate --appId "$app" --environment '[
  {"name":"CASTOPOD_ADMIN_EMAIL","value":"owner@example.org"}
]' >/dev/null
for attempt in {1..60}; do
  if web printenv CASTOPOD_ADMIN_EMAIL 2>/dev/null | grep -Fxq owner@example.org; then break; fi
  sleep 2
done
ready
check_ui email
umbrel apps.setSettings.mutate --appId "$app" --environment '[
  {"name":"CASTOPOD_PUBLIC_HOST","value":"audio.example.org"},
  {"name":"CP_EMAIL_SMTP_HOST","value":"smtp.invalid"},
  {"name":"CP_EMAIL_FROM","value":"test@example.org"},
  {"name":"CP_EMAIL_SMTP_USERNAME","value":"test"},
  {"name":"CP_EMAIL_SMTP_PASSWORD","value":"dummy-credential-for-ci"}
]' >/dev/null
for attempt in {1..60}; do
  if web grep -Fxq 'app.baseURL="https://audio.example.org"' /app/.env 2>/dev/null; then break; fi
  sleep 2
done
ready
web grep -Fxq 'app.baseURL="https://audio.example.org"' /app/.env
web grep -Fxq 'media.baseURL="https://audio.example.org"' /app/.env
host docker logs "$container" > "$fixture/output" 2>&1
if grep -Eiq 'database.default.password|analytics.salt=|cache.redis.password|dummy-credential-for-ci' "$fixture/output"; then
  echo 'Unexpected credentials in startup log' >&2
  exit 1
fi
echo "Verified Castopod on $(uname -m)"
