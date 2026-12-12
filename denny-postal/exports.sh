# Use the actual Avahi hostname covered by Umbrel's LAN certificate.
_postal_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_POSTAL_HOST="${_postal_host:-${DEVICE_DOMAIN_NAME}}"
unset _postal_host
export APP_DENNY_POSTAL_DATABASE="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_POSTAL_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
export APP_DENNY_POSTAL_RAILS="$(derive_entropy "app-${EXPORTS_APP_ID}-rails")"
