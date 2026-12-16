# Derive independent, stable credentials from this installation's Umbrel seed.
export APP_DENNY_WORLDMONITOR_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
export APP_DENNY_WORLDMONITOR_REST="$(derive_entropy "app-${EXPORTS_APP_ID}-redis-rest")"
export APP_DENNY_WORLDMONITOR_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_WORLDMONITOR_CURSOR="$(derive_entropy "app-${EXPORTS_APP_ID}-incidents-cursor")"
export APP_DENNY_WORLDMONITOR_RELAY="$(derive_entropy "app-${EXPORTS_APP_ID}-relay")"
