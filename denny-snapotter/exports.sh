# Keep database ownership, runtime access, queue and cookie secrets independent.
export APP_DENNY_SNAPOTTER_OWNER="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-owner")"
export APP_DENNY_SNAPOTTER_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-pg-runtime")"
export APP_DENNY_SNAPOTTER_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
export APP_DENNY_SNAPOTTER_COOKIE="$(derive_entropy "app-${EXPORTS_APP_ID}-cookie")"
