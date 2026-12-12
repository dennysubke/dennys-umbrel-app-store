export APP_DENNY_OPENTUBEX_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_OPENTUBEX_HMAC_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-invidious-hmac")"
# Invidious Companion expects exactly 16 characters.
export APP_DENNY_OPENTUBEX_COMPANION_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-companion" | cut -c1-16)"
