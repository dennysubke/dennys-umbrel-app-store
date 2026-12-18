# The database stays inside the AzuraCast container. Preserve both keys across upgrades.
export APP_DENNY_AZURACAST_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_AZURACAST_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
