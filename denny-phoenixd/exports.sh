export APP_DENNY_PHOENIXD_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_PHOENIXD_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-dashboard")"
