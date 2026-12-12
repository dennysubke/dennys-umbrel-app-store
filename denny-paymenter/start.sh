#!/bin/ash
set -eu
cd /app

# Keep the encryption key with the backup. Never print it in the container log.
mkdir -p var storage/app/public storage/framework/cache/data storage/framework/sessions \
  storage/framework/views storage/logs /var/log/supervisord /var/log/nginx
if [ ! -e var/.env ]; then
  (umask 077; php -r 'echo "APP_KEY=base64:", base64_encode(random_bytes(32)), PHP_EOL;' > var/.env.tmp)
  mv var/.env.tmp var/.env
fi
grep -q '^APP_KEY=.' var/.env || { echo "Restore data/var/.env from backup." >&2; exit 1; }
chown root:nginx var var/.env
chmod 750 var
chmod 640 var/.env
ln -sfn /app/var/.env .env
ln -sfn /app/storage/app/public public/storage

# Refresh bundled files from the pinned image and keep third-party additions.
cp -R themes_default/. themes/
cp -R extensions_default/. extensions/
chown -R nginx:nginx storage themes extensions bootstrap/cache
chmod 700 storage
su-exec nginx:nginx php artisan migrate --force --seed --no-interaction
su-exec nginx:nginx php /opt/umbrel/setup.php
unset UMBREL_ADMIN_PASSWORD
su-exec nginx:nginx php artisan view:clear

# Use Paymenter's existing scheduler, queue worker, PHP-FPM and web server.
crond -L /var/log/crond -l 5
exec supervisord -n -c /etc/supervisord.conf
