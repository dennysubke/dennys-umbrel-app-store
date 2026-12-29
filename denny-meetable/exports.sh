export APP_DENNY_MEETABLE_DB_ROOT="$(derive_entropy "app-denny-meetable-db-root")"
export APP_DENNY_MEETABLE_KEY_MATERIAL="$(derive_entropy "app-denny-meetable-seed-key")"
export APP_DENNY_MEETABLE_DB_PASSWORD="$(derive_entropy "app-denny-meetable-seed-database")"
