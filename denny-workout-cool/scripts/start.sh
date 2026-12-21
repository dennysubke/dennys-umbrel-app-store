#!/bin/sh
set -eu
cd /app
# The official image already ships the matching Prisma client. Apply migrations
# before importing the catalog, and do not start a broken or empty installation.
./node_modules/.bin/prisma migrate deploy
node umbrel/catalog.cjs
# Version 1.3.2 prints session objects on stdout during sync.
exec node node_modules/next/dist/bin/next start -H 0.0.0.0 -p 3000 >/dev/null
