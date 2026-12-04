#!/bin/sh
set -eu
cd /opt/flarum

# The image embeds this origin in its generated PHP configuration.
php -r '
    $url = getenv("FLARUM_BASE_URL");
    if (!preg_match("~\\Ahttps?://(?:[a-z0-9.-]+|\\[[0-9a-f:]+\\])(?::[0-9]{1,5})?\\z~i", $url) || !parse_url($url, PHP_URL_HOST)) {
        fwrite(STDERR, "FLARUM_BASE_URL must be an HTTP(S) origin with an optional port.\n");
        exit(1);
    }
'

# Provision the administrator before the image's installer or web server can run.
tables=$(MYSQL_PWD="$DB_PASSWORD" mariadb -h "$DB_HOST" -P "${DB_PORT:-3306}" -u "$DB_USER" -Nse 'SHOW TABLES' "$DB_NAME")
if [ -n "$tables" ]; then exit 0; fi
: "${UMBREL_ADMIN_PASSWORD:?Umbrel app password is required for first installation}"
umask 077
config=$(mktemp)
trap 'rm -f "$config"' EXIT
jq -n '{baseUrl: env.FLARUM_BASE_URL,
  databaseConfiguration: {driver: "mariadb", host: env.DB_HOST, port: ((env.DB_PORT // "3306")|tonumber), database: env.DB_NAME, username: env.DB_USER, password: env.DB_PASSWORD, prefix: "flarum_"},
  adminUser: {username: "admin", password: env.UMBREL_ADMIN_PASSWORD, email: "admin@flarum.invalid"},
  settings: {forum_title: "Flarum"}}' > "$config"
# Flarum also writes files that nginx must be able to read.
umask 022
php flarum install --file="$config" --no-interaction
