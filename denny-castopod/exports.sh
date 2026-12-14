# Use the mDNS name covered by the Umbrel LAN certificate.
_castopod_mdns=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_CASTOPOD_HOST="${_castopod_mdns:-${DEVICE_DOMAIN_NAME}}"
unset _castopod_mdns
export APP_DENNY_CASTOPOD_ROOT="$(derive_entropy "app-${EXPORTS_APP_ID}-database-root")"
export APP_DENNY_CASTOPOD_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_CASTOPOD_SALT="$(derive_entropy "app-${EXPORTS_APP_ID}-analytics")"
export APP_DENNY_CASTOPOD_CACHE="$(derive_entropy "app-${EXPORTS_APP_ID}-cache")"
