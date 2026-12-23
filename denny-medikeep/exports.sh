export APP_DENNY_MEDIKEEP_POSTGRES="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_MEDIKEEP_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_MEDIKEEP_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
