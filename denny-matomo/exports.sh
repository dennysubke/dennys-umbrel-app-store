export APP_DENNY_MATOMO_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_MATOMO_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mariadb-root")"
