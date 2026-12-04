#!/bin/sh
set -eu
umask 077

# Kanzo checks the browser's Host and Origin itself, including across HTTPS.
# Keep these machine-specific settings in step with Umbrel's current addresses.
config=$(mktemp "$KANZO_HOME/.umbrel-config.XXXXXX")
trap 'rm -f "$config"' EXIT
{
  printf 'port = 8925\nlisten = "0.0.0.0"\nmcp_http = true\nhosts = [\n'
  for name in localhost "${KANZO_LAN_HOST:-}" "${KANZO_ONION_HOST:-}" "${KANZO_EXTRA_HOST:-}"; do
    case "$name" in
      ''|not-enabled.onion|notyetset.onion) continue ;;
      *[!A-Za-z0-9.:-]*) echo 'Expected a hostname or IP address without a scheme, port or path.' >&2; exit 1 ;;
    esac
    printf '  "%s",\n' "$name"
  done
  printf ']\n'
} > "$config"
mv "$config" "$KANZO_HOME/config.toml"
exec kanzo --no-open
