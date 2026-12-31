export APP_DENNY_KOILLECTION_APP_SECRET="$(derive_entropy "app-denny-koillection-seed-symfony")"
export APP_DENNY_KOILLECTION_DB_PASSWORD="$(derive_entropy "app-denny-koillection-seed-database")"
export APP_DENNY_KOILLECTION_ROOT_PASSWORD="$(derive_entropy "app-denny-koillection-seed-pg-admin")"
export APP_DENNY_KOILLECTION_JWT_PASSPHRASE="$(derive_entropy "app-denny-koillection-seed-signing")"
