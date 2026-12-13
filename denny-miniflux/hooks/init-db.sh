#!/bin/sh
set -eu
# The PostgreSQL entrypoint only runs this script for a new cluster.
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password MINIFLUX_DB_PASSWORD
CREATE ROLE miniflux LOGIN PASSWORD :'app_password';
ALTER DATABASE miniflux OWNER TO miniflux;
SQL
touch /setup/pending
