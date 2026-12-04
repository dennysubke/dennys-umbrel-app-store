export APP_DENNY_MEMTLY_ENCRYPTION_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption-key")"
export APP_DENNY_MEMTLY_ENCRYPTION_SALT="$(derive_entropy "app-${EXPORTS_APP_ID}-encryption-salt")"
