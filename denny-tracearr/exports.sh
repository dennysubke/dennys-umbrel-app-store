# One stable key per purpose, tied to this Umbrel and the community app ID.
export APP_DENNY_TRACEARR_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-db")"
export APP_DENNY_TRACEARR_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-redis")"
export APP_DENNY_TRACEARR_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-jwt")"
export APP_DENNY_TRACEARR_COOKIE="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-cookie")"
export APP_DENNY_TRACEARR_AUTH="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-auth")"
export APP_DENNY_TRACEARR_ENCRYPTION="$(derive_entropy "app-${EXPORTS_APP_ID}-seed-encryption")"
