export APP_DENNY_SWETRIX_SECRET_KEY_BASE="$(derive_entropy "app-denny-swetrix-seed-session-key")"
export APP_DENNY_SWETRIX_CLICKHOUSE_PASSWORD="$(derive_entropy "app-denny-swetrix-seed-db-password")"
export APP_DENNY_SWETRIX_REDIS_PASSWORD="$(derive_entropy "app-denny-swetrix-seed-redis-password")"
