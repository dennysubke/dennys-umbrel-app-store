export APP_DENNY_VAULTLS_VAULTLS_API_SECRET="$(derive_entropy "app-denny-vaultls-seed-api-key")"
export APP_DENNY_VAULTLS_VAULTLS_DB_SECRET="$(derive_entropy "app-denny-vaultls-seed-database-key")"
