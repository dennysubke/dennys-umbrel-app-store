#!/bin/sh
set -eu
umask 077
dir="${BISQ_DATA_DIR:-/config/Bisq}"
mkdir -p "$dir"
exec /opt/bisq/bin/Bisq --appDataDir="$dir" "$@"
