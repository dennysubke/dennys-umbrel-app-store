# Use the mDNS name on the Umbrel certificate, including a conflict suffix.
_timetracker_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_TIMETRACKER_HOST="${_timetracker_host:-${DEVICE_DOMAIN_NAME}}"
unset _timetracker_host

export APP_DENNY_TIMETRACKER_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_TIMETRACKER_SESSION="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_TIMETRACKER_METRICS="$(derive_entropy "app-${EXPORTS_APP_ID}-metrics")"
# TimeTracker expects a URL-safe base64 Fernet key for encrypted settings.
export APP_DENNY_TIMETRACKER_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-settings" | openssl dgst -sha256 -binary | openssl base64 -A | tr '/+' '_-')"
