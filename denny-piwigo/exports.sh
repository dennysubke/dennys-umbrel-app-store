export APP_DENNY_PIWIGO_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_PIWIGO_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mariadb-root")"
