# Derive stable, separate values on this Umbrel for each purpose.
export APP_DENNY_MYBIBLIOTHECA_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_MYBIBLIOTHECA_SALT="$(derive_entropy "app-${EXPORTS_APP_ID}-password-salt")"
export APP_DENNY_MYBIBLIOTHECA_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
