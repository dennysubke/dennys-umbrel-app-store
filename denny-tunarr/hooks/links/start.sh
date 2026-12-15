#!/bin/sh
set -eu
umask 077
: "${PLAYER_SECRET:?Missing player key}" "${PLAYER_ROUTE:?Missing player route}"
revision=$(printf '%s' "$PLAYER_SECRET:${PLAYER_LINK_VERSION:-1}" | sha256sum | cut -c1-32)
case "$PLAYER_ROUTE$revision" in *[!0-9a-f]*) exit 1 ;; esac
[ "${#revision}" = 32 ] && [ "${#PLAYER_ROUTE}" = 32 ] || exit 1
# Only hex strings enter the configuration. The version itself is never interpolated.
sed "s|__PLAYER_PATH__|/iptv/$PLAYER_ROUTE/$revision|g" /opt/links/nginx.conf > /tmp/nginx.conf
unset PLAYER_SECRET PLAYER_ROUTE
exec nginx -g 'daemon off;' -c /tmp/nginx.conf
