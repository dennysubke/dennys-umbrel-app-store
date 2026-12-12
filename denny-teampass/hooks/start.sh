#!/bin/sh
set -eu
cd /var/www/html

# The PHP base image can leave /var/www/html writable by every account.
# Keep the project root under root control and restrict the additional mounts.
chown root:root .
chmod 0755 .
chown -R nginx:nginx storage/logs storage/onthefly storage/recovery public/assets/avatars
chmod 0750 storage/logs storage/onthefly public/assets/avatars
chmod 0700 storage/recovery
# Restrict image-supplied runtime directories and any placeholder files.
for dir in app/websocket/logs app/includes/libraries/csrfp/log; do
    if [ -d "$dir" ]; then chmod -R o-rwx "$dir"; fi
done

# Umbrel terminates TLS. Do not infer the scheme from client-supplied headers.
# Keep FastCGI on loopback even if the PHP base image overrides www.conf.
host=${TEAMPASS_URL#https://}
case "$host" in
    ""|*[!A-Za-z0-9.:-]*) echo "Invalid Umbrel hostname or port" >&2; exit 1 ;;
esac
params=/etc/nginx/fastcgi_params
sed -i -E '/^fastcgi_param[[:space:]]+(HTTPS|HTTP_HOST|SERVER_PORT|REQUEST_SCHEME)[[:space:]]/d' "$params"
printf '\nfastcgi_param HTTPS on;\nfastcgi_param HTTP_HOST %s;\nfastcgi_param SERVER_PORT %s;\nfastcgi_param REQUEST_SCHEME https;\n' \
    "$host" "${host##*:}" >> "$params"
printf '[www]\nlisten = 127.0.0.1:9000\n' > /usr/local/etc/php-fpm.d/zzzz-umbrel.conf
ini=/usr/local/etc/php/conf.d/zz-umbrel.ini
echo 'session.cookie_secure = 1' > "$ini"

if [ -f storage/config/settings.php ]; then
    # read-db-version uses the persisted master key and encrypted DB settings.
    if [ ! -s storage/config/csrfp.config.php ] || [ -z "$(php app/scripts/read-db-version.php)" ]; then
        echo "TeamPass state is incomplete or unreadable. Restore the matching configuration, keys and database." >&2
        exit 1
    fi
    unset DB_PASSWORD
else
    # Never present a fresh wizard over an existing vault with lost settings.
    php /opt/umbrel/check-empty.php
    chmod -R o-rwx storage secrets
    cat >> "$ini" <<'INI'
[PATH=/var/www/html/public/install]
auto_prepend_file = /opt/umbrel/installer.php
INI
fi

# Supervisor starts each child with its own umask.
supervisor=/etc/supervisor/supervisord.conf
sed -i '/^umask=/d; /^\[program:php-fpm\]$/a umask=027' "$supervisor"
exec /usr/bin/supervisord -m 027 -c "$supervisor"
