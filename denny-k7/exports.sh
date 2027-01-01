export APP_DENNY_K7_DATABASE_PASSWORD="$(derive_entropy "app-denny-k7-seed-database")"
export APP_DENNY_K7_API_HASH_SECRET="$(derive_entropy "app-denny-k7-seed-api-hash")"
export APP_DENNY_K7_PG_ADMIN="$(derive_entropy "app-denny-k7-seed-postgres-admin")"
