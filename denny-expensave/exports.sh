export APP_DENNY_EXPENSAVE_DATABASE_PASS="$(derive_entropy "app-denny-expensave-seed-database")"
export APP_DENNY_EXPENSAVE_APP_SECRET="$(derive_entropy "app-denny-expensave-seed-application")"
export APP_DENNY_EXPENSAVE_JWT_PASSPHRASE="$(derive_entropy "app-denny-expensave-seed-signing")"
export APP_DENNY_EXPENSAVE_ROOT_PASS="$(derive_entropy "app-denny-expensave-seed-database-root")"
