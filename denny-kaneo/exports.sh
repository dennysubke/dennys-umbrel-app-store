export APP_DENNY_KANEO_AUTH_SECRET="$(derive_entropy "app-denny-kaneo-seed-session")"
export APP_DENNY_KANEO_POSTGRES_PASSWORD="$(derive_entropy "app-denny-kaneo-seed-database")"
export APP_DENNY_KANEO_ROOT_PASSWORD="$(derive_entropy "app-denny-kaneo-seed-admin")"
