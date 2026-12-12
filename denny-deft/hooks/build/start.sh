#!/bin/sh
set -eu
cd /app/packages/db
# A connection error or a partial schema must never select the fresh path.
state=$(node --input-type=module <<'JS'
import pg from 'pg'
const db = new pg.Client({connectionString: process.env.DATABASE_URL})
await db.connect()
try {
  const {rows: [row]} = await db.query(`
    SELECT to_regclass('public.deft_schema_migrations') IS NOT NULL AS ledger,
      EXISTS (SELECT FROM information_schema.tables
              WHERE table_schema='public' AND table_type='BASE TABLE') AS populated`)
  console.log(row.ledger ? 'upgrade' : row.populated ? 'incomplete' : 'fresh')
} finally {
  await db.end()
}
JS
)
cd /app
case "$state" in
  fresh)
    pnpm db:assert-fresh
    pnpm db:push-full
    ;;
  upgrade)
    pnpm db:upgrade
    pnpm drives:move
    ;;
  *)
    echo 'Found an incomplete database without a migration ledger. Restore a verified backup.' >&2
    exit 1
    ;;
esac
# Upstream's idempotent platform bundle only. No demo accounts or reset.
pnpm db:seed
exec sh /app/scripts/docker-entrypoint.sh
