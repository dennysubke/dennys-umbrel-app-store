# Umbrel supplies APP_PASSWORD for the installation owner. Keep its other uses separate.
export APP_DENNY_SILENTSUITE_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-admin")"
export APP_DENNY_SILENTSUITE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-app")"
export APP_DENNY_SILENTSUITE_SIGNING="$(derive_entropy "app-${EXPORTS_APP_ID}-registration")"
export APP_DENNY_SILENTSUITE_MFA="$(derive_entropy "app-${EXPORTS_APP_ID}-mfa")"
