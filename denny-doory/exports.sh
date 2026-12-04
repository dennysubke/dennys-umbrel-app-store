# Avahi reports the hostname covered by Umbrel's HTTPS certificate, including collision suffixes.
_doory_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_DOORY_HOST="${_doory_host:-${DEVICE_DOMAIN_NAME}}"
unset _doory_host
export APP_DENNY_DOORY_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_DOORY_SECRET_KEY="$(derive_entropy "app-${EXPORTS_APP_ID}-django")"
