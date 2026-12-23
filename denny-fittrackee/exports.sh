# Use the name covered by Umbrel's LAN certificate, including an Avahi suffix.
_fittrackee_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FITTRACKEE_HOST="${_fittrackee_host:-${DEVICE_DOMAIN_NAME}}"
unset _fittrackee_host

export APP_DENNY_FITTRACKEE_POSTGRES="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_FITTRACKEE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_FITTRACKEE_REDIS="$(derive_entropy "app-${EXPORTS_APP_ID}-redis")"
export APP_DENNY_FITTRACKEE_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-flask")"
export APP_DENNY_FITTRACKEE_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-jwt")"
