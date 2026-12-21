export APP_DENNY_SPOTWEB_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_SPOTWEB_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mariadb-root")"
