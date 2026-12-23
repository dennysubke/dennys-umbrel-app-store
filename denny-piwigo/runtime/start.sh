#!/bin/sh
set -eu
umask 027
cd /var/www/html/piwigo
src=/var/www/source/piwigo
# The upstream entrypoint needs root to chown the library and change ACLs.
# The same release is available to UID 1000 in the image.
if ! cmp -s "$src/include/constants.php" include/constants.php || [ -e .copying ]; then
  touch .copying
  cp -R "$src"/. .
  rm .copying
fi

if [ -d /photos ] && [ ! -e galleries/Library ]; then
  ln -s /photos galleries/Library
elif [ ! -d /photos ] && [ "$(readlink galleries/Library || true)" = /photos ]; then
  rm galleries/Library
fi

php"${PHP_VERSION}" /opt/umbrel/setup.php
unset INITIAL_PASSWORD DATABASE_PASSWORD

# Run both daemons unprivileged. Let Docker restart the service if either exits.
php-fpm"${PHP_VERSION}" -F -y /opt/umbrel/php-fpm.conf -d "date.timezone=$TZ" &
fpm=$!
nginx -e /dev/stderr -c /opt/umbrel/nginx.conf -g 'daemon off;' &
http=$!
shutdown() {
  kill -QUIT "$http" "$fpm" 2>/dev/null || true
  wait "$http" "$fpm" 2>/dev/null || true
}
trap 'shutdown; exit 0' TERM INT
wait -n || true
shutdown
exit 1
