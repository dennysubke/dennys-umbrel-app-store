#!/bin/sh
set -eu
cd /var/www/html
: "${FIRST_ADMIN:?initial credential missing}"
run() { sudo -E -u www-data php bin/console "$@"; }
if [ ! -e var/db/app.db ]; then
    touch var/db/.initializing
fi
if ! run doctrine:migrations:migrate --no-interaction >/dev/null 2>&1; then
    echo 'Database migration failed' >&2
    exit 1
fi
if [ -f var/db/.initializing ]; then
    if ! printf 'yes\n%s\n%s\n' "$FIRST_ADMIN" "$FIRST_ADMIN" | run partdb:users:set-password admin --no-need-pw-change >/dev/null 2>&1; then
        echo 'Admin initialization failed' >&2
        exit 1
    fi
    sudo -E -u www-data php -r '
        $db=new PDO("sqlite:var/db/app.db");
        $q=$db->prepare("UPDATE users SET group_id=NULL, permissions_data=? WHERE id=1 AND name=?");
        $q->execute(["[]","anonymous"]);
        if ($q->rowCount()!==1) exit(1);'
    rm var/db/.initializing
fi
unset FIRST_ADMIN
exec /usr/local/bin/apache2-foreground
