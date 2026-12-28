export APP_DENNY_TRADETALLY_PG_ADMIN="$(derive_entropy "app-denny-tradetally-seed-postgres-admin")"
export APP_DENNY_TRADETALLY_JWT_SECRET="$(derive_entropy "app-denny-tradetally-seed-session")"
export APP_DENNY_TRADETALLY_BROKER_ENCRYPTION_KEY="$(derive_entropy "app-denny-tradetally-seed-broker")"
export APP_DENNY_TRADETALLY_DB_PASSWORD="$(derive_entropy "app-denny-tradetally-seed-db-password")"
