# Separate stable secrets from the initial password shown to the owner.
export APP_DENNY_IMMICH_MINIGAMES_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_IMMICH_MINIGAMES_PLAYER="$(derive_entropy "app-${EXPORTS_APP_ID}-player")"
export APP_DENNY_IMMICH_MINIGAMES_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-sessions")"
export APP_DENNY_IMMICH_MINIGAMES_INVITE="$(derive_entropy "app-${EXPORTS_APP_ID}-first-invite")"
