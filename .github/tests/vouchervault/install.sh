#!/usr/bin/env bash
set -Eeuo pipefail
trap 'printf "vouchervault check failed at line %s (caller %s)\n" "$LINENO" "${BASH_LINENO[0]:-main}" >&2' ERR
umask 077
app=denny-vouchervault
fixture="$RUNNER_TEMP/vouchervault"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec vouchervault-host "$@"; }
umbrel() { timeout --kill-after=5s 540 docker exec vouchervault-host umbreld client "$@"; }

if git grep -nE '(^|[^[:alnum:]])28384([^[:alnum:]]|$)' -- 'denny-*/umbrel-app.yml' 'denny-*/docker-compose.yml' 'denny-*/exports.sh' ':!denny-vouchervault/*'; then
  echo 'Port already referenced by another package' >&2
  exit 1
fi

cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install VoucherVault'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
# A slow or failed boot must be detected before account creation. While the
# host is still empty, retry the Umbrel daemon once. Never reset an app test.
wait_for_umbrel() {
  local deadline=$((SECONDS + 100))
  while (( SECONDS < deadline )); do
    if [[ -s $fixture/url ]] && curl -sS --max-time 3 -o /dev/null http://127.0.0.1/ 2>/dev/null &&
       timeout 12 docker exec vouchervault-host umbreld client user.exists.query >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}
if ! wait_for_umbrel; then
  echo 'The empty test host is still unavailable. Restarting its Umbrel service.'
  host systemctl is-active docker umbrel || true
  host systemctl reset-failed umbrel || true
  host systemctl restart --no-block umbrel
  if ! wait_for_umbrel; then
    host systemctl --failed --no-pager || true
    host journalctl -u umbrel --no-pager -p warning -n 25 || true
    echo 'Umbrel did not start. No application was installed.' >&2
    exit 1
  fi
fi
password=$(openssl rand -hex 18)
echo "::add-mask::$password"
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
  grep -Eiv 'password|secret|token|key|authorization' "$fixture/install.log" |
    tail -40 | sed -E 's/[a-zA-Z0-9_-]{24,}/[redacted]/g' >&2 || true
  if [[ $status != 1 || $attempt == 3 ]] ||
     ! grep -Eiq 'https://(ghcr\.io|registry-1\.docker\.io|auth\.docker\.io)/.*(Client\.Timeout|TLS handshake timeout|i/o timeout|connection reset by peer|context deadline exceeded)' "$fixture/install.log"; then
    exit "$status"
  fi
  echo 'Registry download interrupted. Retrying after a short delay.'
  sleep "$((attempt * 15))"
done
echo "Umbrel installed $app"
details=$(umbrel apps.details.query --appId "$app")
jq -e '.requiresHttps and .port == 28384' <<< "$details" >/dev/null

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export NODE_EXTRA_CA_CERTS="$fixture/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then
  certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password
fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n vouchervault-umbrel-ci -i "$NODE_EXTRA_CA_CERTS"

case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) exit 1 ;;
esac
web=${app}_web_1
redis=${app}_redis_1
initial=$(umbrel apps.list.query | jq -er --arg app "$app" '.[] | select(.id == $app and .credentials.defaultUsername == "admin") | .credentials.defaultPassword | select(length >= 16)')
changed=$(openssl rand -hex 21)
echo "::add-mask::$initial"
echo "::add-mask::$changed"

check_app() {
  local image
  for attempt in {1..60}; do
    if host docker inspect "$web" "$redis" 2>/dev/null |
      jq -e 'length == 2 and all(.[]; .State.Health.Status == "healthy")' >/dev/null; then break; fi
    sleep 2
  done
  host docker inspect "$web" "$redis" | jq -e 'length == 2 and all(.[];
    .State.Health.Status == "healthy" and (.HostConfig.Privileged | not) and
    (.HostConfig.PortBindings // {} | length == 0) and
    (.HostConfig.CapDrop | index("ALL") != null or index("CAP_ALL") != null) and
    all(.Mounts[]; .Destination != "/var/run/docker.sock")) and
    (.[0].NetworkSettings.Networks | keys == ["denny-vouchervault_frontend","denny-vouchervault_queue"]) and
    (.[1].NetworkSettings.Networks | keys == ["denny-vouchervault_queue"])' >/dev/null
  for service in "$web" "$redis"; do
    image=$(host docker inspect -f '{{.Image}}' "$service")
    test "$(host docker image inspect -f '{{.Architecture}}' "$image")" = "$arch"
  done
  test "$(host docker exec "$web" id -u)" = 33
  test "$(host docker exec "$web" stat -c %u:%a database)" = 33:700
  host docker exec "$web" sh -ec 'test -s database/db.sqlite3 && test -z "${INITIAL_PASSWORD:-}"'
  host docker exec "$redis" redis-cli ping | grep -qx PONG
  host docker exec "$web" python manage.py shell -c '
from django_celery_beat.models import PeriodicTask
from django.contrib.auth import get_user_model
from myproject.celery import app
assert get_user_model().objects.filter(is_superuser=True).count() == 1
assert PeriodicTask.objects.filter(task="myapp.tasks.run_expiration_check", enabled=True).count() == 1
assert app.control.ping(timeout=6), "Celery did not reply"
'
  if host docker logs "$web" 2>&1 | grep -Ei 'Traceback|\[FAIL\]|\[>\] password:|DisallowedHost|OperationalError' >/dev/null; then
    echo "VoucherVault reported a startup or request error" >&2
    return 1
  fi
}
browser() {
  printf '%s\n' "$password" "$initial" "$changed" | python3 -u .github/tests/vouchervault/browser.py "$domain" "$1"
}

check_app
browser create
umbrel apps.setSettings.mutate --appId "$app" --environment '[{"name":"EXPIRY_THRESHOLD_DAYS","value":"60"}]' >/dev/null
for attempt in {1..60}; do
  if [[ $(host docker exec "$web" printenv EXPIRY_THRESHOLD_DAYS 2>/dev/null || true) == 60 ]]; then break; fi
  sleep 2
done
check_app
test "$(host docker exec "$web" printenv EXPIRY_THRESHOLD_DAYS)" = 60
umbrel apps.stop.mutate --appId "$app" >/dev/null
umbrel apps.start.mutate --appId "$app" >/dev/null
check_app
test "$(host docker exec "$web" printenv EXPIRY_THRESHOLD_DAYS)" = 60
browser reopen
echo "Verified $arch install, protected login, QR card, purchase, download, password change, reminders and restart"
