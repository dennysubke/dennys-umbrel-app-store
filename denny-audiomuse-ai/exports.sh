# The login shown in Umbrel and the database use different credentials.
export APP_DENNY_AUDIOMUSE_AI_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-password")"
