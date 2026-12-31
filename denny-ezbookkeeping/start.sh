#!/bin/sh
set -eu
umask 077
conf=/tmp/local.ini
found=no
while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in
    'map_provider = openstreetmap') line='map_provider ='; found=yes ;;
    'enable_forget_password = true') line='enable_forget_password = false' ;;
  esac
  printf '%s\n' "$line"
done </ezbookkeeping/conf/ezbookkeeping.ini >"$conf"
[ "$found" = yes ]
export EBK_CONF_PATH="$conf"
exec /docker-entrypoint.sh
