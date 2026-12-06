export APP_DENNY_SOULBEET_SLSKD_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-slskd-api")"
export APP_DENNY_SOULBEET_SLSKD_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-slskd-web")"
