#!/bin/sh
set -eu
# Apply the upstream runtime substitutions without writing into the image.
set -- /usr/share/nginx/html/assets/projectEnvVariables*.js
[ "$#" -eq 1 ] && [ -f "$1" ] || exit 1
envsubst < "$1" > /tmp/projectEnvVariables.js
exec nginx -c /etc/budget.conf -g 'daemon off;'
