# The signing key also protects stored tree passwords. Keep these labels stable.
export APP_DENNY_PARENTHESE_DB_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-postgres-admin")"
export APP_DENNY_PARENTHESE_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-postgres-password")"
export APP_DENNY_PARENTHESE_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-jwt-secret")"
