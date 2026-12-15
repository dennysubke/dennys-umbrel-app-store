# Stable per-install credentials, with separate database roles for each process.
export APP_DENNY_MININGPOOL_OBSERVER_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-pg-admin")"
export APP_DENNY_MININGPOOL_OBSERVER_WRITER="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-pg-writer")"
export APP_DENNY_MININGPOOL_OBSERVER_READER="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-pg-reader")"
