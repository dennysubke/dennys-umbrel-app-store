#!/bin/sh
set -eu
umask 027
export PATH="$PWD/node_modules/.bin:$PATH"
export DATABASE_URL="file:$PWD/data/prod.db"
export PUBLIC_DEFAULT_CURRENCY="${DEFAULT_CURRENCY:-EUR}"
export BODY_SIZE_LIMIT=5500000
export HOST=127.0.0.1

# Run the migrations and patches shipped with this image before accepting traffic.
prisma migrate deploy
node --import tsx prisma/seed.ts
node --import tsx prisma/patches/index.ts
if [ ! -f data/.provisioned ]; then
    ENABLE_SIGNUP=true node /umbrel/provision.mjs
    touch data/.provisioned
fi
unset INITIAL_PASSWORD
caddy start --config "$PWD/Caddyfile"
exec node build
