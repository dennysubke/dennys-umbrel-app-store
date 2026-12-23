# Keep session and image signing keys independent and stable across restarts.
export APP_DENNY_IMAGOR_STUDIO_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_IMAGOR_STUDIO_SIGNING="$(derive_entropy "app-${EXPORTS_APP_ID}-image-signing")"
