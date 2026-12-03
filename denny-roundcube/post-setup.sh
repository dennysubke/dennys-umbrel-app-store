#!/bin/sh
set -eu

# The upstream entrypoint initializes SQLite as root. Apache writes as www-data.
chown www-data:www-data /var/roundcube/db/sqlite.db
chmod 0600 /var/roundcube/db/sqlite.db
chmod 0700 /var/roundcube/db
ln -sfn /opt/umbrel-roundcube/setup /var/www/html/plugins/umbrel_setup
