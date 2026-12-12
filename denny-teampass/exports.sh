# Use the actual host on the LAN certificate, including Avahi conflict suffixes.
_teampass_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_TEAMPASS_HOST="${_teampass_host:-${DEVICE_DOMAIN_NAME}}"
unset _teampass_host
export APP_DENNY_TEAMPASS_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_TEAMPASS_DB_ROOT_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
