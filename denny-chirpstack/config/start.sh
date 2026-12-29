#!/bin/sh
set -eu
if [ ! -f /state/initialized ]; then
    printf '%s\n' "$INITIAL_PASSWORD" | chirpstack -c /etc/chirpstack set-password --email admin --password-file /dev/stdin
    touch /state/initialized
fi
unset INITIAL_PASSWORD
exec chirpstack -c /etc/chirpstack
