# The server receives only the password for its own database.
export APP_DENNY_TRACCAR_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-mysql-traccar")"
export APP_DENNY_TRACCAR_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-mysql-root")"
