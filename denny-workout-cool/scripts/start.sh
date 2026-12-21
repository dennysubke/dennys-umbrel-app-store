#!/usr/bin/env bash
set -euo pipefail
source /package/version.sh
if [[ ! -f "$target/.ready" ]]; then
  node /package/progress.cjs &
  progress=$!
  until [[ -f "$target/.ready" ]]; do sleep 3; done
fi
cd "$target"
node_modules/.bin/prisma migrate deploy
node catalog.cjs
if [[ -n "${progress:-}" ]]; then
  kill "$progress" || true
  wait "$progress" || true
fi
exec node node_modules/next/dist/bin/next start -H 0.0.0.0 -p 3000
