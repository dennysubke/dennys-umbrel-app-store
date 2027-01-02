# Stable, independent keys for the database connection and Onloc sessions.
export APP_DENNY_ONLOC_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_ONLOC_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-access-token")"
