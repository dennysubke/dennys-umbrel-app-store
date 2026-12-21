# Use the hostname on Umbrel's LAN certificate, including mDNS conflict suffixes.
_freehire_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([a-zA-Z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_FREEHIRE_HOST="${_freehire_host:-${DEVICE_DOMAIN_NAME}}"
unset _freehire_host
export APP_DENNY_FREEHIRE_DB="$(derive_entropy "app-${EXPORTS_APP_ID}-database")"
export APP_DENNY_FREEHIRE_JWT="$(derive_entropy "app-${EXPORTS_APP_ID}-session")"
export APP_DENNY_FREEHIRE_SEARCH="$(derive_entropy "app-${EXPORTS_APP_ID}-search")"
export APP_DENNY_FREEHIRE_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-storage-admin" | cut -c1-40)"
export APP_DENNY_FREEHIRE_STORAGE="$(derive_entropy "app-${EXPORTS_APP_ID}-storage" | cut -c1-40)"
