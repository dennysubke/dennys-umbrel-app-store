export APP_DENNY_SPUG_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_SPUG_DB_ROOT_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
