#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-paymenter
export PAYMENTER_TEST_STATE="$RUNNER_TEMP/paymenter"
fixture="$PAYMENTER_TEST_STATE/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"
host() { docker exec paymenter-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in {1..90}; do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Paymenter --password disposable-paymenter-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Paymenter'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in {1..30}; do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8956 and .requiresHttps) | .credentials | select(.defaultUsername == "admin@paymenter.local" and (.defaultPassword | length >= 8))' > "$PAYMENTER_TEST_STATE/credentials.json"
domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export PAYMENTER_ORIGIN="https://$domain:8956"
ca="$PAYMENTER_TEST_STATE/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$ca"
export NODE_EXTRA_CA_CERTS="$ca"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n paymenter-umbrel-ci -i "$ca"

web() { host docker exec denny-paymenter_web_1 "$@"; }
check_stack() {
  local part attempt
  for attempt in {1..100}; do
    if curl --noproxy '*' -fsS --max-time 8 --cacert "$ca" -o /dev/null "$PAYMENTER_ORIGIN/login" 2>/dev/null; then
      break
    fi
    sleep 3
  done
  curl --noproxy '*' -fsS --max-time 8 --cacert "$ca" -o /dev/null "$PAYMENTER_ORIGIN/login"
  for part in db redis web; do
    host docker inspect "denny-paymenter_${part}_1" | jq -e '.[0] |
      .State.Running and (.HostConfig.Privileged == false) and
      (.HostConfig.PortBindings // {} | length == 0) and
      (.NetworkSettings.Networks | keys | all(startswith("denny-paymenter_")))' >/dev/null
  done
  host docker exec denny-paymenter_redis_1 redis-cli ping | grep -qx PONG
  web sh -ec 'pgrep crond >/dev/null && grep -q "schedule:run" /var/spool/cron/crontabs/root'
  web su-exec nginx:nginx php artisan schedule:run
  web su-exec nginx:nginx php -r '
    require "vendor/autoload.php";
    $app = require "bootstrap/app.php";
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
    if (App\Models\User::count() !== 1 || App\Models\CustomProperty::count() !== 8 ||
        config("app.url") !== getenv("APP_URL") || !config("settings.registration_disabled") ||
        !is_writable("storage/app/public") || !is_readable(".env")) exit(1);
  '
}

check_stack
python3 .github/tests/paymenter/browser.py install
web supervisorctl status queue-worker | grep -q RUNNING
key_hash=$(web sha256sum /app/var/.env)
web su-exec nginx:nginx sh -ec 'echo persisted > /app/storage/app/check.txt'
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
check_stack
[[ "$(web sha256sum /app/var/.env)" == "$key_hash" ]]
web grep -qx persisted /app/storage/app/check.txt
python3 .github/tests/paymenter/browser.py restart
