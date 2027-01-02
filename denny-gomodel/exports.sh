# Keep provider encryption independent of the dashboard master key.
export APP_DENNY_GOMODEL_ENCRYPTION_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-provider-encryption")"
