export APP_DENNY_TEAMMAPPER_POSTGRES_PASSWORD="$(derive_entropy "app-denny-teammapper-seed-database")"
export APP_DENNY_TEAMMAPPER_ROOT_PASSWORD="$(derive_entropy "app-denny-teammapper-seed-db-admin")"
