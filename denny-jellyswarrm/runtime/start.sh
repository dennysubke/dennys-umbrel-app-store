#!/bin/sh
set -eu
umask 077
config=data/jellyswarrm.toml
: "${JELLYSWARRM_PASSWORD:?Missing Umbrel administrator password}"

# Version 1.0.0 splits environment keys at each underscore. Seed the
# multi-word settings in TOML so the UI can edit them after installation.
if [ -e data/jellyswarrm.db ] && ! grep -Eq '^session_key[[:space:]]*=[[:space:]]*"[^"]+"' "$config"; then
  echo 'Restore jellyswarrm.toml and jellyswarrm.db together before starting.' >&2
  exit 1
fi
if [ ! -e "$config" ]; then
  case "${UMBREL_APP_HOST:?Missing Umbrel hostname}" in *[!A-Za-z0-9.-]*) exit 1 ;; esac
  case "${UMBREL_APP_PORT:?Missing Umbrel app port}" in *[!0-9]*) exit 1 ;; esac
  cat > "$config.new" <<TOML
public_address = "https://$UMBREL_APP_HOST:$UMBREL_APP_PORT"
server_name = "Jellyswarrm"
auto_create_users_on_login = false
merge_libraries = true
deduplicate_media = true
TOML
  mv "$config.new" "$config"
fi
exec ./jellyswarrm-proxy
