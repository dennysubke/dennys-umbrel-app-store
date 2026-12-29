export APP_DENNY_DOSKA_DB_PASSWORD="$(derive_entropy "app-denny-doska-seed-database")"
export APP_DENNY_DOSKA_ROOT_PASSWORD="$(derive_entropy "app-denny-doska-seed-postgres")"
export APP_DENNY_DOSKA_AUTH_SECRET="$(derive_entropy "app-denny-doska-seed-session")"
