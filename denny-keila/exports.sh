# Use the hostname covered by Umbrel's LAN certificate, including mDNS suffixes.
_keila_host=$(busctl --timeout=2s call org.freedesktop.Avahi / org.freedesktop.Avahi.Server GetHostNameFqdn 2>/dev/null | sed -n 's/^s "\([A-Za-z0-9.-]*\)"$/\1/p' || true)
export APP_DENNY_KEILA_HOST="${_keila_host:-${DEVICE_DOMAIN_NAME}}"
unset _keila_host
export APP_DENNY_KEILA_PG_ADMIN="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres-admin")"
export APP_DENNY_KEILA_PG="$(derive_entropy "app-${EXPORTS_APP_ID}-postgres")"
export APP_DENNY_KEILA_SECRET="$(derive_entropy "app-${EXPORTS_APP_ID}-secret")"
