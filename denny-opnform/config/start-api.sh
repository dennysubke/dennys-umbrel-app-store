#!/bin/sh
set -eu
umask 077

# The upstream entrypoint recursively changes ownership and mode on every boot.
# Keep the entire data tree private to the same unprivileged user in all roles.
mkdir -p storage/app/public storage/framework/cache/data storage/framework/sessions \
  storage/framework/views storage/logs
php artisan migrate --force
# This also creates the local instance ID. Sending telemetry is disabled.
php artisan telemetry:initialize-instance

if [ ! -e storage/oauth-private.key ] && [ ! -e storage/oauth-public.key ]; then
  php artisan passport:keys
fi
if [ ! -s storage/oauth-private.key ] || [ ! -s storage/oauth-public.key ]; then
  echo 'Incomplete Passport key pair. Restore both keys from the same backup.' >&2
  exit 1
fi
chmod 600 storage/oauth-private.key storage/oauth-public.key
php artisan optimize
exec php-fpm -d memory_limit=512M -d max_execution_time=600 \
  -d upload_max_filesize=55M -d post_max_size=64M
