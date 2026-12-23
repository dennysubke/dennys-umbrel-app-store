export APP_DENNY_DVINYL_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
export APP_DENNY_DVINYL_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
