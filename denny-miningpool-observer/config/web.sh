#!/usr/bin/env bash
set -euo pipefail
umask 077
export CONFIG_FILE=/tmp/web.toml
cat > "$CONFIG_FILE" <<TOML
database_url = "postgresql://dashboard:${PGPASSWORD}@db:5432/observations"
address = "0.0.0.0:8080"
www_dir_path = "/app/www"
log_level = "warn"
debug_pages = false
[site]
base_url = ""
title = "miningpool.observer"
footer = "<p class='my-3'>Local observations on Umbrel<br>Comparisons begin with the next block your node sees.</p>"
TOML
# The upstream web server needs a migrated database with a node_info row.
# Show a useful page even if Bitcoin Node is still synchronizing.
perl /config/wait.pl
unset PGPASSWORD
exec /app/web
