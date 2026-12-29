#!/bin/bash
set -euo pipefail
cd /var/www/aureuserp
export APP_KEY="base64:$(php -r 'echo base64_encode(hash("sha256", getenv("KEY_MATERIAL"), true));')"
unset KEY_MATERIAL
mkdir -p storage/{app/{private,public},framework/{cache/data,sessions,views},logs}
chown -R www-data:www-data storage bootstrap/cache
# Discard the image's cached configuration; use only the external database.
rm -f bootstrap/cache/config.php
if [[ ! -f storage/installed ]]; then
  test -n "${BOOTSTRAP_PASSWORD:?Missing initial password}"
  APP_ENV=local runuser -u www-data -- php /opt/setup.php
fi
unset BOOTSTRAP_PASSWORD
test -f storage/installed
exec /usr/bin/supervisord -n -c /etc/supervisor/supervisord.conf
