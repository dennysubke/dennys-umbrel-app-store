#!/bin/sh
set -eu
umask 077

# Both services must use the same administrator-selected Home Assistant origin.
HASS_URL=${HASS_URL:-$LOCAL_HA_URL}
export HASS_URL=${HASS_URL%/}
case "$HASS_URL" in
  *[!A-Za-z0-9.:/-]*) echo 'Invalid Home Assistant address' >&2; exit 1 ;;
esac
if ! printf '%s\n' "$HASS_URL" | grep -Eq '^https?://[A-Za-z0-9][A-Za-z0-9.-]*(:[0-9]{1,5})?$'; then
  echo 'Use a Home Assistant origin such as https://ha.example.org without a path or credentials' >&2
  exit 1
fi

case "$1" in
  web) exec node dist/server.cjs ;;
  gateway)
    envsubst '$HASS_URL $HAD_ORIGIN' < /etc/had/nginx.conf.in > /tmp/nginx.conf
    exec nginx -c /tmp/nginx.conf -g 'daemon off;'
    ;;
  *) exit 1 ;;
esac
