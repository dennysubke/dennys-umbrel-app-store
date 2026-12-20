# Keep Filestash's encrypted connection settings readable across restarts.
export APP_DENNY_FILESTASH_CONFIG_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-config-secret")"
