export APP_DENNY_LIBREHOLD_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_LIBREHOLD_VALKEY_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-valkey")"
