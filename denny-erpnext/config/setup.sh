#!/usr/bin/env bash
# Run once before starting the long-lived services. Never recreate an existing site.
set -euo pipefail
umask 027
site=erpnext.localhost
revision=sites/.umbrel-revisions
node /usr/local/lib/check-backend.js
printf '%s\n' frappe erpnext > sites/apps.txt
# The image normally relinks this directory in every entrypoint. Do it once,
# before starting the workers, to avoid races and stale bundles on upgrade.
ln -sfnT "$PWD/assets" sites/assets

if [[ ! -e sites/common_site_config.json ]]; then
  printf '{}\n' > sites/common_site_config.json
fi
jq -e --arg url "$PUBLIC_URL" '. + {
  db_host: "db", db_port: 3306,
  redis_cache: "redis://cache:6379", redis_queue: "redis://queue:6379",
  redis_socketio: "redis://queue:6379", socketio_port: 9000,
  webserver_host: "backend", webserver_port: 8000, host_name: $url,
  chromium_path: "/usr/lib/chromium/chromium-headless-shell",
  disable_telemetry: 1
}' sites/common_site_config.json > sites/.common.tmp
mv sites/.common.tmp sites/common_site_config.json

if [[ ! -d sites/$site ]]; then
  # The MariaDB entrypoint owns database creation. Never import the bootstrap
  # schema over existing tables, even if a partial restore lost site_config.json.
  tables=$(MYSQL_PWD="$SITE_PASSWORD" mariadb -h db -u erpnext -N -B erpnext -e 'SHOW TABLES')
  if [[ -n $tables || -e $revision ]]; then
    echo "Missing site directory with existing ERPNext data. Restore a matching snapshot." >&2
    exit 1
  fi
  bench new-site "$site" --no-setup-db --db-name erpnext --db-host db --db-port 3306 \
    --db-password "$SITE_PASSWORD" --admin-password "$ADMIN_PASSWORD" \
    --install-app erpnext --set-default
  bench --site "$site" enable-scheduler
elif [[ ! -s sites/$site/site_config.json ]]; then
  echo "Incomplete ERPNext site. Check your backup before restarting." >&2
  exit 1
elif ! cmp -s app-revisions.json "$revision"; then
  # Resume an interrupted app install only if the framework already works.
  apps=$(bench --site "$site" list-apps)
  if ! grep -Eq '^erpnext[[:space:]]' <<< "$apps"; then
    bench --site "$site" install-app erpnext
  fi
  bench --site "$site" migrate
  if [[ ! -e $revision ]]; then
    bench --site "$site" enable-scheduler
  fi
fi
bench --site "$site" list-apps | grep -E '^erpnext[[:space:]]'
cp app-revisions.json "$revision.tmp"
mv "$revision.tmp" "$revision"
