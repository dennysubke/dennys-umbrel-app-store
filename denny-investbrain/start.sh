#!/bin/sh
set -eu
# Format the per-installation key for Laravel before upstream startup.
# This avoids the fallback that prints a newly generated key to the log.
APP_KEY=$(php -r '$v = getenv("INVESTBRAIN_KEY_HEX"); if (!preg_match("/^[a-f0-9]{64}$/D", $v)) exit(1); echo "base64:", base64_encode(hex2bin($v));')
export APP_KEY
unset INVESTBRAIN_KEY_HEX
exec /bin/sh ./docker/entrypoint.sh
