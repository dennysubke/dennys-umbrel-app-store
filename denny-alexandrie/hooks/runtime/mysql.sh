#!/bin/bash
set -euo pipefail

# MySQL only applies MYSQL_* passwords when creating a database. The retired
# 8.11.0 package used fixed credentials. Reconcile existing accounts at startup
# using mysqld's local init file, without reading or retaining the old secrets.
if [[ -d /var/lib/mysql/mysql ]]; then
  [[ $MYSQL_PASSWORD =~ ^[a-fA-F0-9]+$ && $MYSQL_ROOT_PASSWORD =~ ^[a-fA-F0-9]+$ ]]
  init_file=/tmp/alexandrie-credentials.sql
  install -m 0600 -o mysql -g mysql /dev/null "$init_file"
  cat > "$init_file" <<SQL
ALTER USER IF EXISTS 'alexandrie'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}';
ALTER USER IF EXISTS 'root'@'localhost' IDENTIFIED BY '${MYSQL_ROOT_PASSWORD}';
ALTER USER IF EXISTS 'root'@'%' IDENTIFIED BY '${MYSQL_ROOT_PASSWORD}';
SQL
  set -- "$@" "--init-file=$init_file"
fi
exec docker-entrypoint.sh mysqld "$@"
