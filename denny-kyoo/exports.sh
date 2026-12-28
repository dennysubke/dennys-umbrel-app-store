export APP_DENNY_KYOO_PG_ADMIN="$(derive_entropy "app-denny-kyoo-seed-postgres-admin")"
export APP_DENNY_KYOO_DB_PASSWORD="$(derive_entropy "app-denny-kyoo-seed-db-password")"
export APP_DENNY_KYOO_SCANNER_KEY="$(derive_entropy "app-denny-kyoo-seed-scanner")"
