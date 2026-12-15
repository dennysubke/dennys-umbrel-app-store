#!/bin/bash
set -Eeuo pipefail
major=$(postgres --version | awk '{print $3}' | cut -d. -f1)
if [[ -f "$PGDATA/PG_VERSION" && $(cat "$PGDATA/PG_VERSION") != "$major" ]]; then
  echo "Refusing to start a different PostgreSQL major" >&2
  exit 1
fi
if [[ -f "$PGDATA/.umbrel-rotate" ]]; then
  # Only the copied PG15 installation can reach this path. Use a private
  # Unix socket to rotate the old shared credentials in a single transaction.
  [[ $(cat "$PGDATA/PG_VERSION") == 15 ]] || exit 1
  chown -R postgres:postgres "$PGDATA" /etc/postgresql-custom
  socket=$(mktemp -d)
  printf 'local all supabase_admin trust\n' > "$socket/pg_hba.conf"
  chown -R postgres:postgres "$socket"
  gosu postgres pg_ctl -D "$PGDATA" -o "-c config_file=/etc/postgresql/postgresql.conf -c listen_addresses='' -c unix_socket_directories=$socket -c hba_file=$socket/pg_hba.conf -c log_statement=none -c log_min_error_statement=panic" -w start
  trap 'gosu postgres pg_ctl -D "$PGDATA" -m fast -w stop' EXIT
  psql -X -q -w -U supabase_admin -h "$socket" -d postgres -v ON_ERROR_STOP=1 <<'SQL'
\getenv pass POSTGRES_PASSWORD
BEGIN;
ALTER ROLE postgres PASSWORD :'pass';
ALTER ROLE supabase_admin PASSWORD :'pass';
ALTER ROLE authenticator PASSWORD :'pass';
ALTER ROLE pgbouncer PASSWORD :'pass';
ALTER ROLE supabase_auth_admin PASSWORD :'pass';
ALTER ROLE supabase_functions_admin PASSWORD :'pass';
ALTER ROLE supabase_storage_admin PASSWORD :'pass';
ALTER DATABASE postgres RESET "app.settings.jwt_secret";
COMMIT;
SQL
  gosu postgres pg_ctl -D "$PGDATA" -m fast -w stop
  trap - EXIT
  rm "$PGDATA/.umbrel-rotate"
fi
exec docker-entrypoint.sh "$@"
