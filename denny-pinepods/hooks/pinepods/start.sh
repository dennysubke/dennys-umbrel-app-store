#!/bin/sh
set -eu
origin=${PINEPODS_PUBLIC_URL:-${PINEPODS_LAN_URL:?Missing Umbrel LAN address}}
origin=${origin%/}
if ! printf '%s\n' "$origin" | grep -Eq '^https://([a-zA-Z0-9.-]+|\[[0-9a-fA-F:]+\])(:[0-9]{1,5})?$'; then
  echo 'PINEPODS_PUBLIC_URL must be an HTTPS origin, for example https://podcasts.example.org' >&2
  exit 1
fi
export SERVER_URL="$origin" PINEPODS_PUBLIC_URL="$origin"
export HOSTNAME="${origin#https://}" PROXY_PROTOCOL=https REVERSE_PROXY=True
case "$HOSTNAME" in
  *]) export PINEPODS_PORT=443 ;;
  *:*) export PINEPODS_PORT="${HOSTNAME##*:}" ;;
  *) export PINEPODS_PORT=443 ;;
esac

# Local episodes use PinePods' authenticated stream handler. Only generated covers
# need the static local-media route. Keep the mounted source files off that route.
awk '
  /^[[:space:]]*listen 8040;/ {
    print
    print "        location ^~ /api/local-media/library/ { return 404; }"
    found = 1
    next
  }
  { print }
  END { if (!found) exit 1 }
' /pinepods/startup/nginx.conf > /etc/nginx/nginx.conf
exec /bin/bash /startup.sh
