# Use the hostname on the Umbrel HTTPS certificate, including any Avahi suffix.
_dawarich_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_DAWARICH_HOST="${_dawarich_host:-${DEVICE_DOMAIN_NAME}}"
unset _dawarich_host

export APP_DENNY_DAWARICH_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_DAWARICH_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-dawarich-secret")"
