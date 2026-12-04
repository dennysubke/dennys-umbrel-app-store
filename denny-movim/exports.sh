# Avahi may append a suffix when another device already uses the hostname.
_movim_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_MOVIM_HOST="${_movim_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _movim_mdns
export APP_DENNY_MOVIM_DB_PASSWORD="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
