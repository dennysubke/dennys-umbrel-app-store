#!/usr/bin/env bash
set -euo pipefail
umask 077
app=denny-dolibarr
state="$RUNNER_TEMP/dolibarr"
fixture="$state/store"
repo="$fixture/repositories/umbrel-apps.git"
mkdir -p "$repo"

host() { docker exec dolibarr-host "$@"; }
umbrel() { host umbreld client "$@"; }
for attempt in $(seq 1 90); do
  if umbrel user.exists.query >/dev/null 2>&1; then break; fi
  sleep 2
done
umbrel user.register.mutate --name Dolibarr --password disposable-dolibarr-host >/dev/null
cp -r "$app" umbrel-app-store.yml "$repo/"
git -C "$repo" init -q --initial-branch=main
git -C "$repo" add .
git -C "$repo" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Install Dolibarr'
npm install --prefix "$fixture" --ignore-scripts --no-audit --no-fund node-git-server@1.0.0
node .github/tests/putzonaut/umbrel-git-server.cjs "$fixture" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
for attempt in $(seq 1 30); do
  [[ -s "$fixture/url" ]] && break
  sleep 1
done
umbrel appStore.addRepository.mutate --url "$(cat "$fixture/url")" >/dev/null
umbrel apps.install.mutate --appId "$app"
umbrel apps.list.query | jq -e --arg app "$app" '.[] | select(.id == $app and .port == 8852 and .requiresHttps) | .credentials | select(.defaultUsername == "admin" and (.defaultPassword | length) > 0)' > "$state/credentials.json"

domain=$(host busctl call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn | cut -d '"' -f2)
[[ $domain =~ ^[A-Za-z0-9.-]+\.local$ ]]
printf '127.0.0.1 %s\n' "$domain" | sudo tee -a /etc/hosts >/dev/null
export DOLIBARR_ORIGIN="https://$domain:8852"
export NODE_EXTRA_CA_CERTS="$state/ca.crt"
umbrel lanIngress.getCertificateStatus.query | jq -er .caCertificate > "$NODE_EXTRA_CA_CERTS"
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n dolibarr-ci -i "$NODE_EXTRA_CA_CERTS"

wait_ready() {
  for attempt in $(seq 1 150); do
    if curl --noproxy '*' -fsSL --cacert "$NODE_EXTRA_CA_CERTS" --max-time 5 "$DOLIBARR_ORIGIN/" -o "$state/login.html" 2>/dev/null &&
       grep -q 'id="username"' "$state/login.html"; then return; fi
    sleep 3
  done
  return 1
}
wait_ready
# Configure only the disposable test company and enable its CRM module.
docker exec -i dolibarr-host docker exec -i -u www-data denny-dolibarr_web_1 php <<'PHP'
<?php
require '/var/www/html/master.inc.php';
require_once DOL_DOCUMENT_ROOT.'/core/lib/admin.lib.php';
dolibarr_set_const($db, 'MAIN_INFO_SOCIETE_NOM', 'Umbrel Test Company', 'chaine', 0, '', 1);
require_once DOL_DOCUMENT_ROOT.'/core/class/ccountry.class.php';
$country = new Ccountry($db);
if ($country->fetch(0, 'DE') <= 0) { throw new RuntimeException('Country not found'); }
dolibarr_set_const($db, 'MAIN_INFO_SOCIETE_COUNTRY', $country->id.':DE:Germany', 'chaine', 0, '', 1);
$result = activateModule('modSociete');
if ($result['errors']) { throw new RuntimeException(implode(', ', $result['errors'])); }
PHP
host docker exec -u www-data denny-dolibarr_web_1 sh -ec 'test -r /var/www/documents/install.lock && test -w /var/www/html/custom && php /var/www/scripts/cron/cron_run_jobs.php "$DOLI_CRON_KEY" firstadmin >/dev/null'
python3 .github/tests/dolibarr/customer.py create
umbrel apps.stop.mutate --appId "$app"
umbrel apps.start.mutate --appId "$app"
wait_ready
python3 .github/tests/dolibarr/customer.py reopen
